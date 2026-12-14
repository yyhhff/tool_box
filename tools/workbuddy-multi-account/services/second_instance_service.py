"""
第二 WorkBuddy 实例（双开不同账号）启停服务

机制见 start_second_instance.bat 头部注释（5.13.1 bundle 逆向，TASK-0153）：
单实例锁按 userData 隔离，独立 configDir 即独立锁；真正持会话的是
versions/<ver>/WorkBuddy-app.exe 而非顶层启动壳。

关键约束（TASK-0153 真机踩坑，务必保持）：
- userData = WORKBUDDY_USER_DATA_DIR || join(configDir,"app")，前者优先级更高。
  继承到主账号的 WORKBUDDY_USER_DATA_DIR 会被转发回主窗口 → 必须清洗。
- ELECTRON_RUN_AS_NODE=1（IDE 终端为自身 CLI 注入）会让 app.exe 退化成
  headless node，静默退出不开窗 → 必须清洗。
- 后端进程自身可能从 IDE 终端启动、继承上述脏 env，所以本模块自己构造干净
  env，绝不依赖外部 shell 干净。

本模块只做进程启停，不碰任何云资源、不代替用户登录。
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from config import BASE_DIR

# 第二实例隔离 configDir（与 start_second_instance.bat / 数据地图同路径）
SECOND_CONFIG_DIR = BASE_DIR / "data" / "cache" / "workbuddy-second-config"

# 进程命令行里代表"第二实例"的特征串：隔离 configDir 的目录名。
# 主窗口 userData 为 <home>/.workbuddy/app，不含此串 → 不会误杀。
SECOND_MARKER = "workbuddy-second-config"

# 启动第二实例前必须从继承环境里删除的变量（真机验证过的 13 项，与 bat 对齐）。
# 任一残留都可能导致"启动报成功但无独立窗口"或跨账号串号。
DIRTY_ENV_VARS = (
    "CODEBUDDY_MCP_CONFIG",
    "CODEBUDDY_DOCUMENT_IPC_ADDRESS",
    "CODEBUDDY_DOCUMENT_TOKEN",
    "CODEBUDDY_SESSION_ID",
    "CODEBUDDY_CONVERSATION_MESSAGE_ID",
    "CODEBUDDY_AUTH_FILE_PATH",
    "WORKBUDDY_STARTUP_PID",
    "WORKBUDDY_USER_DATA_DIR",
    "WORKBUDDY_APP_LIFETIME_JOB",
    "WORKBUDDY_PAC_RPC_SOCKET",
    "WORKBUDDY_PAC_RPC_TOKEN",
    "ELECTRON_RUN_AS_NODE",
    "PAC",
)

# Windows 分离进程标志（子进程脱离父控制台，后端服务退出也不连累；DEVNULL 防止挂管道）。
_DETACHED_PROCESS = getattr(subprocess, "DETACHED_PROCESS", 0x8)
_CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)


class SecondInstanceError(RuntimeError):
    """第二实例启停失败，message 直接展示给用户。"""


def clean_env() -> dict:
    """构造启动第二实例的干净 env：删脏变量 + 指向隔离 configDir。"""
    env = dict(os.environ)
    for key in DIRTY_ENV_VARS:
        env.pop(key, None)
    env["WORKBUDDY_CONFIG_DIR"] = str(SECOND_CONFIG_DIR)
    return env


def find_binary() -> str:
    """定位真正的 Electron 二进制（非顶层启动壳）。

    优先级：WORKBUDDY_APP_EXE / WORKBUDDY_EXE 覆盖 > 安装根 versions/<ver> 下最新版
    WorkBuddy-app.exe。复用 auth_helper 的版本排序，避免两处逻辑漂移。
    """
    override = os.environ.get("WORKBUDDY_APP_EXE") or os.environ.get("WORKBUDDY_EXE")
    if override:
        path = os.path.abspath(os.path.expanduser(override))
        if not os.path.isfile(path):
            raise SecondInstanceError(f"WORKBUDDY_APP_EXE 指向的文件不存在：{path}")
        return path

    from services.auth_helper import _latest_app_binary, _runtime_roots

    for root in _runtime_roots():
        binary = _latest_app_binary(root)
        if binary and os.path.isfile(binary):
            return os.path.abspath(binary)
    raise SecondInstanceError(
        "未找到 WorkBuddy-app.exe，请设置 WORKBUDDY_APP_EXE 为完整路径"
    )


def query_pids() -> list[int]:
    """枚举命令行含隔离 configDir 特征的 WorkBuddy 进程 PID（即第二实例）。

    用 PowerShell CIM 查询（与 TASK-0153 真机验收同一手法）。主窗口命令行是
    <home>/.workbuddy/app，不含 SECOND_MARKER，故不会被匹配。
    """
    if sys.platform != "win32":
        return []
    ps_script = (
        "Get-CimInstance Win32_Process -Filter \"Name='WorkBuddy-app.exe'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{SECOND_MARKER}*' }} | "
        "ForEach-Object { $_.ProcessId }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SecondInstanceError(f"查询第二实例进程失败：{exc}") from exc
    if out.returncode != 0:
        raise SecondInstanceError(f"查询第二实例进程失败：{out.stderr.strip() or out.returncode}")
    pids = []
    for line in (out.stdout or "").splitlines():
        line = line.strip()
        if line.isdigit():
            pids.append(int(line))
    return pids


def status() -> dict:
    """返回第二实例状态：running/stopped + pid 列表。"""
    pids = query_pids()
    return {"running": bool(pids), "pids": pids, "config_dir": str(SECOND_CONFIG_DIR)}


def start() -> dict:
    """启动隔离的第二实例；已在运行则幂等返回。

    返回 success/pids/message。DETACHED + 新进程组 + DEVNULL 让子进程脱离后端
    服务，避免 stdout 管道把服务请求挂住（TASK-0153 真机踩过）。
    """
    pids = query_pids()
    if pids:
        return {"success": True, "already_running": True, "pids": pids,
                "message": "第二实例已在运行"}

    binary = find_binary()
    try:
        proc = subprocess.Popen(
            [binary],
            env=clean_env(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP,
            cwd=str(SECOND_CONFIG_DIR.parent),
        )
    except OSError as exc:
        raise SecondInstanceError(f"启动第二实例失败：{exc}") from exc

    # 启动后自动同步一次本地会话，让第二窗口侧栏能看到主账号任务（TASK-0156）。
    # 同步失败不影响进程启动成功，只在 message 里提示。
    sync_note = ""
    try:
        from services import session_sync_service as sync
        result = sync.sync_now()
        sync_note = ("；任务列表已同步" if result.get("ok")
                     else "；任务同步未成功：" + result.get("error", "未知错误"))
    except Exception as exc:  # 同步是增强项，绝不因它让 start 报失败
        sync_note = f"；任务同步未成功：{exc}"

    return {"success": True, "already_running": False, "pid": proc.pid,
            "message": "第二实例已启动，请在新窗口登录另一账号" + sync_note}


def stop() -> dict:
    """精确终止第二实例进程（只杀匹配隔离 userData 特征的 PID）。

    逐个 taskkill /F（不加 /T：每个匹配进程本身就是第二实例进程树成员）。
    匹配不到时如实返回，绝不按进程名泛杀、绝不误伤主窗口。
    """
    pids = query_pids()
    if not pids:
        return {"success": True, "already_stopped": True, "pids": [],
                "message": "未发现运行中的第二实例"}

    failed = []
    for pid in pids:
        try:
            out = subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True, text=True, timeout=15,
            )
            if out.returncode != 0:
                failed.append(pid)
        except (OSError, subprocess.TimeoutExpired):
            failed.append(pid)

    if failed:
        raise SecondInstanceError(
            "以下第二实例进程未能终止：" + ", ".join(str(p) for p in failed)
        )
    return {"success": True, "already_stopped": False, "pids": pids,
            "message": f"已终止第二实例（{len(pids)} 个进程）"}
