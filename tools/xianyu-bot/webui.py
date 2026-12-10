"""闲鱼机器人本地 Web 控制台后端。

只在 127.0.0.1 监听；提供状态、日志、dry_run 开关、话术编辑和机器人启停。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import psutil
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
REPLIES_PATH = BASE / "replies.json"
BOT_SCRIPT = BASE / "bot.py"
LOG_PATH = BASE / "logs" / "bot.log"
WATCH_LOG_PATH = BASE / "logs" / "goofish_watch.log"
WEB_INDEX = BASE / "web" / "index.html"

HOST = "127.0.0.1"
PORT = 8765

app = FastAPI(title="Xianyu Bot Console", docs_url=None, redoc_url=None)

_auth_cache: dict[str, Any] = {"ts": 0.0, "data": {"valid": False, "error": "未检查"}}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_cli_json(text: str) -> Any | None:
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(("{", "[")):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return None


def find_bot_processes() -> list[psutil.Process]:
    found: list[psutil.Process] = []
    for proc in psutil.process_iter(["pid", "cmdline", "create_time", "name"]):
        try:
            cmdline = proc.info.get("cmdline") or []
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        name = str(proc.info.get("name") or "").lower()
        if name not in {"python.exe", "python3.11.exe", "pythonw.exe"}:
            continue
        joined = " ".join(str(x) for x in cmdline)
        if "xianyu-bot" in joined and "bot.py" in joined and "webui.py" not in joined:
            found.append(proc)
    # venv 的 python.exe 会再拉起一个基础解释器，两者命令行相同；只保留子进程，
    # 否则控制台会把同一个机器人显示成两个进程。
    pids = {proc.pid for proc in found}
    leaves: list[psutil.Process] = []
    for proc in found:
        try:
            if any(child.pid in pids for child in proc.children(recursive=True)):
                continue
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        leaves.append(proc)
    return leaves


def cli_env() -> dict[str, str]:
    env = os.environ.copy()
    # 剔除沙箱注入的本地回环代理，避免 goofish-cli 访问国内闲鱼 API 被 502 拦截；
    # 用户自行配置的远程代理不受影响。
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        value = str(env.get(key, "")).lower()
        if value and any(host in value for host in ("127.0.0.1", "localhost", "::1", "0.0.0.0")):
            env.pop(key, None)
    env["GOOFISH_NO_CHROME_BOOTSTRAP"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    # 低内存机器上限制 execjs 拉起的 Node 子进程堆，避免 0xC0000142 初始化失败。
    env["NODE_OPTIONS"] = "--max-old-space-size=128"
    return env


def login_status(force: bool = False) -> dict[str, Any]:
    now = time.time()
    if not force and now - _auth_cache["ts"] < 30:
        return _auth_cache["data"]
    cfg = load_json(CONFIG_PATH)
    cli = str(cfg.get("cli_path") or "")
    if not cli or not Path(cli).exists():
        result = {"valid": False, "error": f"goofish-cli 不存在: {cli}"}
    else:
        try:
            completed = subprocess.run(
                [cli, "auth", "status", "--format", "json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
                env=cli_env(),
            )
            data = parse_cli_json(completed.stdout)
            if isinstance(data, dict) and data.get("valid") is True:
                result = {
                    "valid": True,
                    "nick": data.get("nick") or data.get("tracknick") or "",
                    "tracknick": data.get("tracknick", ""),
                }
            else:
                result = {"valid": False, "error": "未登录或登录态已过期"}
        except (subprocess.TimeoutExpired, OSError) as exc:
            result = {"valid": False, "error": str(exc)}
    _auth_cache["ts"] = now
    _auth_cache["data"] = result
    return result


def tail_text(path: Path, lines: int) -> str:
    if not path.exists():
        return ""
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return "\n".join(content.splitlines()[-lines:])


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_INDEX)


@app.get("/api/status")
def status() -> dict[str, Any]:
    cfg = load_json(CONFIG_PATH)
    procs = find_bot_processes()
    return {
        "bot_running": bool(procs),
        "bot_pids": [p.pid for p in procs],
        "dry_run": bool(cfg.get("dry_run", False)),
        "cooldown_sec": cfg.get("cooldown_sec"),
        "max_replies": cfg.get("max_replies_per_conversation"),
        "cli_path": cfg.get("cli_path"),
        "login": login_status(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


@app.get("/api/logs")
def logs(lines: int = 200) -> dict[str, str]:
    lines = max(1, min(lines, 1000))
    return {"bot": tail_text(LOG_PATH, lines), "watch": tail_text(WATCH_LOG_PATH, lines)}


class DryRunBody(BaseModel):
    value: bool


@app.post("/api/config/dry_run")
def set_dry_run(body: DryRunBody) -> dict[str, Any]:
    cfg = load_json(CONFIG_PATH)
    cfg["dry_run"] = body.value
    save_json(CONFIG_PATH, cfg)
    return {"ok": True, "dry_run": body.value, "need_restart": True}


@app.get("/api/replies")
def get_replies() -> dict[str, str]:
    return {"content": REPLIES_PATH.read_text(encoding="utf-8")}


class RepliesBody(BaseModel):
    content: str


@app.post("/api/replies")
def set_replies(body: RepliesBody) -> dict[str, Any]:
    try:
        data = json.loads(body.content)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"JSON 格式错误: {exc}") from exc
    if not isinstance(data, dict) or "rules" not in data:
        raise HTTPException(status_code=400, detail="必须是包含 rules 的 JSON 对象")
    REPLIES_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "need_restart": True}


@app.post("/api/bot/start")
def start_bot() -> dict[str, Any]:
    procs = find_bot_processes()
    if procs:
        raise HTTPException(status_code=409, detail=f"机器人已在运行: PID {[p.pid for p in procs]}")
    env = cli_env()
    creation_flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    proc = subprocess.Popen(
        [sys.executable, str(BOT_SCRIPT)],
        cwd=str(BASE),
        env=env,
        creationflags=creation_flags,
    )
    time.sleep(1.5)
    return {"ok": True, "pid": proc.pid, "running": proc.poll() is None}


@app.post("/api/bot/stop")
def stop_bot() -> dict[str, Any]:
    procs = find_bot_processes()
    if not procs:
        return {"ok": True, "message": "机器人未运行"}
    targets: list[psutil.Process] = []
    for proc in procs:
        try:
            targets.extend(proc.children(recursive=True))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        targets.append(proc)
    for proc in targets:
        try:
            proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    _, alive = psutil.wait_procs(targets, timeout=5)
    for proc in alive:
        try:
            proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return {"ok": True, "stopped_pids": [p.pid for p in procs]}


@app.post("/api/auth/refresh")
def refresh_auth() -> dict[str, Any]:
    return login_status(force=True)


if __name__ == "__main__":
    WEB_INDEX.parent.mkdir(parents=True, exist_ok=True)
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
