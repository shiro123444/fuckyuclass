'''
Author: LetMeFly, Guo-Chenxu, Crsuh2er0, 420xincheng, tkzzzzzz6
Date: 2023-09-12 20:49:21
LastEditors: LetMeFly.xyz
LastEditTime: 2025-11-13 22:44:00
Description: 开源于https://github.com/LetMeFly666/YuketangAutoPlayer 欢迎issue、PR
'''
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.remote.webelement import WebElement
from typing import List
from time import sleep, monotonic
import glob
import os
import sys
import configparser

try:
    from rich import box
    from rich.align import Align
    from rich.console import Console, Group
    from rich.live import Live
    from rich.panel import Panel
    from rich.progress import BarColumn, Progress, TextColumn
    from rich.table import Table
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


def create_config_template(config_path):
    """创建config.ini模板文件"""
    config = configparser.ConfigParser()
    config['Settings'] = {
        'headless': 'false',
        'course_url': 'https://在此填写你的课程URL',
        'cookie': '在此填写你的sessionid',
        'implicitly_wait': '10'
    }

    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write('; YuketangAutoPlayer 配置文件\n')
            f.write('; headless: 是否无窗口运行 (true/false)，首次使用建议false\n')
            f.write('; course_url: 你的课程地址，必须包含 https:// 协议头\n')
            f.write(';             例如: https://www.yuketang.cn/v2/web/studentLog/12345678\n')
            f.write('; cookie: 你的sessionid值，获取方式见README.md\n')
            f.write('; implicitly_wait: 元素查找超时时间(秒)，一般不需要修改\n\n')
            config.write(f)
    except Exception as e:
        print(f'创建配置文件失败: {e}')


def load_config():
    """从config.ini加载配置"""
    config = configparser.ConfigParser()

    # 优先从可执行文件所在目录查找config.ini（支持打包后的exe）
    config_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'config.ini')

    if not os.path.exists(config_path):
        # 如果exe目录没有，尝试从当前工作目录查找
        config_path = os.path.join(os.getcwd(), 'config.ini')

    if not os.path.exists(config_path):
        # 如果config.ini不存在，创建模板
        print(f'未找到配置文件，正在创建模板: {config_path}')
        create_config_template(config_path)
        print('\n请编辑 config.ini 文件填写你的配置信息后重新运行程序')
        input('按回车键退出...')
        sys.exit(0)

    try:
        config.read(config_path, encoding='utf-8')
        print(f'成功加载配置文件: {config_path}')
        return config
    except Exception as e:
        print(f'读取配置文件失败: {e}')
        input('按回车键退出...')
        sys.exit(1)


# 加载配置
print('='*50)
print('YuketangAutoPlayer - 雨课堂视频自动播放器')
print('='*50)

config = load_config()

# 读取配置项
try:
    IF_HEADLESS = config.getboolean('Settings', 'headless', fallback=False)
    COURSE_URL = config.get('Settings', 'course_url', fallback='')
    COOKIE = config.get('Settings', 'cookie', fallback='')
    IMPLICITLY_WAIT = config.getint('Settings', 'implicitly_wait', fallback=10)
except Exception as e:
    print(f'\n配置文件格式错误: {e}')
    input('按回车键退出...')
    sys.exit(1)

# 验证配置
if not COURSE_URL or not COOKIE or '在此填写' in COURSE_URL or '在此填写' in COOKIE:
    print('\n错误: 检测到配置文件未正确填写!')
    print('请编辑 config.ini 文件，填写正确的 course_url 和 cookie')
    input('按回车键退出...')
    sys.exit(1)

print(f'\n配置信息:')
print(f'  无窗口模式: {IF_HEADLESS}')
print(f'  课程URL: {COURSE_URL[:50]}...' if len(COURSE_URL) > 50 else f'  课程URL: {COURSE_URL}')
print(f'  Cookie已配置: ✓')
print('='*50 + '\n')


option = webdriver.ChromeOptions()

if IF_HEADLESS:
    option.add_argument('--headless')


def find_cached_chromedriver():
    local_driver = os.path.join(os.getcwd(), 'chromedriver')
    if os.path.exists(local_driver) and os.access(local_driver, os.X_OK):
        return local_driver

    cache_pattern = os.path.expanduser('~/.cache/selenium/chromedriver/linux64/*/chromedriver')
    cached_drivers = sorted(glob.glob(cache_pattern), reverse=True)
    for driver_path in cached_drivers:
        if os.path.exists(driver_path) and os.access(driver_path, os.X_OK):
            return driver_path
    return None


