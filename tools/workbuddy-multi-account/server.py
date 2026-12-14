"""
WorkBuddy 多账号管理工具 - FastAPI 后端服务器
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
import asyncio
import os
import uvicorn

from config import SERVICE_NAME
from models import init_db
from api import accounts, checkin, chat, second_instance
from services.scheduler import start_scheduler, stop_scheduler
from services import second_instance_service as second_svc
from services import session_sync_service as session_sync

# 双开期间 tasks 列表自动同步间隔（秒）。只在第二实例运行时同步，避免空写 db。
AUTO_SYNC_INTERVAL = 30


async def _auto_sync_loop():
    """双开运行时周期性双向同步 sessions，面板关着也生效（TASK-0156）。"""
    while True:
        await asyncio.sleep(AUTO_SYNC_INTERVAL)
        try:
            if second_svc.query_pids():
                await asyncio.to_thread(session_sync.sync_now)
        except Exception as exc:
            print(f"任务列表自动同步失败（不影响主流程）：{exc}")

# 前端静态目录
STATIC_DIR = Path(__file__).parent / "static"

# 由 main() 在 bind 成功后写入。浏览器 helper 通过 /health 的 service 字段确认
# 端口上的服务确实是本工具，而不是同机其他工具的 8000/8001 页面。
_BOUND_PORT: int | None = None

# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    init_db()
    print("数据库初始化完成")

    # 启动定时任务调度器
    start_scheduler()

    # 启动双开会话同步后台任务
    sync_task = asyncio.create_task(_auto_sync_loop())

    yield
    # 关闭时清理资源
    sync_task.cancel()
    stop_scheduler()
    print("服务器关闭")

# 创建 FastAPI 应用
app = FastAPI(
    title="WorkBuddy 多账号管理工具",
    description="支持多账号管理、自动签到、聊天记录合并与迁移",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源，生产环境应指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(accounts.router)
app.include_router(checkin.router)
app.include_router(chat.router)
app.include_router(second_instance.router)


@app.get("/")
async def root():
    """管理面板首页（禁缓存，避免旧 HTML 遮住新功能）"""
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/health")
async def health_check():
    """健康检查：带服务身份，供浏览器 helper 防止开错服务。"""
    return {"status": "healthy", "service": SERVICE_NAME, "port": _BOUND_PORT}


def main() -> None:
    """先 bind 再启动 uvicorn，端口事实只由本进程产生。"""
    global _BOUND_PORT
    from services.port_registry import (
        PortUnavailable,
        bind_first_available,
        candidate_ports,
        clear_port_file,
        write_port_file,
    )

    ports, strict = candidate_ports()
    try:
        sock, port = bind_first_available(ports)
    except (PortUnavailable, ValueError) as exc:
        print(f"[port] FATAL: cannot bind: {exc}", flush=True)
        raise SystemExit(1)

    _BOUND_PORT = port
    registry = write_port_file(port)
    print(f"[port] bound {port} (strict={strict}); registry={registry}", flush=True)

    # Pass the app OBJECT, not "server:app": uvicorn would re-import the module
    # under a second name, so _BOUND_PORT set here would not be visible to the
    # /health route (it reported port=null during TASK-0052 verification).
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        reload=False,  # reload 会 spawn 子进程，杀父进程后残留占住端口
        log_level="info",
    )
    server = uvicorn.Server(config)
    try:
        server.run(sockets=[sock])
    finally:
        if clear_port_file(expected_pid=os.getpid()):
            print("[port] registry cleared", flush=True)


if __name__ == "__main__":
    main()
