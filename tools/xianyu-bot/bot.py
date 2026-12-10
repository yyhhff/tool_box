"""闲鱼客服自动回复机器人 v2：基于 goofish-cli 的 WebSocket 消息流。

不再轮询页面 DOM，而是调用 goofish-cli 的：
    goofish auth status / auth login --qr
    goofish message watch        # 输出 JSONL 事件
    goofish message send         # 发送文本

只做客服自动回复；收 PDF、上传工具、回传结果仍由人工完成。
登录态由 goofish-cli 保存在 ~/.goofish-cli/cookies.json，不写入本目录。
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
REPLIES_PATH = BASE / "replies.json"
LOG_PATH = BASE / "logs" / "bot.log"
WATCH_ERR_PATH = BASE / "logs" / "goofish_watch.log"

# WorkBuddy/沙箱会给进程注入本地回环代理，闲鱼是国内站点，经它转发会 502。
# 只剔除指向本机的代理变量；用户自行配置的远程代理保持不变。
_PROXY_ENV_KEYS = (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "all_proxy",
)
_LOCAL_PROXY_HOSTS = ("127.0.0.1", "localhost", "::1", "0.0.0.0")


def clean_cli_env(base: dict[str, str] | None = None) -> dict[str, str]:
    """复制环境并剔除本地回环代理，避免 goofish-cli 访问闲鱼 API 被 502 拦截。"""
    env = dict(os.environ if base is None else base)
    for key in _PROXY_ENV_KEYS:
        value = str(env.get(key, "")).lower()
        if value and any(host in value for host in _LOCAL_PROXY_HOSTS):
            env.pop(key, None)
    return env


def setup_logging(level_name: str = "INFO") -> logging.Logger:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("xianyu-bot")
    logger.setLevel(getattr(logging, str(level_name).upper(), logging.INFO))
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_cli_json(text: str) -> Any | None:
    """goofish-cli 把日志写 stderr，JSON 写 stdout；兼容单个 JSON 和 JSON 数组。"""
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


def run_cli(cfg: dict[str, Any], args: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    env = clean_cli_env()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    cmd = [str(cfg["cli_path"]), *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def check_auth(cfg: dict[str, Any], logger: logging.Logger) -> dict[str, Any] | None:
    try:
        result = run_cli(cfg, ["auth", "status", "--format", "json"], timeout=45)
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("检查登录态失败: %s", exc)
        return None
    data = parse_cli_json(result.stdout)
    if isinstance(data, dict) and data.get("valid") is True:
        return data
    logger.info("当前没有有效登录态")
    return None


def ensure_login(cfg: dict[str, Any], logger: logging.Logger) -> dict[str, Any] | None:
    if not cfg.get("auto_login", True):
        logger.error("未登录且 auto_login=false，请先运行 goofish auth login --qr")
        return None
    timeout = int(cfg.get("qr_timeout_sec", 300))
    logger.info("启动扫码登录，请在弹出的浏览器里用闲鱼 App 扫码（%d 秒内）", timeout)
    try:
        result = run_cli(
            cfg,
            ["auth", "login", "--qr", "--qr-timeout", str(timeout), "--format", "json"],
            timeout=timeout + 90,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.error("扫码登录命令执行失败: %s", exc)
        return None
    data = parse_cli_json(result.stdout)
    if result.returncode != 0 or not isinstance(data, dict):
        logger.error("扫码登录失败: %s", (result.stderr or result.stdout)[-600:])
        return None
    logger.info("扫码登录完成，登录态已由 goofish-cli 保存")
    return check_auth(cfg, logger)


def pick_reply(text: str, rules: list[dict[str, Any]], default: str) -> str:
    for rule in rules:
        if any(keyword and keyword in text for keyword in rule.get("keywords", [])):
            return str(rule["reply"])
    return default


def resolve_peer_id(
    cfg: dict[str, Any], cid: str, sender_id: str, my_id: str, logger: logging.Logger
) -> str:
    """事件里没带 send_user_id 时，从会话历史里找对方 ID。"""
    try:
        result = run_cli(
            cfg,
            ["message", "history", cid, "--limit", "10", "--format", "json"],
            timeout=45,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("拉取会话历史失败: %s", exc)
        return ""
    data = parse_cli_json(result.stdout)
    if isinstance(data, dict):
        data = data.get("messages") or data.get("data") or []
    if not isinstance(data, list):
        return ""
    for item in reversed(data):
        if not isinstance(item, dict):
            continue
        uid = str(item.get("send_user_id") or "")
        if uid and uid != my_id:
            return uid
    return ""


def send_reply(
    cfg: dict[str, Any], cid: str, toid: str, text: str, logger: logging.Logger
) -> bool:
    timeout = int(cfg.get("send_timeout_sec", 60))
    try:
        result = run_cli(
            cfg,
            ["message", "send", cid, toid, "--text", text, "--format", "json"],
            timeout=timeout,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("发送失败: %s", exc)
        return False
    data = parse_cli_json(result.stdout)
    if result.returncode == 0 and isinstance(data, dict) and data.get("ok") is True:
        return True
    logger.warning("发送失败: %s", (result.stderr or result.stdout)[-600:])
    return False


def handle_event(
    event: dict[str, Any],
    cfg: dict[str, Any],
    replies: dict[str, Any],
    my_id: str,
    state: dict[str, Any],
    logger: logging.Logger,
) -> None:
    if event.get("event") != "message":
        return
    content_type = event.get("content_type")
    if content_type not in (None, 1, 101):
        return
    text = str(event.get("send_message") or "").strip()
    if not text:
        return

    sender_id = str(event.get("send_user_id") or "")
    if my_id and sender_id == my_id:
        return
    cid = str(event.get("cid") or "")
    if not cid:
        return

    now = time.time()
    seen = state["seen"]
    for key, ts in list(seen.items()):
        if now - ts > 600:
            seen.pop(key, None)
    signature = f"{cid}|{sender_id}|{text}"
    if signature in seen:
        return
    seen[signature] = now

    if cid in state["last_reply"] and now - state["last_reply"][cid] < float(
        cfg.get("cooldown_sec", 45)
    ):
        logger.info("冷却中，跳过会话 %s", cid[-8:])
        return
    if state["reply_counts"].get(cid, 0) >= int(
        cfg.get("max_replies_per_conversation", 3)
    ):
        logger.info("回复次数已达上限，跳过会话 %s", cid[-8:])
        return

    reply = pick_reply(text, replies.get("rules", []), str(replies.get("default", "")))
    if not reply:
        return
    logger.info("新消息[%s] %s -> %s", cid[-8:], text[:60], reply[:60])

    toid = sender_id or resolve_peer_id(cfg, cid, sender_id, my_id, logger)
    if not toid:
        logger.warning("找不到对方 ID，跳过会话 %s", cid[-8:])
        return

    if cfg.get("dry_run", False):
        logger.info("dry_run 模式，不实际发送")
    elif not send_reply(cfg, cid, toid, reply, logger):
        return

    state["last_reply"][cid] = now
    state["reply_counts"][cid] = state["reply_counts"].get(cid, 0) + 1
    logger.info("已处理会话 %s", cid[-8:])


def watch_once(
    cfg: dict[str, Any],
    replies: dict[str, Any],
    my_id: str,
    state: dict[str, Any],
    logger: logging.Logger,
) -> bool:
    """启动一次 message watch，返回是否应当停止。"""
    WATCH_ERR_PATH.parent.mkdir(parents=True, exist_ok=True)
    with WATCH_ERR_PATH.open("a", encoding="utf-8") as err_log:
        env = clean_cli_env()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        proc = subprocess.Popen(
            [str(cfg["cli_path"]), "message", "watch", "--format", "json"],
            stdout=subprocess.PIPE,
            stderr=err_log,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        logger.info("已连接 goofish-cli 消息流")
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(event, dict):
                    continue
                try:
                    handle_event(event, cfg, replies, my_id, state, logger)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("处理消息出错: %s", exc)
        except KeyboardInterrupt:
            logger.info("收到中断，机器人停止")
            return True
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    logger.warning("goofish-cli 消息流断开，exit=%s（详见 %s）", proc.returncode, WATCH_ERR_PATH)
    return False


def main() -> int:
    cfg = load_json(CONFIG_PATH)
    logger = setup_logging(cfg.get("log_level", "INFO"))
    replies = load_json(REPLIES_PATH)
    cli_path = Path(str(cfg["cli_path"]))
    if not cli_path.exists():
        logger.error("goofish-cli 不存在: %s", cli_path)
        return 2
    logger.info("goofish-cli: %s", cli_path)
    logger.info("dry_run=%s，首次启动建议保持 true 看日志", cfg.get("dry_run", False))
    logger.info("正在检查闲鱼登录态，首次启动可能需要 10~20 秒")

    auth = check_auth(cfg, logger)
    if auth is None:
        auth = ensure_login(cfg, logger)
    if auth is None:
        return 2
    my_id = str(auth.get("unb") or "")
    logger.info("已登录: %s", auth.get("nick") or auth.get("tracknick") or my_id[:8])

    state: dict[str, Any] = {"seen": {}, "last_reply": {}, "reply_counts": {}}
    restarts = 0
    max_restarts = int(cfg.get("max_restarts", 10))
    while restarts <= max_restarts:
        should_stop = watch_once(cfg, replies, my_id, state, logger)
        if should_stop:
            return 0
        restarts += 1
        if restarts > max_restarts:
            break
        auth = check_auth(cfg, logger)
        if auth is None:
            auth = ensure_login(cfg, logger)
        if auth is None:
            return 2
        my_id = str(auth.get("unb") or "")
        delay = float(cfg.get("watch_restart_sec", 5))
        logger.info("%s 秒后重连（第 %d 次）", delay, restarts)
        time.sleep(delay)

    logger.error("重连次数已达上限，机器人退出")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