print('[启动] 正在启动 Chrome...')
chromedriver_path = find_cached_chromedriver()
if chromedriver_path:
    print(f'[启动] 使用本机 ChromeDriver: {chromedriver_path}')
    driver = webdriver.Chrome(service=Service(chromedriver_path), options=option)
else:
    print('[启动] 未找到本机 ChromeDriver，交给 Selenium Manager 自动解析')
    driver = webdriver.Chrome(options=option)
print('[启动] Chrome 已启动')
driver.maximize_window()
driver.set_page_load_timeout(60)
driver.implicitly_wait(IMPLICITLY_WAIT)
IS_COMMONUI = False

FINISHED_KEYWORDS = ('已完成',)
UNAVAILABLE_KEYWORDS = ('已截止', '已过期', '不可学习', '未开放')


class ProgressReporter:
    def __init__(self):
        self.started_at = monotonic()
        self.scan_round = 0
        self.played_count = 0
        self.completed_count = 0
        self.base_finished = None
        self.stats = None
        self.current_title = '等待开始'
        self.current_status = '初始化'
        self.current_progress = '0.0s'
        self.current_percent = 0
        self.current_muted = False
        self.current_rate = 1
        self.pending_titles = []
        self.logs = []
        self.tui_enabled = RICH_AVAILABLE and sys.stdout.isatty() and os.environ.get('NO_TUI') != '1'
        self.console = Console() if RICH_AVAILABLE else None
        self.live = None

    def elapsed(self):
        seconds = int(monotonic() - self.started_at)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f'{hours:02d}:{minutes:02d}:{seconds:02d}'
        return f'{minutes:02d}:{seconds:02d}'

    def log(self, message):
        self.logs.append(message)
        self.logs = self.logs[-8:]
        if self.tui_enabled:
            self.render()
        else:
            print(message)

    def render(self):
        stats = self.stats or {
            'units': 0,
            'videos': 0,
            'pending': 0,
            'finished': 0,
            'unavailable': 0,
            'locked': 0,
            'skipped': 0,
        }
        if self.base_finished is None:
            self.base_finished = stats['finished']
        done = max(stats['finished'], self.base_finished + self.completed_count)
        done = min(done, stats['videos'])

        summary = Table.grid(expand=True)
        summary.add_column(ratio=1)
        summary.add_column(justify='right')
        summary.add_row(
            Text('YuketangAutoPlayer', style='bold cyan'),
            Text(f'用时 {self.elapsed()}', style='dim'),
        )
        summary.add_row(
            Text(
                f'课程视频 {stats["videos"]}  待刷 {stats["pending"]}  已完成 {stats["finished"]}  '
                f'不可刷 {stats["unavailable"] + stats["locked"]}  本次开始 {self.played_count}  本次完成 {self.completed_count}',
                style='white',
            ),
            Text(f'扫描 {self.scan_round}', style='dim'),
        )

        course_progress = Progress(
            TextColumn('[bold]课程进度[/]'),
            BarColumn(bar_width=None, complete_style='green', finished_style='green', pulse_style='cyan'),
            TextColumn(f'{done}/{stats["videos"]}'),
            expand=True,
        )
        course_task = course_progress.add_task('course', total=max(stats['videos'], 1), completed=done)
        if stats['videos'] == 0:
            course_progress.update(course_task, completed=0)

        video_progress = Progress(
            TextColumn('[bold]当前视频[/]'),
            BarColumn(bar_width=None, complete_style='cyan', finished_style='green', pulse_style='cyan'),
            TextColumn(f'{self.current_percent:.1f}%'),
            expand=True,
        )
        video_progress.add_task('video', total=100, completed=self.current_percent)

        header = Panel(
            Group(summary, Text(''), course_progress),
            border_style='bright_black',
            box=box.ROUNDED,
            padding=(1, 2),
        )

        current = Table.grid(expand=True)
        current.add_column(ratio=1)
        current.add_row(Text(self.current_title, style='bold white'))
        current.add_row(
            Text(
                f'{self.current_status}  {self.current_progress}  '
                f'{"静音" if self.current_muted else "有声"}  {self.current_rate:g}x',
                style='cyan',
            )
        )
        current.add_row(video_progress)
        current_panel = Panel(
            current,
            title='当前播放',
            border_style='cyan',
            box=box.ROUNDED,
            padding=(1, 2),
        )

        queue = Table(show_header=True, header_style='bold bright_black', box=box.SIMPLE_HEAVY, expand=True)
        queue.add_column('#', style='dim', width=3)
        queue.add_column('待刷队列', overflow='fold')
        for index, title in enumerate(self.pending_titles[:8], 1):
            queue.add_row(str(index), title)
        if not self.pending_titles:
            queue.add_row('-', '暂无待刷视频')
        queue_panel = Panel(queue, title='队列', border_style='bright_black', box=box.ROUNDED, padding=(1, 1))

        logs = Table.grid(expand=True)
        logs.add_column()
        for message in self.logs[-8:] or ['等待日志']:
            logs.add_row(Text(message, style='dim'))
        log_panel = Panel(logs, title='日志', border_style='bright_black', box=box.ROUNDED, padding=(1, 2))

        body = Table.grid(expand=True)
        if self.console and self.console.width >= 120:
            body.add_column(ratio=3)
            body.add_column(ratio=2)
            body.add_row(current_panel, queue_panel)
        else:
            body.add_column()
            body.add_row(current_panel)
            body.add_row(queue_panel)
        renderable = Group(header, body, log_panel)

        if self.live is None:
            self.live = Live(renderable, console=self.console, refresh_per_second=4, transient=False)
            self.live.start()
        else:
            self.live.update(renderable)

    def stop(self):
        if self.live is not None:
            self.live.stop()
            self.live = None

    def scan(self, stats, pending_titles):
        self.scan_round += 1
        self.stats = stats
        if self.base_finished is None:
            self.base_finished = stats['finished']
        self.pending_titles = pending_titles
        self.log(
            '[进度] '
            f'扫描轮次: {self.scan_round} | '
            f'课程条目: {stats["units"]} | '
            f'视频: {stats["videos"]} | '
            f'待刷: {stats["pending"]} | '
            f'已跳过: {stats["skipped"]} '
            f'(已完成 {stats["finished"]}, 不可刷 {stats["unavailable"]}, 锁定 {stats["locked"]}) | '
            f'已用时: {self.elapsed()}'
        )

    def start_video(self, title):
        self.played_count += 1
        self.current_title = title
        self.current_status = '打开视频'
        self.current_progress = '0.0s'
        self.current_percent = 0
        if self.pending_titles and self.pending_titles[0] == title:
            self.pending_titles = self.pending_titles[1:]
        self.log(f'[播放] 第 {self.played_count} 个待刷视频: {title}')

    def settings(self, muted, rate):
        self.current_muted = muted
        self.current_rate = rate
        muted_text = '已静音' if muted else '未静音'
        self.log(f'[播放设置] {muted_text} | 倍速: {rate:g}x')

    def playing(self, current, duration, muted, rate, paused):
        if duration and duration > 0:
            percent = min(current / duration * 100, 100)
            duration_text = f'{current:.1f}/{duration:.1f}s ({percent:.1f}%)'
        else:
            percent = 0
            duration_text = f'{current:.1f}s'
        state = '暂停' if paused else '播放中'
        self.current_status = state
        self.current_progress = duration_text
        self.current_percent = percent
        self.current_muted = muted
        self.current_rate = rate
        muted_text = '静音' if muted else '有声'
        self.log(f'[播放进度] {state} | {duration_text} | {muted_text} | {rate:g}x | 总用时 {self.elapsed()}')

    def finished_current(self):
        self.current_status = '完成当前视频'
        self.completed_count += 1
        self.log('[完成] 当前视频已播放完，等待 5 秒后进入下一个')


