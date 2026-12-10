"""
配置文件
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent.parent.parent

# 数据库路径
DATABASE_URL = "sqlite:///./workbuddy.db"

# WorkBuddy API 配置（协议来源：github.com/88lin/workbuddy-auto-signin 实测代码）
WORKBUDDY_ENDPOINT_DEFAULT = "https://copilot.tencent.com"

# 凭据文件环境变量覆盖名（与官方签到脚本约定一致）
WORKBUDDY_AUTH_FILE_ENV = "WORKBUDDY_AUTH_FILE"

# 凭据快照存放目录（多账号 bind 时复制客户端凭据到此）
CREDENTIAL_DIR = Path(__file__).parent / "credentials"

# 签到配置
CHECKIN_HOUR = 9
CHECKIN_MINUTE = 0

# 自动迁移配置
AUTO_MIGRATE_ENABLED = False

# HTTP 配置
REQUEST_TIMEOUT = 30  # 秒

# 服务端口配置（TASK-0052：根治端口漂移/开错服务）
# 本工具使用专属端口段 8010-8029，避开 french-learner 的 8000/8001 和 8000 僵尸。
# 真正的端口由服务进程 bind 成功后写进 PORT_FILE；start.bat 与浏览器 helper 都只读该文件，
# 不再各自 netstat 探测再用环境变量传端口（那是开错服务的根因）。
PORT_ENV = "WORKBUDDY_MA_PORT"
DEFAULT_PORT = 8010
FALLBACK_PORTS = list(range(8011, 8030))
SERVICE_NAME = "workbuddy-multi-account"
PORT_FILE = BASE_DIR / "data" / "cache" / "workbuddy-multi-account" / "port.json"


def get_port() -> int:
    """兼容旧调用：返回配置的首选端口；实际监听端口见 PORT_FILE / port_registry。"""
    raw = os.environ.get(PORT_ENV, "").strip()
    if raw.isdigit():
        port = int(raw)
        if 1 <= port <= 65535:
            return port
    return DEFAULT_PORT

# 客户端任务数据根目录（客户端按 uid 分目录存 sidebar-list-snapshot.json）
# 支持环境变量 WORKBUDDY_CLIENT_DATA 覆盖，便于自定义安装位置/测试
CLIENT_DATA_ROOT = Path(os.environ.get("WORKBUDDY_CLIENT_DATA") or str(Path.home() / ".workbuddy"))

# 任务快照/数据库写前备份根目录（迁移时按时间戳建子目录）
SNAPSHOT_BACKUP_DIR = BASE_DIR / "data" / "cache" / "workbuddy-multi-account" / "snapshots"

# 日志配置
LOG_LEVEL = "INFO"
LOG_DIR = BASE_DIR / "data" / "output" / "workbuddy-multi-account"
