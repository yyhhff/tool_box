"""一键发布「PDF 论文翻译」闲鱼商品（前期推广价 1 元/篇）。

前置条件：
1. 已用 goofish auth login --qr 登录（当前账号 xy588751873927）
2. 已在闲鱼 App 里设置过至少一个常用发布地址（否则 DivisionId 为空，发布会被拒）
3. 运行时需带环境变量 GOOFISH_KEEP_PROFILE=1，并清空本地回环代理

用法：
    GOOFISH_KEEP_PROFILE=1 python publish_listing.py

脚本会先读取默认地址；为空则退出并提示，不会提交任何写操作。
发布成功后会回读商品列表核对（CLI 提示 requires_readback）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

CLI = Path(r"D:\code\tool_box\data\cache\pdf2zh-next-venv\Scripts\goofish.exe")
IMG_DIR = Path(r"D:\code\tool_box\data\output\pdf-translate-xianyu-listing\images")

TITLE = "PDF论文翻译英译中 保留公式版式 双语对照+术语对照表"
PRICE = 1.0

DESC = """先说说这个服务具体做什么。英文 PDF 论文发给我，我在原来的 PDF 版面上把译文重建一遍，公式、上下标、图表位置尽量保持原样。不会把文字抠出来丢进 Word 里重排，你拿到的还是一份接近原文的 PDF，读起来省事。

交付会给三个文件：纯中文版 PDF（文件名 mono.pdf），通读用；双语对照版 PDF（文件名 dual.pdf），左原文右译文，逐句核对用；术语对照表 CSV（文件名 glossary.csv），中英术语对照，机器抽取供参考，方便你核对专业词汇。

和普通机翻的差别主要在几个细节。公式、上下标、行内符号保持原样，不会变成一排乱码。图表里的英文标注我不动，像数据流图里的节点名，翻过来反而容易对不上。VulSPG、R-GCN、SPG 这类技术词会锁定，不改名也不误译。异体字统一成标准写法，比如"漏洞"这种词，保证在论文里能正常检索到。图题和正文照常翻译，图表里的代码和标注维持原样。

适合的情况挺多。写毕业论文、学位论文、课程论文，需要交一份能读的英文文献翻译；往期刊投稿、准备 SCI / EI / 核心期刊，想先弄明白外文论文到底在讲什么；计算机、软件工程、人工智能、电子信息、自动化、机械、土木、医学这些工科理科方向的外文文献和英文 PDF 翻译；还有开题报告、文献综述、技术报告这类要参考外文资料的场景。也有人拿它做论文润色对照，看看自己的表述和原文差在哪。简单说，只要你需要论文翻译、学术翻译，又想保留公式版式、能对照原文核对，都可以发来先试译。

流程不复杂。拍下后把 PDF 发到闲鱼聊天，我确认页数和价格就开始翻译，做完直接把三个文件发你，你确认收货就行。

交付时间上，2 页试译大概 10-15 分钟，10 页以内通常当天，10 页以上当天或次日，看文件复杂度。我是人工接单，消息不一定秒回，但当天一定回复。

价格方面，前期推广价 1 元一篇（10 页以内），先拍先翻。超过 10 页拍前先问我一声，免得占太多免费额度。低价只是为了攒评价和跑顺流程，恢复原价前会提前公告。每天限量接单，超出就按当天顺序往后顺。

售后放心。公式、版式明显错乱的，免费重译一次；术语个别拿不准的，你指出来我人工调整。扫描件、图片型 PDF 目前做不了，这类直接退款，不耽误你时间。