progress = ProgressReporter()

def str2dic(s):
    d = dict()
    for i in s.split('; '):
        temp = i.split('=')
        d[temp[0]] = temp[1]
    return d


def setCookie(cookies):
    driver.delete_all_cookies()
    for name, value in cookies.items():
        driver.add_cookie({'name': name, 'value': value, 'path': '/'})


def ifVideo(div: WebElement):
    if IS_COMMONUI:  # www.yuketang.cn，非grsbupt.yuketang.cn，属新版ui
        try:
            span = div.find_element(By.CSS_SELECTOR, 'span.leaf-flag')
        except:
            return False
        return '视频' in span.text.strip()
    
    try:
        i = div.find_element(By.TAG_NAME, 'i')
    except:
        return False  # 每个小结后面都存在空行<li>
    i_class = i.get_attribute('class')
    return 'icon--shipin' in i_class


def compact_title(div: WebElement):
    name = unit_name(div)
    progress_text = unit_completion_text(div)
    if progress_text:
        return f'{name} · {progress_text}'
    return name


def unit_name(div: WebElement):
    try:
        return div.find_element(By.CLASS_NAME, 'name-text').text.strip() or '未命名视频'
    except:
        text = ' | '.join(line.strip() for line in div.text.splitlines() if line.strip())
        if len(text) > 100:
            return text[:97] + '...'
        return text or '未命名视频'


