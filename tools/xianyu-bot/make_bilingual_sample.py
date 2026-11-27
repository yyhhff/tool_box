# -*- coding: utf-8 -*-
"""闲鱼商品图 09：中英对照示例（真实双语页下半部 + 干净编号公式放大）。

设计要点（v2，修复中文侧伪代码糊块问题）：
- 主展示区：第 5 页【下半部】双语对照裁剪（y=0.42H..H），避开顶部 Algorithm 1
  伪代码坏块（该块中文侧上下标/数学符号丢失糊成一团，不能用来展示"公式保真"）。
  保留：中文正文公式 Xi = W1(...)、SPG g^SPG(V,E,X,D)，以及 Fig.3/Fig.4 两张彩色图。
- 公式放大框：改用第 6 页编号公式(2)(3)，结构最完整、符号最清晰。
- 图放大框：仍用第 5 页 Fig.4 彩色节点/边（图内英文标注保留）。

视觉基线沿用 make_listing_extras.py：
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

# 主展示区：第 5 页下半部（双语两栏，跳过顶部 Algorithm 坏块）
MAIN_PAGE_INDEX = 4
MAIN_CLIP_Y0 = 0.42  # 页面高度比例，从 42% 处往下裁

# 局部放大裁剪：在 4x 渲染图像素坐标下
# 第 6 页中文栏编号公式(2)(3)——结构清晰的数学符号
FORMULA_SRC_INDEX = 5
FORMULA_CLIP_PT = (650, 125, 1220, 270)  # pt：右半中文栏，公式(2)(3)区

# 第 5 页 Fig.4 彩色节点/边（英文标注保留）
FIGURE_SRC_INDEX = 4
FIGURE_CLIP_PT = (920, 560, 1210, 720)  # pt：右半中文栏 Fig.4 区


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def ctext(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
          fnt: ImageFont.FreeTypeFont, fill) -> None:
    d.text((cx, cy), text, font=fnt, fill=fill, anchor="mm")


def render_clip(doc: pymupdf.Document, page_index: int, rect: pymupdf.Rect,
                zoom: float = 4.0) -> Image.Image:
    pix = doc[page_index].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom),
                                     clip=rect, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def trim_white(page: Image.Image) -> Image.Image:
    """去掉外围大白边，让正文缩放到 688px 后尽量大。"""
    mask = page.convert("L").point(lambda p: 255 if p < 230 else 0)
    bbox = mask.getbbox()
    if bbox:
        pad = 16
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(page.width, bbox[2] + pad), min(page.height, bbox[3] + pad))
        page = page.crop(bbox)
    return page


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(SRC)

    # 主展示：第 5 页下半部（跳过 Algorithm 坏块）
    p = doc[MAIN_PAGE_INDEX]
    W, H = p.rect.width, p.rect.height
    main_clip = pymupdf.Rect(0, H * MAIN_CLIP_Y0, W, H)
    main_img = trim_white(render_clip(doc, MAIN_PAGE_INDEX, main_clip, zoom=4.0))
    page_h = round(IMG_W * main_img.height / main_img.width)
    main_img = main_img.resize((IMG_W, page_h), Image.Resampling.LANCZOS)

    # 放大框素材
    formula_zoom = render_clip(doc, FORMULA_SRC_INDEX,
                               pymupdf.Rect(*FORMULA_CLIP_PT), zoom=4.0)
    figure_zoom = render_clip(doc, FIGURE_SRC_INDEX,
                              pymupdf.Rect(*FIGURE_CLIP_PT), zoom=4.0)

    doc.close()

    im = Image.new("RGB", (CANVAS_W, CANVAS_H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, CANVAS_W, 10], fill=BLUE)

    d.text((MARGIN, 46), "中英对照示例 · 公式与图都在", font=font(28, True), fill=GRAY_800)
    d.text((MARGIN, 96), "同一页左原文右译文，逐句核对不迷路", font=font(16), fill=GRAY_500)

    # 主展示白卡
    card_top = 132
    img_top = card_top + 8
    card_bottom = img_top + page_h + 8
    d.rounded_rectangle([48, card_top, 752, card_bottom], radius=16,
                        fill=WHITE, outline=GRAY_200, width=1)
    im.paste(main_img, (MARGIN, img_top))

    # 两个局部放大框
    box_top = card_bottom + 20
    box_h = 172
    crop_w, crop_h = 304, 122
    boxes = [
        (MARGIN, formula_zoom, "公式原样保留"),
        (MARGIN + 368, figure_zoom, "图内结构清晰"),
    ]
    for x, zoom_img, title in boxes:
        d.rounded_rectangle([x, box_top, x + 320, box_top + box_h], radius=12,
                            fill=BLUE_50, outline=GRAY_200, width=1)
        d.text((x + 14, box_top + 9), title, font=font(15, True), fill=BLUE_DARK)
        z = zoom_img.resize((crop_w, crop_h), Image.Resampling.LANCZOS)
        im.paste(z, (x + 8, box_top + 38))

    # 底部蓝色提示条
    bar_top = box_top + box_h + 28
    d.rounded_rectangle([MARGIN, bar_top, 744, bar_top + 62], radius=14, fill=BLUE)
    ctext(d, 400, bar_top + 31, "公式、上下标、图内结构，中英两侧一一对齐",
          font(22, True), WHITE)

    d.text((MARGIN, 958), "人工接单 · 文件仅用于本次翻译 · 交付后清理",
           font=font(18), fill=GRAY_400)

    im.save(OUT, quality=95)
    print(f"saved {OUT.name} size={im.size} page_h={page_h} "
          f"card_bottom={card_bottom} bar_top={bar_top}")


if __name__ == "__main__":
    main()