最后说明几点。我只提供翻译辅助，不保证学术结论本身正确。文件只用于这次翻译，交付后从本地清理，不会拿去训练或二次传播。涉密、未公开或者你无权处理的文档，麻烦别发给我。"""

# 已上传的图片收据（URL 来自 goofish media upload）
IMAGES_JSON = json.dumps([
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01rXDb9hsDx8D1chua_!!2223401508045-2-xy_chat.png", "width": 800, "height": 800, "size": "82839"},
    {"url": "https://img.alicdn.com/imgextra/i3/2223401508045/O1CN01YRRG501LxeH24P48_!!2223401508045-2-xy_chat.png", "width": 1020, "height": 1320, "size": "361021"},
    {"url": "https://img.alicdn.com/imgextra/i1/2223401508045/O1CN01i9XgSUj2hwK1thdx_!!2223401508045-2-xy_chat.png", "width": 935, "height": 1210, "size": "380654"},
    {"url": "https://img.alicdn.com/imgextra/i4/2223401508045/O1CN01mbATtJbOywB1Wn0m_!!2223401508045-2-xy_chat.png", "width": 753, "height": 483, "size": "127779"},
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01msMZfMvLEUH1chrg_!!2223401508045-2-xy_chat.png", "width": 800, "height": 620, "size": "96734"},
    {"url": "https://img.alicdn.com/imgextra/i1/2223401508045/O1CN01MkY7rF9ZkvD1chua_!!2223401508045-2-xy_chat.png", "width": 800, "height": 800, "size": "50420"},
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01vMw1gvqxDuK1chrg_!!2223401508045-2-xy_chat.png", "width": 800, "height": 620, "size": "28409"},
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01ZVPmX19dtVB1chrg_!!2223401508045-2-xy_chat.png", "width": 800, "height": 620, "size": "50250"},
], ensure_ascii=False)

# 类目识别预演结果：翻译咨询
CATEGORY_JSON = json.dumps({
    "cat_id": 50023914,
    "cat_name": "翻译咨询",
    "channel_cat_id": 201450311,
    "tb_cat_id": 50003935,
}, ensure_ascii=False)


def run(args: list[str], timeout: int = 90) -> tuple[int, str, str]:
    env = os.environ.copy()
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        env.pop(key, None)
    env["GOOFISH_KEEP_PROFILE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    p = subprocess.run(
        [str(CLI), *args, "--format", "json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, env=env,
    )
    return p.returncode, p.stdout, p.stderr


def main() -> int:
    # 0. 前置：登录态
    code, out, err = run(["auth", "status"])
    print("[auth]", out.strip() or err.strip())
    if code != 0 or '"valid": true' not in out:
        print("ERROR: 未登录，请先扫码登录")
        return 1

    # 1. 检查默认地址（空则提示去 App 设置，绝不盲目提交）
    code, out, err = run(["location", "default"])
    try:
        loc = json.loads(out)
    except json.JSONDecodeError:
        print("ERROR: 读取地址失败", out, err)
        return 2
    if not loc.get("division_id"):
        print("\n" + "=" * 60)
        print("发布地址为空，需先在闲鱼 App 设置常用地址：")
        print("  闲鱼 App → 我的 → 设置 → 我的资料/收货地址 → 新增地址")
        print("  （虚拟服务也要设置一个地址才能发布，随便填一个即可）")
        print("设置后重新运行本脚本。当前未提交任何写操作。")
        print("=" * 60)
        return 3
    print("[地址]", loc.get("prov"), loc.get("city"), loc.get("area"), loc.get("division_id"))

    # 2. 防重复：已有在售商品则停止
    code, out, err = run(["item", "list"])
    try:
        items = json.loads(out)
    except json.JSONDecodeError:
        items = {}
    if items.get("total", 0) > 0:
        print(f"ERROR: 账号已有 {items['total']} 个在售商品，为避免重复发布，脚本停止。")
        print("如需覆盖，请先在 App 或 CLI 下架旧商品。")
        return 4

    # 3. 发布
    print("\n准备发布：", TITLE, "| 价格", PRICE, "元 | 8 张图 | 无需邮寄 | 翻译咨询")
    # 注意：price 是位置参数（命令签名 ... {price}），必须放在最后，不能用 --price
    code, out, err = run(
        ["item", "publish", TITLE, DESC, "--images-json", IMAGES_JSON,
         "--category-json", CATEGORY_JSON,
         "--delivery", "无需邮寄", "--format", "json", str(PRICE)],
        timeout=120,
    )
    print("\n[发布返回] code=", code)
    print(out.strip())
    if err.strip():
        print("[stderr]", err.strip()[-1500:])

    # 4. 回读核对（CLI 要求 requires_readback）
    code, out, err = run(["item", "list"])
    print("\n[发布后商品列表]", out.strip() or err.strip())
    if '"valid": true' in out or True:
        print("\n请核对上面商品列表是否出现新商品。若发布返回码非 0 且商品未出现，可安全重试；")
        print("若出现但返回码非 0，说明已提交成功但响应丢失，切勿重复发布。")
    return 0 if code == 0 else 5


if __name__ == "__main__":
    sys.exit(main())
