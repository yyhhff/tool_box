# -*- coding: utf-8 -*-
"""闲鱼商品图 09：中英对照示例页（真实 PDF 第 5 页截图 + 两处局部放大）。

视觉基线沿用 tools/xianyu-bot/make_listing_extras.py：
800px 宽 / 白底 / 顶部 10px #2563EB 蓝条 / 微软雅黑 / Tailwind 色板 / 无 emoji。

运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_bilingual_sample.py
"""

from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont

IMG = Path("D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images")
SRC = Path(
    "D:/code/tool_box/data/output/translate_compare/toolB_full/"
    "Vu1SPG_Vulnerability_detection_based_on_slice_property_graph_representation_learning.zh-CN.dual.pdf"
)
OUT = IMG / "09_中英对照示例.png"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

WHITE = (255, 255, 255)
BLUE = (37, 99, 235)       # #2563EB 品牌蓝
BLUE_DARK = (29, 78, 216)  # #1D4ED8 强调蓝
BLUE_50 = (239, 246, 255)  # #EFF6FF 浅蓝卡
GRAY_200 = (229, 231, 235)  # #E5E7EB 描边
GRAY_400 = (156, 163, 175)  # #9CA3AF 页脚
GRAY_500 = (107, 114, 128)  # #6B7280 副标题
GRAY_800 = (31, 41, 55)     # #1F2937 主文字

CANVAS_W = 800
CANVAS_H = 1000
MARGIN = 56
IMG_W = 688  # 800 - 56*2

# 4x 渲染图上的裁剪区域（单位：渲染像素，页面尺寸 4896x3168）
FORMULA_CROP = (1200, 400, 2180, 780)   # Algorithm 1 伪代码 + 公式
FIGURE_CROP = (1208, 2208, 2184, 2584)  # Fig.4 彩色节点/边（英文标注）


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def ctext(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
          fnt: ImageFont.FreeTypeFont, fill) -> None:
    d.text((cx, cy), text, font=fnt, fill=fill, anchor="mm")


def render_page() -> Image.Image:
    """以 4x 分辨率渲染双语 PDF 第 5 页（索引 4）。"""
    doc = pymupdf.open(SRC)
    pix = doc[4].get_pixmap(matrix=pymupdf.Matrix(4, 4), alpha=False)
    full = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    doc.close()
    return full


def trim_white(page: Image.Image) -> Image.Image:
    """去掉页面外围大白边，使缩放到 688px 后正文尽量大。

    渲染边缘有极淡的非纯白像素，直接 getbbox() 会把整页算作内容，
    所以用阈值把接近白的像素归零后再取边界。
    """
    mask = page.convert("L").point(lambda p: 255 if p < 230 else 0)
    bbox = mask.getbbox()
    if bbox:
        pad = 24
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(page.width, bbox[2] + pad), min(page.height, bbox[3] + pad))
        page = page.crop(bbox)
    return page


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    full = render_page()
    page = trim_white(full)
    page_h = round(IMG_W * page.height / page.width)
    page_img = page.resize((IMG_W, page_h), Image.Resampling.LANCZOS)

    im = Image.new("RGB", (CANVAS_W, CANVAS_H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, CANVAS_W, 10], fill=BLUE)

    d.text((MARGIN, 52), "中英对照示例 · 公式与图都在", font=font(28, True), fill=GRAY_800)
    d.text((MARGIN, 106), "同一页左原文右译文，逐句核对不迷路", font=font(16), fill=GRAY_500)

    # 整页白卡
    card_top = 150
    img_top = card_top + 8
    card_bottom = img_top + page_h + 8
    d.rounded_rectangle([48, card_top, 752, card_bottom], radius=16,
                        fill=WHITE, outline=GRAY_200, width=1)
    im.paste(page_img, (MARGIN, img_top))

    # 两个局部放大框
    box_top = card_bottom + 24
    box_h = 160
    crop_w, crop_h = 304, 116
    boxes = [
        (MARGIN, FORMULA_CROP, "公式原样保留"),
        (MARGIN + 368, FIGURE_CROP, "图内结构清晰"),
    ]
    for x, crop, title in boxes:
        d.rounded_rectangle([x, box_top, x + 320, box_top + box_h], radius=12,
                            fill=BLUE_50, outline=GRAY_200, width=1)
        d.text((x + 14, box_top + 9), title, font=font(15, True), fill=BLUE_DARK)
        zoom = full.crop(crop).resize((crop_w, crop_h), Image.Resampling.LANCZOS)
        im.paste(zoom, (x + 8, box_top + 36))

    # 底部蓝色提示条
    bar_top = box_top + box_h + 34
    d.rounded_rectangle([MARGIN, bar_top, 744, bar_top + 64], radius=14, fill=BLUE)
    ctext(d, 400, bar_top + 32, "公式、上下标、图内结构，中英两侧一一对齐",
          font(22, True), WHITE)

    d.text((MARGIN, 948), "人工接单 · 文件仅用于本次翻译 · 交付后清理",
           font=font(18), fill=GRAY_400)

    im.save(OUT, quality=95)
    print(f"saved {OUT.name} size={im.size} page_h={page_h} "
          f"card_bottom={card_bottom} bar_top={bar_top}")


if __name__ == "__main__":
    main()
