import asyncio
import json
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .auth import get_user_id
from . import db
from .task_manager import task_manager
from .login_manager import login_manager

app = FastAPI(title="YuketangAutoPlayer Dashboard")


@app.on_event("startup")
async def on_startup():
    """Initialize DB and recover tasks from previous session."""
    db.init_db()
    task_manager.recover_tasks()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateTaskRequest(BaseModel):
    course_url: str
    cookie: str


# REST API

@app.post("/api/tasks")
async def create_task(req: CreateTaskRequest, user_id: str = Depends(get_user_id)):
    task = task_manager.create_task(req.course_url, req.cookie, user_id)
    return task.to_dict()


@app.get("/api/tasks")
async def list_tasks(user_id: str = Depends(get_user_id)):
    return task_manager.list_tasks(user_id)


@app.get("/api/queue")
async def queue_info(user_id: str = Depends(get_user_id)):
    return task_manager.queue_info_for_user(user_id)


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str, user_id: str = Depends(get_user_id)):
    task = task_manager.get_task(task_id, user_id)
    if not task:
        return {"error": "Task not found"}
    return task.to_dict()


@app.post("/api/tasks/{task_id}/cancel")
async def cancel_task(task_id: str, user_id: str = Depends(get_user_id)):
    success = task_manager.cancel_task(task_id, user_id)
    return {"success": success}


class SelectVideoRequest(BaseModel):
    title: str


@app.post("/api/tasks/{task_id}/select")
async def select_video(task_id: str, req: SelectVideoRequest, user_id: str = Depends(get_user_id)):
    success = task_manager.select_video(task_id, req.title, user_id)
    return {"success": success}


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str, user_id: str = Depends(get_user_id)):
    success = task_manager.delete_task(task_id, user_id)
    return {"success": success}


# Login & Course API

class LoginRequest(BaseModel):
    domain: str


@app.post("/api/login/start")
async def start_login(req: LoginRequest, user_id: str = Depends(get_user_id)):
    session = login_manager.start_login(req.domain, user_id)
    return session.to_dict()


@app.get("/api/login/{session_id}/status")
async def login_status(session_id: str, user_id: str = Depends(get_user_id)):
    session = login_manager.get_session(session_id, user_id)
    if not session:
        return {"error": "Session not found"}
    return session.to_dict()


@app.get("/api/login/{session_id}/courses")
async def login_courses(session_id: str, user_id: str = Depends(get_user_id)):
    return login_manager.get_courses(session_id, user_id)


# WebSocket endpoints

@app.websocket("/ws/tasks/{task_id}")
async def ws_task(websocket: WebSocket, task_id: str):
    await websocket.accept()
    user_id = websocket.query_params.get("user_id")
    if not user_id:
        await websocket.send_json({"type": "error", "data": {"message": "User identity required"}})
        await websocket.close(code=1008)
        return

    queue = task_manager.subscribe_task(task_id, user_id)
    try:
        # Send current state immediately
        task = task_manager.get_task(task_id, user_id)
        if task:
            await websocket.send_json({"type": "init", "data": task.to_dict()})

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30)
                await websocket.send_json(event)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    finally:
        task_manager.unsubscribe_task(task_id, queue)


@app.websocket("/ws/all")
async def ws_all(websocket: WebSocket):
    await websocket.accept()
    user_id = websocket.query_params.get("user_id")
    if not user_id:
        await websocket.send_json({"type": "error", "data": {"message": "User identity required"}})
        await websocket.close(code=1008)
        return

    queue = task_manager.subscribe_global(user_id)
    try:
        # Send current state immediately
        await websocket.send_json({
            "type": "init",
            "data": {"tasks": task_manager.list_tasks(user_id)},
        })

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30)
                await websocket.send_json(event)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    finally:
        task_manager.unsubscribe_global(queue)


# Serve frontend static files
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = STATIC_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(STATIC_DIR / "index.html"))
