# autoyuclass

草飞雨课堂是一套带 Web 控制台的雨课堂自动刷课工具。后端使用 FastAPI + Selenium 执行课程任务，前端提供课程投递、扫码登录、任务排队、实时进度、日志和多用户隔离视图。

## 截图

### 首页

![首页](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/home.png)

### 课程桌面启动

![课程桌面启动](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/screen-boot.png)

### 课程投递

![课程投递](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/course-desktop.png)

### 排队队列

![排队队列](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/queue-panel.png)

### 任务详情

![任务详情](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/task-detail.png)

### 底部操作区

![底部操作区](https://github.com/shiro123444/fuckyuclass/releases/download/readme-assets/actions.png)

## 功能

- 课程链接 + Cookie 手动投递任务
- 微信扫码登录并自动拉取课程列表
- 全站 FIFO 队列，默认最多 3 个 Selenium 任务同时运行
- 每个浏览器用户有独立任务视图和队列位置
- WebSocket 推送任务状态、视频进度、日志和队列变化
- 任务详情页支持查看当前视频、完成度、待刷队列和实时日志
- 前端构建产物可由 FastAPI 直接托管，方便服务器部署

## 运行环境

- Python 3.10+
- Node.js 20+
- Chrome / Chromium
- ChromeDriver，或 Selenium Manager 可自动解析的浏览器环境

## 本地开发

安装后端依赖：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r server/requirements.txt
```

安装前端依赖：

```bash
cd frontend
npm install
```

启动后端：

```bash
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

启动前端开发服务：

```bash
cd frontend
npm run dev -- --host 127.0.0.1
```

访问：

```text
http://127.0.0.1:5173/
```

## 生产部署

拉取代码：

```bash
git clone git@github.com:shiro123444/fuckyuclass.git
cd fuckyuclass
```

安装依赖：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r server/requirements.txt

cd frontend
npm install
npm run build
cd ..
```

启动服务：

```bash
YKT_MAX_CONCURRENT=3 python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
```

访问：

```text
http://服务器IP:8000/
```

建议先以单 worker 运行。当前队列是进程内队列，多 worker 或多实例会各自维护运行槽位和等待队列。

## 配置

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `YKT_MAX_CONCURRENT` | `3` | 同时运行的课程任务数量 |
| `data/yuketang.db` | 自动创建 | SQLite 数据库，保存任务和登录会话 |

`data/` 已加入 `.gitignore`，不要把本地数据库、Cookie 或任务记录提交到仓库。

## 队列机制

任务创建后会进入全站 FIFO 队列：

1. 如果运行槽位未满，任务会立即进入 `running`
2. 如果运行槽位已满，任务保持 `queued`
3. 队列位置会实时刷新到前端
4. 任务完成、失败、取消或删除后释放槽位
5. 后续任务按顺序自动启动

前端用户身份由浏览器中的 `ykt_uid` Cookie 和 `localStorage` UUID 维护。后端会按 `user_id` 过滤 REST 和 WebSocket 数据，用户只能看到自己的任务内容。

## 常用命令

构建前端并写入 `server/static`：

```bash
cd frontend
npm run build
```

检查后端 API：

```bash
curl -H "X-User-Id: demo-user" http://127.0.0.1:8000/api/tasks
curl -H "X-User-Id: demo-user" http://127.0.0.1:8000/api/queue
```

## 目录

```text
frontend/        Vue + Vite 前端
server/          FastAPI 后端、任务队列、登录管理
server/static/   前端生产构建产物
img/screenshots/ README 截图
data/            本地 SQLite 数据库，默认忽略
```

## 注意

本项目会自动化打开浏览器并访问雨课堂页面。请只在你有权限访问的课程和账号中使用，并遵守目标平台规则。
