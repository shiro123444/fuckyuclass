import asyncio
import json
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from . import db
from .selenium_runner import SeleniumRunner


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskProgress:
    scan_round: int = 0
    stats: dict = field(default_factory=dict)
    current_title: str = ""
    current_status: str = ""
    current_percent: float = 0
    current_progress: str = ""
    current_muted: bool = False
    current_rate: float = 1
    pending_titles: list = field(default_factory=list)
    logs: list = field(default_factory=list)
    played_count: int = 0
    completed_count: int = 0


@dataclass
class Task:
    id: str
    user_id: str
    course_url: str
    cookie: str
    status: TaskStatus = TaskStatus.PENDING
    progress: TaskProgress = field(default_factory=TaskProgress)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    error_message: Optional[str] = None
    queue_position: int = 0  # 排队位置，0 表示未在排队（运行中/已完成等）
    _runner: Optional[SeleniumRunner] = field(default=None, repr=False)
    _future: object = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "course_url": self.course_url,
            "status": self.status.value,
            "created_at": self.created_at,
            "error_message": self.error_message,
            "queue_position": self.queue_position,
            "progress": {
                "scan_round": self.progress.scan_round,
                "stats": self.progress.stats,
                "current_title": self.progress.current_title,
                "current_status": self.progress.current_status,
                "current_percent": self.progress.current_percent,
                "current_progress": self.progress.current_progress,
                "current_muted": self.progress.current_muted,
                "current_rate": self.progress.current_rate,
                "pending_titles": self.progress.pending_titles,
                "logs": self.progress.logs[-20:],
                "played_count": self.progress.played_count,
                "completed_count": self.progress.completed_count,
            },
        }


