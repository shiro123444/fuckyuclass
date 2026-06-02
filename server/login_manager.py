import base64
import json
import threading
import uuid
from dataclasses import dataclass, field
from enum import Enum
from time import sleep
from typing import Optional

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

from .selenium_runner import find_cached_chromedriver
from . import db


class LoginStatus(str, Enum):
    PENDING = "pending"      # 正在启动浏览器 / 加载登录页
    SCANNING = "scanning"    # 二维码已就绪，等待扫码
    CONFIRMED = "confirmed"  # 登录成功，已拿到 cookie
    EXPIRED = "expired"      # 超时未登录
    FAILED = "failed"        # 出错


@dataclass
class LoginSession:
    session_id: str
    user_id: str
    domain: str
    status: LoginStatus = LoginStatus.PENDING
    qr_code_url: Optional[str] = None  # data:image/png;base64 截图
    cookie: Optional[str] = None
    message: str = ""
    aborted: bool = False  # 被并发限制取代时置位，登录线程据此尽快退出
    _driver: Optional[webdriver.Chrome] = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "domain": self.domain,
            "status": self.status.value,
            "qr_code_url": self.qr_code_url,
            "cookie": self.cookie,
            "message": self.message,
        }


class LoginManager:
    # 登录页轮询参数
    POLL_INTERVAL = 1.5
    MAX_WAIT_SECONDS = 180
    # 同时最多允许多少个登录用的浏览器，防止 Chrome 进程堆积
    MAX_CONCURRENT_LOGINS = 3

    def __init__(self):
        self._sessions: dict[str, LoginSession] = {}
        self._lock = threading.Lock()

    def start_login(self, domain: str, user_id: str) -> LoginSession:
        domain = self._normalize_domain(domain)
        self._reap_finished_sessions()

        # 超过并发上限时，关掉最老的、仍在等待扫码的会话
        self._enforce_concurrency_limit()

        session_id = str(uuid.uuid4())[:8]
        session = LoginSession(session_id=session_id, user_id=user_id, domain=domain)
        with self._lock:
            self._sessions[session_id] = session
        # Persist to DB
        from datetime import datetime
        db.save_login_session(session_id, user_id, domain, created_at=datetime.now().isoformat())
        threading.Thread(target=self._run_login, args=(session_id,), daemon=True).start()
        return session

    def _active_login_sessions(self) -> list["LoginSession"]:
        # 仍处于等待扫码阶段的会话（PENDING 时浏览器可能正在启动，driver 尚未赋值，也要计入）
        return [
            s for s in self._sessions.values()
            if s.status in (LoginStatus.PENDING, LoginStatus.SCANNING)
        ]

    def _enforce_concurrency_limit(self):
        active = self._active_login_sessions()
        # 留出 1 个名额给即将创建的新会话
        while len(active) >= self.MAX_CONCURRENT_LOGINS:
            oldest = active.pop(0)
            oldest.aborted = True
            oldest.status = LoginStatus.EXPIRED
            oldest.message = "已被新的登录请求取代"
            self._quit(oldest._driver)
            oldest._driver = None

    def _reap_finished_sessions(self):
        # 清理已结束（成功/失败/超时）且无浏览器的旧会话，避免字典无限增长
        with self._lock:
            done = [
                sid for sid, s in self._sessions.items()
                if s.status in (LoginStatus.EXPIRED, LoginStatus.FAILED) and s._driver is None
            ]
            for sid in done[:-20] if len(done) > 20 else []:
                self._sessions.pop(sid, None)

    def get_session(self, session_id: str, user_id: Optional[str] = None) -> Optional[LoginSession]:
        session = self._sessions.get(session_id)
        if session and user_id and session.user_id != user_id:
            return None
        return session

    def get_courses(self, session_id: str, user_id: Optional[str] = None) -> list[dict]:
        session = self._sessions.get(session_id)
        if not session or not session.cookie:
            return []
        if user_id and session.user_id != user_id:
            return []

        driver = None
        try:
            driver = self._make_driver(headless=True)
            self._inject_cookie(driver, session.domain, session.cookie)
            return self._fetch_course_list(driver, session.domain)
        except Exception:
            return []
        finally:
            self._quit(driver)

    # ----- internal helpers -----

    @staticmethod
    def _normalize_domain(domain: str) -> str:
        domain = domain.strip()
        domain = domain.replace("https://", "").replace("http://", "")
        return domain.rstrip("/")

    def _make_driver(self, headless: bool = True) -> webdriver.Chrome:
        option = webdriver.ChromeOptions()
        if headless:
            option.add_argument("--headless=new")
        option.add_argument("--no-sandbox")
        option.add_argument("--disable-dev-shm-usage")
        option.add_argument("--disable-gpu")
        # 登录/取课程只需短时存活，同样精简内存
        option.add_argument("--disable-extensions")
        option.add_argument("--disable-background-networking")
        option.add_argument("--disable-default-apps")
        option.add_argument("--disable-sync")
        option.add_argument("--mute-audio")
        option.add_argument("--no-first-run")
        option.add_argument("--no-default-browser-check")
        option.add_argument("--disable-features=Translate,MediaRouter,OptimizationHints")
        option.add_argument("--js-flags=--max-old-space-size=256")
        option.add_argument("--window-size=1280,900")

        chromedriver_path = find_cached_chromedriver()
        if chromedriver_path:
            driver = webdriver.Chrome(service=Service(chromedriver_path), options=option)
        else:
            driver = webdriver.Chrome(options=option)
        driver.set_page_load_timeout(30)
        driver.set_script_timeout(15)
        return driver

    def _inject_cookie(self, driver: webdriver.Chrome, domain: str, cookie: str):
        driver.get(f"https://{domain}/")
        driver.delete_all_cookies()
        driver.add_cookie({"name": "sessionid", "value": cookie, "path": "/"})

    def _screenshot(self, driver: webdriver.Chrome) -> Optional[str]:
        # 优先只截二维码所在的 iframe/元素，截不到再退回整页
        qr_selectors = [
            "iframe[src*='qrlogin']",
            "iframe[src*='wx-qrlogin']",
            ".qrcode",
            ".qr-code",
            "#qrcode",
        ]
        for sel in qr_selectors:
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                png = el.screenshot_as_png
                if png:
                    png = self._trim_whitespace(png)
                    return "data:image/png;base64," + base64.b64encode(png).decode("utf-8")
            except Exception:
                continue
        try:
            png = driver.get_screenshot_as_png()
            return "data:image/png;base64," + base64.b64encode(png).decode("utf-8")
        except Exception:
            return None

    @staticmethod
    def _trim_whitespace(png: bytes, pad: int = 12) -> bytes:
        # 把二维码周围的大片白边裁掉，只留少量留白，UI 更好看
        try:
            import io
            from PIL import Image, ImageChops

            img = Image.open(io.BytesIO(png)).convert("RGB")
            # 以白色为背景，diff 出非白区域的包围盒
            bg = Image.new("RGB", img.size, (255, 255, 255))
            diff = ImageChops.difference(img, bg)
            bbox = diff.getbbox()
            if not bbox:
                return png

            left = max(0, bbox[0] - pad)
            top = max(0, bbox[1] - pad)
            right = min(img.width, bbox[2] + pad)
            bottom = min(img.height, bbox[3] + pad)
            cropped = img.crop((left, top, right, bottom))

            out = io.BytesIO()
            cropped.save(out, format="PNG")
            return out.getvalue()
        except Exception:
            # PIL 不可用或出错就返回原图
            return png

    def _run_login(self, session_id: str):
        session = self._sessions.get(session_id)
        if not session:
            return

        driver = None
        try:
            driver = self._make_driver(headless=True)
            # 创建浏览器期间可能已被并发限制取代，立即收尾
            if session.status == LoginStatus.EXPIRED:
                self._quit(driver)
                return
            session._driver = driver

            is_commonui = "www.yuketang.cn" in session.domain
            session.message = "正在打开登录页"

            if is_commonui:
                # 通用版登录页：二维码在 /web 页面的 iframe 中
                driver.get(f"https://{session.domain}/web")
            else:
                # 学校专属域名：打开首页后点登录按钮
                driver.get(f"https://{session.domain}/")
                sleep(2)
                self._click_login_button(driver)

            sleep(3)

            session.qr_code_url = self._screenshot(driver)
            session.status = LoginStatus.SCANNING
            session.message = "请使用微信扫描二维码（首次需关注公众号）"

            waited = 0.0
            while waited < self.MAX_WAIT_SECONDS:
                # 若本会话已被新登录请求取代，立即退出
                if session.aborted or session._driver is None or session.status == LoginStatus.EXPIRED:
                    return

                if self._is_logged_in(driver):
                    cookie = self._extract_sessionid(driver)
                    if cookie:
                        session.cookie = cookie
                        session.status = LoginStatus.CONFIRMED
                        session.message = "登录成功"
                        # Persist confirmed cookie to DB
                        db.update_login_cookie(session.session_id, cookie)
                        return

                shot = self._screenshot(driver)
                if shot and not session.aborted:
                    session.qr_code_url = shot

                sleep(self.POLL_INTERVAL)
                waited += self.POLL_INTERVAL

            if session.status not in (LoginStatus.CONFIRMED, LoginStatus.EXPIRED):
                session.status = LoginStatus.EXPIRED
                session.message = "二维码超时，请重新获取"
        except TimeoutException:
            session.status = LoginStatus.FAILED
            session.message = "页面加载超时，请检查域名是否正确或网络是否通畅"
        except Exception as e:
            # 浏览器被主动关闭导致的 invalid session id 不算真正的错误
            msg = str(e)
            if "invalid session id" in msg or "no such window" in msg or "disconnected" in msg:
                if session.status not in (LoginStatus.CONFIRMED,):
                    session.status = LoginStatus.EXPIRED
                    session.message = "登录会话已结束"
            else:
                session.status = LoginStatus.FAILED
                session.message = f"登录出错: {msg.splitlines()[0][:120]}"
        finally:
            self._quit(driver)
            session._driver = None

    def _is_logged_in(self, driver: webdriver.Chrome) -> bool:
        # 登录成功后会离开 /web 登录页，进入个人主页 / 课程列表
        url = driver.current_url
        if any(k in url for k in ("courselist", "/v2/web/index", "/pro/portal/home", "/v2/web/studentLog")):
            return True
        # 兜底：登录页地址 /web 一旦变化，且已有 sessionid，也视为成功
        if "/web" not in url and "/authorize" not in url and "login" not in url:
            return bool(self._extract_sessionid(driver))
        return False

    def _click_login_button(self, driver: webdriver.Chrome):
        # 学校专属域名首页的登录入口，沿用 main.py 的 login-btn，并补充文本匹配
        selectors = [
            (By.CLASS_NAME, "login-btn"),
            (By.CSS_SELECTOR, "a.loginweb"),
            (By.CSS_SELECTOR, ".login-btn"),
            (By.XPATH, "//a[contains(text(), '登录网页版')]"),
            (By.XPATH, "//*[contains(text(), '登录') or contains(text(), '登 录')]"),
        ]
        for by, value in selectors:
            try:
                el = driver.find_element(by, value)
                el.click()
                return
            except Exception:
                continue

    def _extract_sessionid(self, driver: webdriver.Chrome) -> Optional[str]:
        for c in driver.get_cookies():
            if c["name"] == "sessionid" and c.get("value"):
                return c["value"]
        return None

    def _fetch_course_list(self, driver: webdriver.Chrome, domain: str) -> list[dict]:
        is_commonui = "www.yuketang.cn" in domain
        # 进入站内页面，确保后续 fetch 带上正确的同源 cookie / 头
        landing = f"https://{domain}/v2/web/index" if is_commonui else f"https://{domain}/pro/portal/home"
        driver.get(landing)
        sleep(2)

        # 优先用雨课堂官方 REST API 拉取「我听的课」(identity=2)，比 DOM 抓取稳得多
        courses = self._fetch_courses_via_api(driver, domain)
        if courses:
            return courses

        # API 失败时退回 DOM 抓取（学校专属域名 UI 可能不同）
        return self._parse_dom_courses(driver, domain, is_commonui)

    def _fetch_courses_via_api(self, driver: webdriver.Chrome, domain: str) -> list[dict]:
        script = """
        const cb = arguments[arguments.length - 1];
        fetch('/v2/api/web/courses/list?identity=2', {
          headers: { 'xtbz': 'ykt' },
          credentials: 'include',
        })
          .then(r => r.json())
          .then(d => cb(JSON.stringify(d)))
          .catch(e => cb('ERR ' + e));
        """
        try:
            driver.set_script_timeout(15)
            raw = driver.execute_async_script(script)
        except Exception:
            return []

        if not raw or raw.startswith("ERR"):
            return []

        try:
            data = json.loads(raw)
        except Exception:
            return []

        if data.get("errcode") != 0:
            return []

        courses = []
        for item in data.get("data", {}).get("list", []):
            classroom_id = item.get("classroom_id")
            if not classroom_id:
                continue
            course_info = item.get("course") or {}
            # course.name 是课程名（如「计算机网络」），顶层 name 是班级名
            name = course_info.get("name") or item.get("name") or "未命名课程"
            class_name = item.get("name") or ""
            teacher = (item.get("teacher") or {}).get("name", "")
            courses.append({
                "id": str(classroom_id),
                "name": name,
                "class_name": class_name,
                "teacher": teacher,
                "course_url": f"https://{domain}/v2/web/studentLog/{classroom_id}",
            })
        return courses

    def _parse_dom_courses(self, driver: webdriver.Chrome, domain: str, is_commonui: bool) -> list[dict]:
        # 课程卡片常见的若干 class，逐个尝试
        candidate_selectors = [
            ".course-item",
            ".course-card",
            ".courseList .course",
            ".course-list-item",
            ".el-card",
            "li[class*='course']",
            "div[class*='course-card']",
        ]
        items = []
        for sel in candidate_selectors:
            try:
                found = driver.find_elements(By.CSS_SELECTOR, sel)
                if found:
                    items = found
                    break
            except Exception:
                continue

        courses = []
        for item in items:
            try:
                name = self._first_text(item, [
                    ".course-name", ".name", ".title", ".course-title", "h3", "h4",
                ])
                if not name:
                    raw = (item.text or "").strip().split("\n")
                    name = raw[0].strip() if raw else ""
                if not name:
                    continue

                teacher = self._first_text(item, [
                    ".teacher-name", ".teacher", ".instructor", ".name-teacher",
                ])

                href = ""
                try:
                    href = item.find_element(By.TAG_NAME, "a").get_attribute("href") or ""
                except Exception:
                    try:
                        href = item.get_attribute("href") or ""
                    except Exception:
                        href = ""

                course_id = href.rstrip("/").split("/")[-1] if href else str(uuid.uuid4())[:6]
                course_url = self._build_course_url(domain, href, course_id, is_commonui)

                courses.append({
                    "id": course_id,
                    "name": name,
                    "teacher": teacher,
                    "course_url": course_url,
                })
            except Exception:
                continue
        return courses

    @staticmethod
    def _first_text(element, selectors: list[str]) -> str:
        for sel in selectors:
            try:
                text = element.find_element(By.CSS_SELECTOR, sel).text.strip()
                if text:
                    return text
            except Exception:
                continue
        return ""

    @staticmethod
    def _build_course_url(domain: str, href: str, course_id: str, is_commonui: bool) -> str:
        if href.startswith("http"):
            return href
        if href:
            return f"https://{domain}{href}"
        if is_commonui:
            return f"https://{domain}/v2/web/studentLog/{course_id}"
        return f"https://{domain}/pro/lms/data/{course_id}/studentLog"

    @staticmethod
    def _quit(driver: Optional[webdriver.Chrome]):
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


login_manager = LoginManager()