def unit_completion_text(div: WebElement):
    try:
        complete_td = div.find_element(By.CLASS_NAME, 'complete-td')
    except:
        return ''

    text = ' '.join(line.strip() for line in complete_td.text.splitlines() if line.strip())
    text = text.replace(' 详情', '').replace('详情', '').strip()
    if text:
        return text

    html = complete_td.get_attribute('innerHTML') or ''
    if '已完成' in html:
        return '已完成'
    return ''


def is_locked(div: WebElement):
    for i in div.find_elements(By.TAG_NAME, 'i'):
        i_class = i.get_attribute('class') or ''
        if 'icon--suo' in i_class:
            return True
    return False


def matched_keyword(text, keywords):
    return any(keyword in text for keyword in keywords)


def has_finished_mark(div: WebElement):
    return matched_keyword(unit_completion_text(div), FINISHED_KEYWORDS)


def is_unavailable(div: WebElement):
    return matched_keyword(div.text + ' ' + unit_completion_text(div), UNAVAILABLE_KEYWORDS)


def getAllvideos_notFinished(allClasses: List[WebElement]):
    driver.implicitly_wait(0.1)  # 找不到元素时会找满implicitly_wait秒
    allVideos = []
    stats = {
        'units': len(allClasses),
        'videos': 0,
        'pending': 0,
        'finished': 0,
        'unavailable': 0,
        'locked': 0,
        'skipped': 0,
    }
    for thisClass in allClasses:
        if not ifVideo(thisClass):
            continue

        stats['videos'] += 1
        if is_locked(thisClass):
            stats['locked'] += 1
            stats['skipped'] += 1
        elif has_finished_mark(thisClass):
            stats['finished'] += 1
            stats['skipped'] += 1
        elif is_unavailable(thisClass):
            stats['unavailable'] += 1
            stats['skipped'] += 1
        else:
            allVideos.append(thisClass)

    stats['pending'] = len(allVideos)
    progress.scan(stats, [compact_title(video) for video in allVideos])
    driver.implicitly_wait(IMPLICITLY_WAIT)
    return allVideos


def get1video_notFinished(allClasses: List[WebElement]):
    for thisClass in allClasses:
        if ifVideo(thisClass) and not is_locked(thisClass) and not has_finished_mark(thisClass) and not is_unavailable(thisClass):
            return thisClass
    return None


homePageURL = 'https://' + COURSE_URL.split('https://')[1].split('/')[0] + '/'
if 'www.yuketang.cn' in homePageURL:
    IS_COMMONUI = True
# driver.get('https://grsbupt.yuketang.cn/')
print(f'[登录] 正在打开雨课堂首页: {homePageURL}')
driver.get(homePageURL)
print('[登录] 正在写入 sessionid cookie')
setCookie({'sessionid': COOKIE})
print('[登录] 正在打开课程页')
driver.get(COURSE_URL)
sleep(3)
print(f'[登录] 当前页面: {driver.current_url}')
if 'pro/portal/home' in driver.current_url:
    print('cookie失效或设置有误，请重设cookie或选择每次扫码登录')
    driver.get(homePageURL)
    driver.find_element(By.CLASS_NAME, 'login-btn').click()
    print("请扫码登录")
    while 'courselist' not in driver.current_url:  # 判断是否已经登录成功
        sleep(0.5)
    print('登录成功')
    driver.get(COURSE_URL)