class TaskManager:
    def __init__(self, max_concurrent: Optional[int] = None):
        if max_concurrent is None:
            max_concurrent = int(os.environ.get("YKT_MAX_CONCURRENT", "3"))
        self.max_concurrent = max(1, max_concurrent)
        # 执行线程池给足容量，真正的并发闸门由 self._queue / _running 控制
        self._executor = ThreadPoolExecutor(max_workers=self.max_concurrent)
        self._tasks: dict[str, Task] = {}
        self._queue: list[str] = []        # 等待中的 task_id，FIFO
        self._running: set[str] = set()    # 正在运行的 task_id
        self._lock = threading.Lock()
        self._ws_subscribers: dict[str, list] = {}  # task_id -> [queues]
        self._global_subscribers: list = []  # [queues]

    def create_task(self, course_url: str, cookie: str, user_id: str) -> Task:
        task_id = str(uuid.uuid4())[:8]
        task = Task(id=task_id, user_id=user_id, course_url=course_url, cookie=cookie, status=TaskStatus.QUEUED)
        with self._lock:
            self._tasks[task_id] = task
            self._queue.append(task_id)
        # Persist to DB
        db.save_task(task_id, user_id, course_url, cookie, "queued", created_at=task.created_at)
        self._notify_global({"type": "task_created", "data": task.to_dict()})
        self._dispatch()
        return task

    def _dispatch(self):
        """在有空闲槽位时把排队任务提升为运行态，并刷新所有排队位置。"""
        to_start: list[str] = []
        with self._lock:
            while len(self._running) < self.max_concurrent and self._queue:
                task_id = self._queue.pop(0)
                task = self._tasks.get(task_id)
                if not task or task.status != TaskStatus.QUEUED:
                    continue
                self._running.add(task_id)
                task.status = TaskStatus.RUNNING
                task.queue_position = 0
                to_start.append(task_id)
            # 重新计算剩余排队任务的位置（1-based）
            position_updates = []
            for idx, task_id in enumerate(self._queue, start=1):
                task = self._tasks.get(task_id)
                if task and task.queue_position != idx:
                    task.queue_position = idx
                    position_updates.append(task_id)

        for task_id in to_start:
            task = self._tasks.get(task_id)
            if task:
                self._notify_global({"type": "task_updated", "data": task.to_dict()})
            self._executor.submit(self._run_task, task_id)

        for task_id in position_updates:
            task = self._tasks.get(task_id)
            if task:
                self._notify_global({"type": "task_updated", "data": task.to_dict()})

    def get_task(self, task_id: str, user_id: Optional[str] = None) -> Optional[Task]:
        task = self._tasks.get(task_id)
        if task and user_id and task.user_id != user_id:
            return None
        return task

    def list_tasks(self, user_id: Optional[str] = None) -> list[dict]:
        tasks = self._tasks.values()
        if user_id:
            tasks = [t for t in tasks if t.user_id == user_id]
        return [t.to_dict() for t in sorted(tasks, key=lambda t: t.created_at, reverse=True)]

    def queue_info(self) -> dict:
        with self._lock:
            return {
                "max_concurrent": self.max_concurrent,
                "running": len(self._running),
                "queued": len(self._queue),
            }

    def queue_info_for_user(self, user_id: str) -> dict:
        with self._lock:
            my_tasks = [
                task for task in self._tasks.values()
                if task.user_id == user_id and task.status in (TaskStatus.RUNNING, TaskStatus.QUEUED)
            ]
            my_running = [task for task in my_tasks if task.status == TaskStatus.RUNNING]
            my_queue = sorted(
                [task for task in my_tasks if task.status == TaskStatus.QUEUED],
                key=lambda task: task.queue_position or 999999,
            )
            next_position = my_queue[0].queue_position if my_queue else 0

            return {
                "max_concurrent": self.max_concurrent,
                "running": len(self._running),
                "queued": len(self._queue),
                "my_running": len(my_running),
                "my_queued": len(my_queue),
                "my_next_position": next_position,
                "my_queue": [
                    {
                        "id": task.id,
                        "course_url": task.course_url,
                        "status": task.status.value,
                        "queue_position": task.queue_position,
                        "created_at": task.created_at,
                    }
                    for task in my_queue[:8]
                ],
            }

    def cancel_task(self, task_id: str, user_id: Optional[str] = None) -> bool:
        task = self._tasks.get(task_id)
        if not task:
            return False
        if user_id and task.user_id != user_id:
            return False
        if task.status == TaskStatus.RUNNING and task._runner:
            task._runner.cancel()
            task.status = TaskStatus.CANCELLED
            self._notify_global({"type": "task_updated", "data": task.to_dict()})
            self._notify_task(task_id, {"type": "cancelled", "data": {"message": "任务已取消"}})
            return True
        if task.status in (TaskStatus.QUEUED, TaskStatus.PENDING):
            with self._lock:
                if task_id in self._queue:
                    self._queue.remove(task_id)
                task.status = TaskStatus.CANCELLED
                task.queue_position = 0
            self._notify_global({"type": "task_updated", "data": task.to_dict()})
            self._dispatch()
            return True
        return False

    def delete_task(self, task_id: str, user_id: Optional[str] = None) -> bool:
        task = self._tasks.get(task_id)
        if not task:
            return False
        if user_id and task.user_id != user_id:
            return False
        owner_id = task.user_id
        if task.status == TaskStatus.RUNNING:
            self.cancel_task(task_id)
        with self._lock:
            if task_id in self._queue:
                self._queue.remove(task_id)
            self._tasks.pop(task_id, None)
        db.delete_task(task_id)
        self._notify_global({"type": "task_deleted", "data": {"id": task_id, "user_id": owner_id}})
        self._dispatch()
        return True

    def select_video(self, task_id: str, title: str, user_id: Optional[str] = None) -> bool:
        task = self._tasks.get(task_id)
        if not task:
            return False
        if user_id and task.user_id != user_id:
            return False
        if task.status == TaskStatus.RUNNING and task._runner:
            task._runner.selected_video_title = title
            self._on_progress(task_id, {"type": "log", "data": {"message": f"[控制台] 收到手动切换视频指令，目标: {title}"}})
            return True
        return False

    def subscribe_task(self, task_id: str, user_id: Optional[str] = None) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        queue._user_id = user_id  # type: ignore[attr-defined]
        if task_id not in self._ws_subscribers:
            self._ws_subscribers[task_id] = []
        self._ws_subscribers[task_id].append(queue)
        return queue

    def unsubscribe_task(self, task_id: str, queue: asyncio.Queue):
        if task_id in self._ws_subscribers:
            self._ws_subscribers[task_id] = [
                q for q in self._ws_subscribers[task_id] if q is not queue
            ]

    def subscribe_global(self, user_id: Optional[str] = None) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        queue._user_id = user_id  # type: ignore[attr-defined]
        self._global_subscribers.append(queue)
        return queue

    def unsubscribe_global(self, queue: asyncio.Queue):
        self._global_subscribers = [
            q for q in self._global_subscribers if q is not queue
        ]

    def _notify_task(self, task_id: str, event: dict):
        task = self._tasks.get(task_id)
        event_user_id = task.user_id if task else None
        for queue in self._ws_subscribers.get(task_id, []):
            sub_user = getattr(queue, "_user_id", None)
            if not sub_user or not event_user_id or sub_user != event_user_id:
                continue
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def _notify_global(self, event: dict):
        data = event.get("data", {})
        event_user_id = data.get("user_id")
        task_id = data.get("id") or data.get("task_id")
        if not event_user_id and task_id:
            task = self._tasks.get(task_id)
            event_user_id = task.user_id if task else None

        for queue in self._global_subscribers:
            sub_user = getattr(queue, "_user_id", None)
            if not sub_user or not event_user_id or sub_user != event_user_id:
                continue
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def _on_progress(self, task_id: str, event: dict):
        task = self._tasks.get(task_id)
        if not task:
            return

        event_type = event.get("type")
        data = event.get("data", {})

        if event_type == "scan":
            task.progress.scan_round += 1
            task.progress.stats = data.get("stats", {})
            task.progress.pending_titles = data.get("pending_titles", [])
        elif event_type == "start":
            task.progress.current_title = data.get("title", "")
            task.progress.current_status = "打开视频"
            task.progress.current_percent = 0
            task.progress.played_count = data.get("index", 0)
            if task.progress.pending_titles and task.progress.pending_titles[0] == data.get("title"):
                task.progress.pending_titles = task.progress.pending_titles[1:]
        elif event_type == "settings":
            task.progress.current_muted = data.get("muted", False)
            task.progress.current_rate = data.get("rate", 1)
        elif event_type == "playing":
            task.progress.current_percent = data.get("percent", 0)
            task.progress.current_progress = f"{data.get('current', 0):.1f}/{data.get('duration', 0):.1f}s"
            task.progress.current_status = "暂停" if data.get("paused") else "播放中"
            task.progress.current_muted = data.get("muted", False)
            task.progress.current_rate = data.get("rate", 1)
        elif event_type == "finished":
            task.progress.completed_count = data.get("completed_count", 0)
            task.progress.current_status = "完成"
        elif event_type == "log":
            msg = data.get("message", "")
            task.progress.logs.append(msg)
            task.progress.logs = task.progress.logs[-50:]
        elif event_type == "error":
            msg = data.get("message", "")
            task.progress.logs.append(f"[错误] {msg}")
            task.error_message = msg

        self._notify_task(task_id, event)
        self._notify_global({"type": "task_updated", "data": task.to_dict()})

        # Persist progress to DB (throttle: only save on significant events)
        if event_type in ("scan", "finished", "error") or task.progress.completed_count > 0:
            progress_dict = task.to_dict().get("progress", {})
            db.update_task_status(
                task_id,
                task.status.value,
                progress_json=json.dumps(progress_dict, ensure_ascii=False),
                error_message=task.error_message,
            )

    def _run_task(self, task_id: str):
        task = self._tasks.get(task_id)
        if not task:
            self._finish_slot(task_id)
            return

        try:
            runner = SeleniumRunner(
                course_url=task.course_url,
                cookie=task.cookie,
                headless=True,
                on_progress=lambda event: self._on_progress(task_id, event),
            )
            task._runner = runner
            runner.run()

            if task.status == TaskStatus.CANCELLED:
                pass
            elif task.error_message:
                task.status = TaskStatus.FAILED
            else:
                task.status = TaskStatus.COMPLETED

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            self._on_progress(task_id, {"type": "error", "data": {"message": str(e)}})
        finally:
            task._runner = None
            # Persist final status
            progress_dict = task.to_dict().get("progress", {})
            db.update_task_status(
                task_id,
                task.status.value,
                progress_json=json.dumps(progress_dict, ensure_ascii=False),
                error_message=task.error_message,
            )
            self._notify_global({"type": "task_updated", "data": task.to_dict()})
            self._finish_slot(task_id)

    def _finish_slot(self, task_id: str):
        """运行结束后释放槽位并尝试调度下一个排队任务。"""
        with self._lock:
            self._running.discard(task_id)
        self._dispatch()

    def recover_tasks(self):
        """Load tasks from DB on startup. Running → failed, queued → re-queued."""
        rows = db.load_tasks_for_recovery()
        for row in rows:
            task = Task(
                id=row["id"],
                user_id=row["user_id"],
                course_url=row["course_url"],
                cookie=row["cookie"],
                status=TaskStatus.FAILED if row["status"] == "running" else TaskStatus.QUEUED,
                created_at=row["created_at"],
                error_message="服务器重启，任务已中断" if row["status"] == "running" else None,
            )
            # Restore progress if available
            try:
                if row.get("progress_json"):
                    p = json.loads(row["progress_json"])
                    task.progress.scan_round = p.get("scan_round", 0)
                    task.progress.played_count = p.get("played_count", 0)
                    task.progress.completed_count = p.get("completed_count", 0)
                    task.progress.logs = p.get("logs", [])
            except (json.JSONDecodeError, TypeError):
                pass

            with self._lock:
                self._tasks[task.id] = task
                if task.status == TaskStatus.QUEUED:
                    self._queue.append(task.id)

            # Update DB status
            if row["status"] == "running":
                db.update_task_status(task.id, "failed", error_message="服务器重启，任务已中断")

            self._notify_global({"type": "task_created", "data": task.to_dict()})

        # Dispatch any recovered queued tasks
        if self._queue:
            self._dispatch()


task_manager = TaskManager()
