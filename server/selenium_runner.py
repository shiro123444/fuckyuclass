import glob
import os
import threading
from time import sleep, monotonic
from typing import Callable, Optional

from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait

FINISHED_KEYWORDS = ("已完成",)
UNAVAILABLE_KEYWORDS = ("已截止", "已过期", "不可学习", "未开放")


def find_cached_chromedriver():
    local_driver = os.path.join(os.getcwd(), "chromedriver")
    if os.path.exists(local_driver) and os.access(local_driver, os.X_OK):
        return local_driver

    cache_pattern = os.path.expanduser(
        "~/.cache/selenium/chromedriver/linux64/*/chromedriver"
    )
    cached_drivers = sorted(glob.glob(cache_pattern), reverse=True)
    for driver_path in cached_drivers:
        if os.path.exists(driver_path) and os.access(driver_path, os.X_OK):
            return driver_path
    return None


class SeleniumRunner:
    def __init__(
        self,
        course_url: str,
        cookie: str,
        headless: bool = True,
        on_progress: Optional[Callable[[dict], None]] = None,
    ):
        self.course_url = course_url
        self.cookie = cookie
        self.headless = headless
        self.on_progress = on_progress or (lambda _: None)
        self._cancel_event = threading.Event()
        self._driver: Optional[webdriver.Chrome] = None
        self._is_commonui = False
        self._started_at = monotonic()
        self._played_count = 0
        self._completed_count = 0
        self.selected_video_title: Optional[str] = None

    def cancel(self):
        self._cancel_event.set()

    @property
    def cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def _emit(self, event_type: str, data: dict):
        self.on_progress({"type": event_type, "data": data})

    def _elapsed(self) -> str:
        seconds = int(monotonic() - self._started_at)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def _setup_driver(self):
        option = webdriver.ChromeOptions()
        if self.headless:
            option.add_argument("--headless=new")
        # 基础沙箱/共享内存
        option.add_argument("--no-sandbox")
        option.add_argument("--disable-dev-shm-usage")
        option.add_argument("--disable-gpu")
        # 内存优化：关闭非必需子系统，单实例内存可从 ~1.5GB 降到 ~600-800MB
        option.add_argument("--disable-extensions")
        option.add_argument("--disable-background-networking")
        option.add_argument("--disable-default-apps")
        option.add_argument("--disable-sync")
        option.add_argument("--disable-translate")
        option.add_argument("--mute-audio")
        option.add_argument("--no-first-run")
        option.add_argument("--no-default-browser-check")
        option.add_argument("--disable-features=Translate,MediaRouter,OptimizationHints")
        # 限制 V8 堆，防止长时间播放后内存膨胀
        option.add_argument("--js-flags=--max-old-space-size=256")
        option.add_argument("--window-size=1280,800")

        chromedriver_path = find_cached_chromedriver()
        if chromedriver_path:
            self._driver = webdriver.Chrome(
                service=Service(chromedriver_path), options=option
            )
        else:
            self._driver = webdriver.Chrome(options=option)

        self._driver.set_page_load_timeout(60)
        self._driver.implicitly_wait(10)

    def _set_cookie(self, cookies: dict):
        self._driver.delete_all_cookies()
        for name, value in cookies.items():
            self._driver.add_cookie({"name": name, "value": value, "path": "/"})

    def _is_video(self, div: WebElement) -> bool:
        if self._is_commonui:
            try:
                span = div.find_element(By.CSS_SELECTOR, "span.leaf-flag")
            except Exception:
                return False
            return "视频" in span.text.strip()

        try:
            i = div.find_element(By.TAG_NAME, "i")
        except Exception:
            return False
        i_class = i.get_attribute("class")
        return "icon--shipin" in i_class

    def _unit_name(self, div: WebElement) -> str:
        try:
            return div.find_element(By.CLASS_NAME, "name-text").text.strip() or "未命名视频"
        except Exception:
            text = " | ".join(
                line.strip() for line in div.text.splitlines() if line.strip()
            )
            if len(text) > 100:
                return text[:97] + "..."
            return text or "未命名视频"

    def _unit_completion_text(self, div: WebElement) -> str:
        try:
            complete_td = div.find_element(By.CLASS_NAME, "complete-td")
        except Exception:
            return ""
        text = " ".join(
            line.strip() for line in complete_td.text.splitlines() if line.strip()
        )
        text = text.replace(" 详情", "").replace("详情", "").strip()
        if text:
            return text
        html = complete_td.get_attribute("innerHTML") or ""
        if "已完成" in html:
            return "已完成"
        return ""

    def _is_locked(self, div: WebElement) -> bool:
        for i in div.find_elements(By.TAG_NAME, "i"):
            i_class = i.get_attribute("class") or ""
            if "icon--suo" in i_class:
                return True
        return False

    def _has_finished_mark(self, div: WebElement) -> bool:
        return any(
            kw in self._unit_completion_text(div) for kw in FINISHED_KEYWORDS
        )

    def _is_unavailable(self, div: WebElement) -> bool:
        combined = div.text + " " + self._unit_completion_text(div)
        return any(kw in combined for kw in UNAVAILABLE_KEYWORDS)

    def _compact_title(self, div: WebElement) -> str:
        name = self._unit_name(div)
        progress_text = self._unit_completion_text(div)
        if progress_text:
            return f"{name} · {progress_text}"
        return name

    def _get_all_unfinished_videos(self, all_classes: list) -> list:
        self._driver.implicitly_wait(0.1)
        all_videos = []
        stats = {
            "units": len(all_classes),
            "videos": 0,
            "pending": 0,
            "finished": 0,
            "unavailable": 0,
            "locked": 0,
            "skipped": 0,
        }
        for cls in all_classes:
            if not self._is_video(cls):
                continue
            stats["videos"] += 1
            if self._is_locked(cls):
                stats["locked"] += 1
                stats["skipped"] += 1
            elif self._has_finished_mark(cls):
                stats["finished"] += 1
                stats["skipped"] += 1
            elif self._is_unavailable(cls):
                stats["unavailable"] += 1
                stats["skipped"] += 1
            else:
                all_videos.append(cls)

        stats["pending"] = len(all_videos)
        pending_titles = [self._compact_title(v) for v in all_videos]

        self._emit(
            "scan",
            {
                "stats": stats,
                "pending_titles": pending_titles,
                "elapsed": self._elapsed(),
            },
        )
        self._driver.implicitly_wait(10)
        return all_videos

    def _change_speed_2x(self) -> float:
        try:
            speedbutton = self._driver.find_element(By.TAG_NAME, "xt-speedbutton")
            ActionChains(self._driver).move_to_element(speedbutton).perform()
            ul = speedbutton.find_element(By.TAG_NAME, "ul")
            lis = ul.find_elements(By.TAG_NAME, "li")
            li_speed2 = lis[0]
            diff_y = speedbutton.location["y"] - li_speed2.location["y"]
            for _ in range(diff_y // 10):
                ActionChains(self._driver).move_by_offset(0, -10).perform()
                sleep(0.5)
            sleep(0.8)
            ActionChains(self._driver).click().perform()
        except Exception:
            pass

        self._driver.execute_script(
            'document.querySelector("video").playbackRate = 2;'
        )
        return self._driver.execute_script(
            'return document.querySelector("video").playbackRate;'
        )

    def _mute_video(self) -> bool:
        if not self._driver.execute_script(
            'return document.querySelector("video").muted;'
        ):
            try:
                voice = self._driver.find_element(By.TAG_NAME, "xt-volumebutton")
                ActionChains(self._driver).move_to_element(voice).perform()
                ActionChains(self._driver).click().perform()
            except Exception:
                pass

        self._driver.execute_script(
            'document.querySelector("video").muted = true; '
            'document.querySelector("video").volume = 0;'
        )
        return self._driver.execute_script(
            'return document.querySelector("video").muted;'
        )

    def _finish_one_video(self) -> bool:
        if self._is_commonui:
            score_list = self._driver.find_element(By.ID, "tab-student_school_report")
            score_list.click()
            all_classes = self._driver.find_elements(By.CLASS_NAME, "study-unit")
        else:
            all_classes = self._driver.find_elements(By.CLASS_NAME, "leaf-detail")

        self._emit("log", {"message": "正在寻找未完成的视频，请耐心等待"})

        all_videos = self._get_all_unfinished_videos(all_classes)
        if not all_videos:
            return False

        video = all_videos[0]
        if hasattr(self, "selected_video_title") and self.selected_video_title:
            target_title = self.selected_video_title
            self.selected_video_title = None
            found = False
            for v in all_videos:
                if self._compact_title(v) == target_title:
                    video = v
                    found = True
                    self._emit("log", {"message": f"正在跳转到用户指定的视频: {target_title}"})
                    break
            if not found:
                self._emit("log", {"message": f"未找到指定的视频或已完成: {target_title}，将继续播放队列首个视频"})

        title = self._compact_title(video)
        self._played_count += 1

        self._emit(
            "start",
            {
                "title": title,
                "index": self._played_count,
                "elapsed": self._elapsed(),
            },
        )

        self._driver.execute_script("arguments[0].scrollIntoView(false);", video)
        if self._is_commonui:
            span = video.find_element(By.TAG_NAME, "span")
            span.click()
        else:
            video.click()

        self._driver.switch_to.window(self._driver.window_handles[-1])
        WebDriverWait(self._driver, 10).until(
            lambda x: self._driver.execute_script(
                'return document.querySelector("video");'
            )
        )

        self._driver.execute_script(
            'videoPlay = setInterval(function() {'
            'const currentVideo = document.querySelector("video");'
            "if (!currentVideo) { return; }"
            "currentVideo.muted = true; currentVideo.volume = 0; "
            "currentVideo.playbackRate = 2;"
            "if (currentVideo.paused) {currentVideo.play();}"
            "}, 50);"
        )
        self._driver.execute_script(
            'addFinishMark = function() {finished = document.createElement("span"); '
            'finished.setAttribute("id", "LetMeFly_Finished"); '
            'document.body.appendChild(finished);}'
        )
        self._driver.execute_script(
            "lastDuration = 0; setInterval(() => {"
            'const currentVideo = document.querySelector("video");'
            "if (!currentVideo) { return; }"
            "nowDuration = currentVideo.currentTime;"
            "if (nowDuration < lastDuration) {addFinishMark()};"
            "lastDuration = nowDuration"
            "}, 200)"
        )
        self._driver.execute_script(
            'const v = document.querySelector("video");'
            'if (v) { v.addEventListener("pause", () => {'
            'const cur = document.querySelector("video");'
            'if (cur) { cur.play(); }}); }'
        )

        muted = self._mute_video()
        rate = self._change_speed_2x()

        self._emit(
            "settings",
            {
                "muted": muted,
                "rate": rate or 1,
                "title": title,
            },
        )

        while not self.cancelled:
            if self._driver.execute_script(
                'return document.querySelector("#LetMeFly_Finished");'
            ):
                self._completed_count += 1
                self._emit(
                    "finished",
                    {
                        "title": title,
                        "completed_count": self._completed_count,
                        "elapsed": self._elapsed(),
                    },
                )
                sleep(5)
                self._driver.close()
                self._driver.switch_to.window(self._driver.window_handles[-1])
                return True
            else:
                if hasattr(self, "selected_video_title") and self.selected_video_title:
                    self._emit("log", {"message": "检测到用户切换视频请求，正在关闭当前播放并跳转..."})
                    sleep(1)
                    self._driver.close()
                    self._driver.switch_to.window(self._driver.window_handles[-1])
                    return True

                video_status = self._driver.execute_script(
                    'const currentVideo = document.querySelector("video");'
                    "currentVideo.muted = true; currentVideo.volume = 0; "
                    "currentVideo.playbackRate = 2;"
                    "return {current: currentVideo.currentTime || 0, "
                    "duration: currentVideo.duration || 0, "
                    "muted: currentVideo.muted, "
                    "rate: currentVideo.playbackRate || 1, "
                    "paused: currentVideo.paused};"
                )
                duration = video_status["duration"]
                current = video_status["current"]
                percent = (current / duration * 100) if duration > 0 else 0

                self._emit(
                    "playing",
                    {
                        "title": title,
                        "current": current,
                        "duration": duration,
                        "percent": round(percent, 1),
                        "muted": video_status["muted"],
                        "rate": video_status["rate"],
                        "paused": video_status["paused"],
                        "elapsed": self._elapsed(),
                    },
                )
                sleep(3)

        return False

    def run(self):
        try:
            self._setup_driver()

            home_url = (
                "https://"
                + self.course_url.split("https://")[1].split("/")[0]
                + "/"
            )
            if "www.yuketang.cn" in home_url:
                self._is_commonui = True

            self._emit("log", {"message": f"正在打开雨课堂首页: {home_url}"})
            self._driver.get(home_url)

            self._emit("log", {"message": "正在写入 sessionid cookie"})
            self._set_cookie({"sessionid": self.cookie})

            self._emit("log", {"message": "正在打开课程页"})
            self._driver.get(self.course_url)
            sleep(3)

            if "pro/portal/home" in self._driver.current_url:
                self._emit(
                    "error",
                    {"message": "Cookie 失效或设置有误，请检查 cookie"},
                )
                return

            self._emit("log", {"message": "登录成功，开始播放"})

            while not self.cancelled:
                if not self._finish_one_video():
                    break
                self._driver.refresh()
                sleep(5)

            if self.cancelled:
                self._emit("cancelled", {"message": "任务已取消"})
            else:
                self._emit(
                    "completed",
                    {
                        "message": "全部播放完毕",
                        "total_played": self._played_count,
                        "total_completed": self._completed_count,
                        "elapsed": self._elapsed(),
                    },
                )

        except Exception as e:
            self._emit("error", {"message": f"运行出错: {str(e)}"})
        finally:
            self.cleanup()

    def cleanup(self):
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None