def change2speed2():
    try:
        speedbutton = driver.find_element(By.TAG_NAME, 'xt-speedbutton')
        ActionChains(driver).move_to_element(speedbutton).perform()
        ul = speedbutton.find_element(By.TAG_NAME, 'ul')
        lis = ul.find_elements(By.TAG_NAME, 'li')
        li_speed2 = lis[0]
        diffY = speedbutton.location['y'] - li_speed2.location['y']
        # 我也不知道为啥要一点一点移动上去，反正直接移动上去的话，点击是无效的
        for i in range(diffY // 10):  # 可能不是一个好算法
            ActionChains(driver).move_by_offset(0, -10).perform()
            sleep(0.5)
        sleep(0.8)
        ActionChains(driver).click().perform()
    except Exception as e:
        print(f'[播放设置] 倍速按钮设置失败，改用脚本强制 2x: {e}')

    driver.execute_script('document.querySelector("video").playbackRate = 2;')
    return driver.execute_script('return document.querySelector("video").playbackRate;')


def mute1video():
    if not driver.execute_script('return document.querySelector("video").muted;'):
        try:
            voice = driver.find_element(By.TAG_NAME, 'xt-volumebutton')
            ActionChains(driver).move_to_element(voice).perform()
            ActionChains(driver).click().perform()
        except Exception as e:
            print(f'[播放设置] 静音按钮设置失败，改用脚本强制静音: {e}')

    driver.execute_script('document.querySelector("video").muted = true; document.querySelector("video").volume = 0;')
    return driver.execute_script('return document.querySelector("video").muted;')


def finish1video():
    if IS_COMMONUI:
        # TODO: WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "xxx")))
        # then remove the sleep before calling function finish1video
        # todo中改动较大需测试面较广，先用sleep代替
        scoreList = driver.find_element(By.ID, 'tab-student_school_report')
        scoreList.click()
        allClasses = driver.find_elements(By.CLASS_NAME, 'study-unit')
    else:
        allClasses = driver.find_elements(By.CLASS_NAME, 'leaf-detail')
    progress.log('正在寻找未完成的视频，请耐心等待')
    allVideos = getAllvideos_notFinished(allClasses)
    if not allVideos:
        return False
    video = allVideos[0]
    progress.start_video(compact_title(video))
    driver.execute_script('arguments[0].scrollIntoView(false);', video)
    if IS_COMMONUI:
        span = video.find_element(By.TAG_NAME, 'span')
        span.click()
    else:
        video.click()
    progress.log('正在播放')
    driver.switch_to.window(driver.window_handles[-1])
    WebDriverWait(driver, 10).until(lambda x: driver.execute_script('video = document.querySelector("video"); console.log(video); return video;'))  # 这里即使2次sleep3s选中的video还是null
    driver.execute_script(
        'videoPlay = setInterval(function() {'
        'const currentVideo = document.querySelector("video");'
        'if (!currentVideo) { return; }'
        'currentVideo.muted = true; currentVideo.volume = 0; currentVideo.playbackRate = 2;'
        'if (currentVideo.paused) {currentVideo.play();}'
        '}, 50);'
    )
    driver.execute_script('addFinishMark = function() {finished = document.createElement("span"); finished.setAttribute("id", "LetMeFly_Finished"); document.body.appendChild(finished); console.log("Finished");}')
    driver.execute_script(
        'lastDuration = 0; setInterval(() => {'
        'const currentVideo = document.querySelector("video");'
        'if (!currentVideo) { return; }'
        'nowDuration = currentVideo.currentTime;'
        'if (nowDuration < lastDuration) {addFinishMark()};'
        'lastDuration = nowDuration'
        '}, 200)'
    )
    driver.execute_script('video.addEventListener("pause", () => {document.querySelector("video").play()})')
    muted = mute1video()
    rate = change2speed2()
    progress.settings(muted, rate or 1)
    while True:
        if driver.execute_script('return document.querySelector("#LetMeFly_Finished");'):
            progress.finished_current()
            sleep(5)  # 再让它播5秒
            driver.close()
            driver.switch_to.window(driver.window_handles[-1])
            return True
        else:
            video_status = driver.execute_script(
                'const currentVideo = document.querySelector("video");'
                'currentVideo.muted = true; currentVideo.volume = 0; currentVideo.playbackRate = 2;'
                'return {current: currentVideo.currentTime || 0, duration: currentVideo.duration || 0, '
                'muted: currentVideo.muted, rate: currentVideo.playbackRate || 1, paused: currentVideo.paused};'
            )
            progress.playing(
                video_status['current'],
                video_status['duration'],
                video_status['muted'],
                video_status['rate'],
                video_status['paused'],
            )
            sleep(3)
    return False


while finish1video():
    driver.refresh()
    sleep(5)  # thanks for @420xincheng's #8
progress.stop()
driver.quit()
print('恭喜你！全部播放完毕')
sleep(5)
