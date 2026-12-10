"""
端口注册表（TASK-0052）——端口事实文件的唯一持有者。

根治思路：
1. 服务进程自己 bind + listen，成功后才写 port.json。不存在"bat 探测通过 → 启动前被别人抢走"的竞态。
2. port.json 浏览器 helper / 清理脚本共同读取，是"实际端口"的唯一事实来源；bat 不再靠环境变量猜端口。
3. 带 schema + service 标识；坏文件、旧格式文件、别的服务写的文件一律视为不存在，
   配合 /health 的服务身份校验，保证永远不会打开另一个工具的页面。
"""
from __future__ import annotations

import json
import os
import socket
import tempfile
from datetime import datetime
from pathlib import Path

from config import (
    DEFAULT_PORT,
    FALLBACK_PORTS,
    PORT_ENV,
    PORT_FILE,
    SERVICE_NAME,
)

SCHEMA_VERSION = 1
BIND_HOST = "0.0.0.0"


class PortUnavailable(RuntimeError):
    """所有候选端口都无法绑定。"""


def candidate_ports() -> tuple[list[int], bool]:
    """返回 (候选端口列表, strict)。

    设置 WORKBUDDY_MA_PORT 时只试这一个端口且 strict=True（占用即失败），
    避免手动指定的端口被静默换掉；否则用本工具专属段 8010-8029。
    """
    raw = os.environ.get(PORT_ENV, "").strip()
    if raw:
        if not raw.isdigit() or not (1 <= int(raw) <= 65535):
            raise ValueError(f"invalid {PORT_ENV}: {raw!r}")
        return [int(raw)], True
    return [DEFAULT_PORT] + list(FALLBACK_PORTS), False


def bind_first_available(ports: list[int]) -> tuple[socket.socket, int]:
    """逐个尝试 bind+listen；返回保持监听的 socket 和真实端口。

    刻意不设置 SO_REUSEADDR：Windows 上它允许多进程共享同一端口，
    会让"探测"误报成功，正是本次要根治的竞态来源。
    """
    errors: list[str] = []
    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind((BIND_HOST, port))
            sock.listen(128)
            return sock, port
        except OSError as exc:
            errors.append(f"{port}:{exc.__class__.__name__}")
            sock.close()
    raise PortUnavailable("; ".join(errors) or "no candidate ports")


def write_port_file(port: int, path: Path | None = None) -> Path:
    """原子写入端口事实文件；只在 bind 成功后由服务进程调用。"""
    target = Path(path or PORT_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    port = int(port)
    payload = {
        "schema": SCHEMA_VERSION,
        "service": SERVICE_NAME,
        "port": port,
        "pid": os.getpid(),
        "url": f"http://127.0.0.1:{port}/",
        "health": f"http://127.0.0.1:{port}/health",
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    fd, tmp = tempfile.mkstemp(prefix=".port-", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return target


def read_port_file(path: Path | None = None) -> dict | None:
    """读取并校验端口事实文件；任何损坏/错主/旧格式都返回 None。"""
    target = Path(path or PORT_FILE)
    try:
        with target.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("schema") != SCHEMA_VERSION:
        return None
    if data.get("service") != SERVICE_NAME:
        return None
    port = data.get("port")
    if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
        return None
    if data.get("url") != f"http://127.0.0.1:{port}/":
        return None
    if data.get("health") != f"http://127.0.0.1:{port}/health":
        return None
    return data


def clear_port_file(path: Path | None = None, expected_pid: int | None = None) -> bool:
    """服务正常退出时清理。指定 expected_pid 可防止多实例互相删除。"""
    target = Path(path or PORT_FILE)
    if expected_pid is not None:
        data = read_port_file(target)
        if not data or data.get("pid") != int(expected_pid):
            return False
    try:
        target.unlink()
        return True
    except FileNotFoundError:
        return False
