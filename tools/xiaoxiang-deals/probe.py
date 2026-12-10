"""子任务 1 连通性探测：小象超市 Web 端（maicai.meituan.com）能否打开、是否需要登录、页面/接口里有没有商品与价格字段。

只做只读探测，不做登录、不落库、不抓取商品数据。输出诊断信息供人工判断。
用法：python tools/xiaoxiang-deals/probe.py
"""

import json
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    raise SystemExit("缺少 playwright，请先执行：pip install playwright && playwright install chromium")

ROOT = Path(__file__).resolve().parents[2]
SHOT_DIR = ROOT / "data" / "output" / "xiaoxiang-deals"
SHOT_DIR.mkdir(parents=True, exist_ok=True)

BASE = "https://maicai.meituan.com/"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def main():
    report = {
        "url": BASE,
        "title": "",
        "final_url": "",
        "http_status": None,
        "console_errors": [],
        "api_hits": [],
        "login_hints": [],
        "price_hints": [],
        "body_text_head": "",
        "screenshot": "",
    }
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            user_agent=UA,
            viewport={"width": 1280, "height": 900},
            locale="zh-CN",
        )
        page = ctx.new_page()
        page.on("console", lambda m: report["console_errors"].append(m.text[:200])
                if m.type == "error" else None)

        def on_response(resp):
            u = resp.url
            if any(k in u for k in ("/api/", "catalog", "product", "goods", "sku", "search", "home")):
                if resp.request.resource_type in ("xhr", "fetch"):
                    report["api_hits"].append({"status": resp.status, "url": u[:180]})

        page.on("response", on_response)

        try:
            resp = page.goto(BASE, wait_until="domcontentloaded", timeout=45000)
            report["http_status"] = resp.status if resp else None
        except Exception as e:
            report["console_errors"].append(f"goto failed: {e}")
            browser.close()
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1

        try:
            page.wait_for_timeout(6000)
        except Exception:
            pass

        report["title"] = page.title()
        report["final_url"] = page.url
        text = page.locator("body").inner_text() if page.locator("body").count() else ""
        report["body_text_head"] = text[:1200]

        lower = text.lower()
        for kw in ("登录", "登陆", "验证码", "扫码", "美团账号", "手机号", "立即登录"):
            if kw in text:
                report["login_hints"].append(kw)
        for kw in ("￥", "¥", "原价", "现价", "出清", "特价", "折扣", "元"):
            if kw in text:
                report["price_hints"].append(kw)

        shot = SHOT_DIR / "probe_home.png"
        page.screenshot(path=str(shot), full_page=False)
        report["screenshot"] = str(shot)

        browser.close()

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
