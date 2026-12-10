"""穷举探测小象超市可能的 Web 商城入口，避免仅凭首页落地页就下结论。只读探测。"""

from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

CANDIDATES = [
    "https://maicai.meituan.com/home",
    "https://maicai.meituan.com/index",
    "https://maicai.meituan.com/mall",
    "https://maicai.meituan.com/store",
    "https://maicai.meituan.com/waimai",
    "https://i.meituan.com/",
    "https://h5.waimai.meituan.com/waimai/mindex/home",
    "https://Peisong.meituan.com/",
]

for url in CANDIDATES:
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, locale="zh-CN")
        page = ctx.new_page()
        try:
            r = page.goto(url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(2500)
            title = page.title()
            final = page.url
            body = page.locator("body").inner_text()[:150].replace("\n", " ") if page.locator("body").count() else ""
            has_login = any(k in body for k in ("登录", "登陆", "验证码", "扫码"))
            has_goods = any(k in body for k in ("￥", "¥", "加入购物车", "出清", "特价"))
            print(f"[{r.status if r else '?'}] {url}")
            print(f"    title={title!r} final={final[:90]!r}")
            print(f"    login={has_login} goods={has_goods} body={body[:100]!r}")
        except Exception as e:
            print(f"[ERR] {url} -> {str(e)[:120]}")
        finally:
            b.close()
