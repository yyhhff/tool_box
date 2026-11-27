# -*- coding: utf-8 -*-
"""闲鱼商品图 10：纯成品中英对照页（无装饰，高分辨率）。

与 09_中英对照示例.png 互补：
- 09 是「四卖点卡片 + 局部放大」的加工版示例图；
- 本图是「原汁原味的真实中英对照成品页」：直接把双语 PDF 高分辨率渲染，
  裁到页面内容边界并留极小白边，不加任何标题、说明、蓝条、页脚或边框，
  观感与 02/03 成品示例页一致。

素材：D:/code/tool_box/data/cache/p5_dual.pdf
      单页 1224x792pt；左半页(0-612pt)英文原文，右半页(612-1224pt)中文译文。
      上半部为 Algorithm 1 伪代码对照（右侧中文栏的伪代码用英文原文覆盖，
      清晰完整）；下半部为 Fig.3/Fig.4 彩色示意图。
      页面底部的 IEEE 授权声明与页码属于真实成品特征，原样保留。

运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_original_bilingual.py
"""

from pathlib import Path

import pymupdf
from PIL import Image

IMG = Path("D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images")
SRC = Path("D:/code/tool_box/data/cache/p5_dual.pdf")
OUT = IMG / "10_原始中英对照页.png"

ZOOM = 1.8          # 1224x792pt -> 约 2204x1426px，正文与公式符号清晰
WHITE_THRESHOLD = 245  # 灰度低于此值视为页面内容
PAD = 14            # 内容外保留的极小白边（px）


def content_bbox(img: Image.Image) -> tuple[int, int, int, int]:
    """检测页面内容的像素边界（全白区域不计入）。"""
    mask = img.convert("L").point(lambda v: 0 if v >= WHITE_THRESHOLD else 255)
    bbox = mask.getbbox()
    if bbox is None:
        raise RuntimeError("页面渲染结果为空（未检测到任何非白内容）")
    return bbox  # (left, top, right, bottom)，right/bottom 为开区间


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(SRC)
    if doc.page_count != 1:
        raise RuntimeError(f"期望单页，实际 {doc.page_count} 页")
    page = doc[0]

    # 整页高分辨率渲染为 RGB，不裁剪、不标注
    pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM),
                          clip=page.rect, alpha=False)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    doc.close()

    # 裁到内容边界 + 极小留白，画布即成品页本身
    left, top, right, bottom = content_bbox(img)
    left = max(0, left - PAD)
    top = max(0, top - PAD)
    right = min(pix.width, right + PAD)
    bottom = min(pix.height, bottom + PAD)
    out = img.crop((left, top, right, bottom))

    out.save(OUT)
    print(f"saved {OUT.name} size={out.size} bytes={OUT.stat().st_size} "
          f"raw={(pix.width, pix.height)} crop={(left, top, right, bottom)}")


if __name__ == "__main__":
    main()
