"""核实山海惠购是否含小象超市/美团买菜的生鲜商品。只读探测。"""
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
URL = "https://www.shanyaohaicuo.cn/"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(user_agent=UA, locale="zh-CN", viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    try:
        r = page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)
        print("=== 首页状态:", r.status if r else "?", "title:", page.title())

        # 1) 导航/分类文本
        body = page.locator("body").inner_text()
        print("=== 首页正文(前2500字) ===")
        print(body[:2500].replace("\n", " | "))

        # 2) 关键词命中统计
        kws = ["小象", "美团买菜", "买菜", "生鲜", "超市", "叮咚", "盒马", " vegetable", "蔬菜", "水果", "塔斯汀", "外卖", "团购", "券", "红包"]
        print("=== 关键词命中(正文) ===")
        for kw in kws:
            c = body.count(kw)
            if c:
                print(f"  {kw}: {c}")

        # 3) 所有链接文本(href+文本),看分类/频道
        links = page.locator("a")
        print(f"=== 链接数: {links.count()} ===")
        seen = set()
        for i in range(min(links.count(), 120)):
            try:
                t = (links.nth(i).inner_text() or "").strip().replace("\n", " ")
                h = links.nth(i).get_attribute("href") or ""
                if t and (t, h) not in seen:
                    seen.add((t, h))
                    if len(t) <= 30:
                        print(f"  [{t}] -> {h[:80]}")
            except Exception:
                pass
    except Exception as e:
        print("ERR:", str(e)[:200])
    finally:
        b.close()
