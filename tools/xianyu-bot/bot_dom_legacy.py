"""闲鱼客服自动回复机器人：本地浏览器常驻，按关键词自动回复买家消息。

只做客服自动回复，不自动收文件、不自动上传工具、不自动回传结果。
首次运行需要在弹出的浏览器里扫码登录闲鱼；登录态保存在 profile_dir。
"""

import hashlib
import json
import logging
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "config.json"
REPLIES_PATH = BASE / "replies.json"
LOG_PATH = BASE / "logs" / "bot.log"


def setup_logging() -> logging.Logger:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("xianyu-bot")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(LOG_PATH, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def pick_reply(text: str, rules: list, default: str) -> str:
    for rule in rules:
        if any(keyword and keyword in text for keyword in rule.get("keywords", [])):
            return rule["reply"]
    return default


def first_visible(page, selector_text: str):
    for raw in selector_text.split(","):
        selector = raw.strip()
        if not selector:
            continue
        try:
            locator = page.locator(selector)
            if locator.count() > 0 and locator.first.is_visible():
                return locator.first
        except Exception:
            continue
    return None


def send_message(page, cfg: dict, text: str) -> bool:
    selectors = cfg["selectors"]
    entry = first_visible(page, selectors["input"])
    if entry is None:
        return False
    entry.click()
    page.keyboard.insert_text(text)
    button = first_visible(page, selectors["send_button"])
    if button is None:
        page.keyboard.press("Enter")
        return True
    button.click()
    return True


def conversation_key(item, fallback_text: str) -> str:
    for attr in ("data-id", "data-conversation-id", "href"):
        value = item.get_attribute(attr)
        if value:
            return hashlib.md5(value.encode("utf-8")).hexdigest()
    return hashlib.md5(fallback_text[:80].encode("utf-8")).hexdigest()


def main() -> int:
    logger = setup_logging()
    cfg = load_json(CONFIG_PATH)
    replies = load_json(REPLIES_PATH)
    rules = replies.get("rules", [])
    default_reply = replies.get("default", "您好，消息已收到，稍后回复。")

    selectors = cfg["selectors"]
    conv_selector = selectors["conversation_item"]
    msg_selector = selectors["message_bubble"]

    last_seen: dict[str, str] = {}
    last_reply: dict[str, float] = {}
    reply_counts: dict[str, int] = {}

    logger.info("启动闲鱼客服机器人，dry_run=%s", cfg.get("dry_run", False))

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=cfg["profile_dir"],
            executable_path=cfg["chrome_path"],
            headless=cfg.get("headless", False),
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(cfg["im_url"], wait_until="domcontentloaded", timeout=60000)
        logger.info("已打开闲鱼消息页，请在浏览器中扫码登录（首次运行）")

        deadline = time.time() + cfg.get("login_wait_sec", 1800)
        logged_in = False
        last_diag = 0.0
        while time.time() < deadline:
            try:
                if page.locator(conv_selector).count() > 0:
                    logged_in = True
                    break
            except Exception:
                pass
            if time.time() - last_diag >= 15:
                last_diag = time.time()
                try:
                    logger.info("等待登录中，当前页面: %s | %s", page.url, page.title())
                except Exception:
                    pass
            page.wait_for_timeout(2000)

        if not logged_in:
            logger.error("等待登录超时，机器人退出")
            context.close()
            return 1

        logger.info("登录完成，开始监听新消息")
        while True:
            try:
                items = page.locator(conv_selector)
                total = min(items.count(), cfg.get("max_conversations_per_round", 20))
                for index in range(total):
                    item = items.nth(index)
                    try:
                        preview = (item.inner_text() or "").strip().replace("\n", " ")
                        key = conversation_key(item, preview)
                        item.click()
                        page.wait_for_timeout(700)

                        bubbles = page.locator(msg_selector)
                        texts = [t.strip() for t in bubbles.all_text_contents() if t.strip()]
                        if not texts:
                            continue
                        latest = texts[-1]

                        if key not in last_seen:
                            last_seen[key] = latest
                            continue
                        if latest == last_seen[key]:
                            continue
                        if time.time() - last_reply.get(key, 0) < cfg.get("cooldown_sec", 45):
                            logger.info("冷却中，跳过会话 %s", key[:8])
                            continue
                        if reply_counts.get(key, 0) >= cfg.get("max_replies_per_conversation", 3):
                            logger.info("回复次数已达上限，跳过会话 %s", key[:8])
                            continue

                        reply = pick_reply(latest, rules, default_reply)
                        logger.info("新消息[%s] %s -> %s", key[:8], latest[:50], reply[:50])

                        if cfg.get("dry_run", False):
                            logger.info("dry_run 模式，不实际发送")
                        elif send_message(page, cfg, reply):
                            last_reply[key] = time.time()
                            reply_counts[key] = reply_counts.get(key, 0) + 1
                            last_seen[key] = reply
                            logger.info("已回复会话 %s", key[:8])
                        else:
                            logger.warning("发送失败，请检查输入框/发送按钮选择器")
                    except Exception as exc:
                        logger.warning("处理会话 %s 失败: %s", index, exc)

                page.wait_for_timeout(cfg.get("poll_interval_sec", 8) * 1000)
            except KeyboardInterrupt:
                logger.info("收到中断，机器人停止")
                break
            except Exception as exc:
                logger.exception("轮询出错: %s", exc)
                page.wait_for_timeout(5000)

        context.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
