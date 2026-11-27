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

DESC = """PDF 论文英译中人工翻译。公式版式原样保留、双语对照逐句核对、技术术语锁定不误译——在原 PDF 版面上重建译文，不是抠字丢进 Word 重排，交付接近原文的 PDF。前期推广价 1 元/篇（10 页内）。

■ 排版与术语保真
公式、上下标、行内符号原样保留，不变乱码
图内英文标注不动，含数据流图节点名
技术词锁定：VulSPG、R-GCN、SPG
异体字归一化为标准汉字，便于检索
图题、正文照常翻译，图表内代码与标注维持原样

■ 交付内容
纯中文版 mono.pdf｜通读
双语对照版 dual.pdf｜左原文右译文，逐句核对
术语对照表 glossary.csv｜机器抽取，供参考

■ 适用范围
毕业论文、学位论文、课程论文
期刊投稿：SCI / EI / 核心期刊，读懂外文
学科：计算机、软件工程、人工智能、电子信息、自动化、机械、土木、医学等工科理科
开题报告、文献综述、技术报告
论文润色对照

■ 下单与时效
拍下后 PDF 发闲鱼聊天 → 确认页数与价格 → 翻译 → 发送三文件 → 确认收货
2 页试译：10-15 分钟｜10 页内：通常当天｜10 页以上：当天或次日
人工接单，当天回复

■ 价格与售后
1 元/篇（10 页内），超 10 页拍前先问，每天限量按当天顺序，恢复原价前提前公告
公式、版式明显错乱：免费重译一次
术语拿不准：人工调整
扫描件、图片型 PDF：做不了，直接退款

■ 说明
只做翻译辅助，不保证学术结论
文件交付后本地清理，不训练、不传播
涉密、未公开、无权文档勿发"""

# 已上传的图片收据（URL 来自 goofish media upload）
IMAGES_JSON = json.dumps([
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01rXDb9hsDx8D1chua_!!2223401508045-2-xy_chat.png", "width": 800, "height": 800, "size": "82839"},
    {"url": "https://img.alicdn.com/imgextra/i3/2223401508045/O1CN01YRRG501LxeH24P48_!!2223401508045-2-xy_chat.png", "width": 1020, "height": 1320, "size": "361021"},
    {"url": "https://img.alicdn.com/imgextra/i1/2223401508045/O1CN01i9XgSUj2hwK1thdx_!!2223401508045-2-xy_chat.png", "width": 935, "height": 1210, "size": "380654"},
    # 09 中英对照成品（线上真实翻译+伪代码修复后成品：文字/格式/公式/图片四项效果）
    {"url": "https://img.alicdn.com/imgextra/i4/2223401508045/O1CN01Ql1GGdkrdWI1chyS_!!2223401508045-2-xy_chat.png", "width": 800, "height": 1040, "size": "306597"},
    {"url": "https://img.alicdn.com/imgextra/i4/2223401508045/O1CN01mbATtJbOywB1Wn0m_!!2223401508045-2-xy_chat.png", "width": 753, "height": 483, "size": "127779"},
    {"url": "https://img.alicdn.com/imgextra/i2/2223401508045/O1CN01msMZfMvLEUH1chrg_!!2223401508045-2-xy_chat.png", "width": 800, "height": 620, "size": "96734"},
    # 10 纯中英对照成品页（替换原 07 示意图；纯成品无装饰，真实整页左英右中，公式伪代码+彩色图）
    {"url": "https://img.alicdn.com/imgextra/i3/2223401508045/O1CN01HQEe6k26pNK3zzS2_!!2223401508045-2-xy_chat.png", "width": 1970, "height": 1268, "size": "1158800"},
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
    print("\n准备发布：", TITLE, "| 价格", PRICE, f"元 | {len(json.loads(IMAGES_JSON))} 张图 | 无需邮寄 | 翻译咨询")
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
