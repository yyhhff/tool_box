"""二次核实：山海惠购搜索'小象/买菜/生鲜'、全部商品页有无生鲜超市类目。只读。"""
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
BASE = "https://www.shanyaohaicuo.cn"

def scan(page, label):
    body = page.locator("body").inner_text()
    print(f"=== [{label}] title={page.title()} ===")
    print(body[:1400].replace("\n", " | "))
    hits = {kw: body.count(kw) for kw in ["小象", "买菜", "生鲜", "超市", "蔬菜", "水果", "鸡蛋", "牛奶", "群搜", "无结果", "暂无"]}
    print("  命中:", {k: v for k, v in hits.items() if v})
    print()

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(user_agent=UA, locale="zh-CN", viewport={"width": 1280, "height": 900})
    page = ctx.new_page()

    # 全部商品页
    try:
        page.goto(BASE + "/all", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(4000)
        scan(page, "全部商品 /all")
    except Exception as e:
        print("ERR /all:", str(e)[:150])

    # 搜索页 + 尝试多种 query 参数
    for q in ["小象", "买菜", "生鲜", "蔬菜"]:
        for param in ("q", "keyword", "kw"):
            try:
                page.goto(f"{BASE}/search?{param}={q}", wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(2500)
                body = page.locator("body").inner_text()
                # 只要结果里真的出现该词作为商品,标记
                print(f"[search {param}={q}] 长度={len(body)} 片段={body[:220].replace(chr(10),'|')}")
            except Exception as e:
                print(f"[search {param}={q}] ERR {str(e)[:80]}")
        print("-" * 50)
    b.close()
