"""探测美团之外的替代数据源：确认公开 Web 商城能否拿到商品名+现价+原价。只读。"""
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

CANDIDATES = [
    "https://www.dingdongfresh.com/",
    "https://www.shanyaohaicuo.cn/",
]

for url in CANDIDATES:
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, locale="zh-CN", viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        try:
            r = page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(4000)
            title = page.title()
            body = page.locator("body").inner_text()[:900].replace("\n", " | ") if page.locator("body").count() else ""
            has_price = any(k in body for k in ("$", "￥", "¥", "现价", "原价"))
            print(f"=== [{r.status if r else '?'}] {url}")
            print(f"title={title!r}")
            print(f"has_price_symbol={has_price}")
            print(f"body={body[:600]}")
        except Exception as e:
            print(f"=== [ERR] {url} -> {str(e)[:150]}")
        finally:
            b.close()
