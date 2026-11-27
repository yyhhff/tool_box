# -*- coding: utf-8 -*-
"""闲鱼商品图 10：原始中英对照页（真实成品全貌，不加工）。

与 09_中英对照示例.png 互补：
- 09 是「四卖点卡片 + 局部放大」的加工版示例图；
- 本图是「原汁原味的真实中英对照成品页」——把整页 PDF 高分辨率渲染后
  等比缩放到画布内，左半页英文原文 / 右半页中文译文的完整全貌原样展示，
  不加卖点卡片、不加放大框、不裁切、不标注。

素材：D:/code/tool_box/data/cache/p5_dual.pdf
      单页 1224x792pt；左半页(0-612pt)英文原文，右半页(612-1224pt)中文译文。
      上半部为 Algorithm 1 伪代码对照（右侧中文栏的伪代码已用英文原文覆盖，
      清晰完整，技术伪代码保留原文本身就是卖点）；下半部为 Fig.3/Fig.4 彩色示意图。

视觉基线沿用 make_listing_extras.py / make_bilingual_sample.py：
800px 宽 / 白底 / 顶部 10px #2563EB 蓝条 / 微软雅黑 / 无 emoji。

运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_original_bilingual.py
"""

from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont

IMG = Path("D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images")
SRC = Path("D:/code/tool_box/data/cache/p5_dual.pdf")
OUT = IMG / "10_原始中英对照页.png"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

WHITE = (255, 255, 255)
BLUE = (37, 99, 235)        # #2563EB 品牌蓝
GRAY_200 = (229, 231, 235)  # #E5E7EB 描边
GRAY_400 = (156, 163, 175)  # #9CA3AF 页脚
GRAY_500 = (107, 114, 128)  # #6B7280 副标题
GRAY_700 = (55, 65, 81)     # #374151 图下说明
GRAY_800 = (31, 41, 55)     # #1F2937 主文字

CANVAS_W = 800
MARGIN = 56
IMG_W = 688               # 800 - 56*2
ZOOM = 3.0                # 高分辨率渲染，缩小后不糊（>= 2.5x）

# 版面纵向参数（相对位置，画布高度按整页图比例自适应）
TOPBAR_H = 10
TITLE_Y = 48
SUBTITLE_Y = 104
IMG_TOP = 150
IMG_GAP = 24              # 图底到说明文字的间距
NOTE_GAP = 44             # 说明行到蓝色提示条的间距
BAR_H = 64
FOOTER_GAP = 26
BOTTOM_PAD = 36

CAPTION = "上半：Algorithm 伪代码对照（伪代码原样保留）｜下半：Fig.3/Fig.4 结构图对照"
BAR_TEXT = "这是真实交付的 PDF 成品页，不是排版示意图"
FOOTER_TEXT = "人工接单 · 文件仅用于本次翻译 · 交付后清理"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def ctext(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
          fnt: ImageFont.FreeTypeFont, fill) -> None:
    d.text((cx, cy), text, font=fnt, fill=fill, anchor="mm")


def render_full_page(doc: pymupdf.Document) -> Image.Image:
    """整页高分辨率渲染为 RGB 图像，不加任何裁剪或标注。"""
    page = doc[0]
    pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM),
                          clip=page.rect, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def scale_w(img: Image.Image, width: int) -> Image.Image:
    """按目标宽度等比缩放。"""
    h = round(img.height * width / img.width)
    return img.resize((width, h), Image.Resampling.LANCZOS)


def fit_font(d: ImageDraw.ImageDraw, text: str, start: int,
             max_w: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """选择能放进 max_w 的最大字号。"""
    size = start
    while size > 10:
        fnt = font(size, bold)
        if d.textbbox((0, 0), text, font=fnt)[2] <= max_w:
            return fnt
        size -= 1
    return font(size, bold)


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(SRC)
    assert doc.page_count == 1, f"期望单页，实际 {doc.page_count} 页"

    # 整页 -> 688px 宽（1224x792 缩到 688 宽约 445 高）
    page_big = render_full_page(doc)
    doc.close()
    page_img = scale_w(page_big, IMG_W)

    # 画布高度按整页图比例自适应
    note_y = IMG_TOP + page_img.height + IMG_GAP       # 说明行中心
    bar_top = note_y + NOTE_GAP
    footer_y = bar_top + BAR_H + FOOTER_GAP
    canvas_h = footer_y + BOTTOM_PAD

    im = Image.new("RGB", (CANVAS_W, canvas_h), WHITE)
    d = ImageDraw.Draw(im)

    # 顶部蓝条
    d.rectangle([0, 0, CANVAS_W, TOPBAR_H], fill=BLUE)

    # 标题 + 副标题
    d.text((MARGIN, TITLE_Y), "原始成品页 · 左英文右中文",
           font=font(28, True), fill=GRAY_800)
    d.text((MARGIN, SUBTITLE_Y), "真实翻译结果，公式与图表保持原样",
           font=font(16), fill=GRAY_500)

    # 中部：整页原始渲染图（原样贴入，不裁切、不加框）
    im.paste(page_img, (MARGIN, IMG_TOP))

    # 图下说明（自动缩字号，避免超出画布）
    cap_fnt = fit_font(d, CAPTION, 14, IMG_W)
    ctext(d, CANVAS_W / 2, note_y, CAPTION, cap_fnt, GRAY_700)

    # 底部蓝色提示条
    d.rounded_rectangle([MARGIN, bar_top, CANVAS_W - MARGIN, bar_top + BAR_H],
                        radius=14, fill=BLUE)
    ctext(d, CANVAS_W / 2, bar_top + BAR_H / 2, BAR_TEXT,
          font(20, True), WHITE)

    # 页脚小字
    d.text((MARGIN, footer_y), FOOTER_TEXT, font=font(18), fill=GRAY_400)

    im.save(OUT, quality=95)
    print(f"saved {OUT.name} size={im.size} bytes={OUT.stat().st_size} "
          f"raw={page_big.size} page={page_img.size} "
          f"note_y={note_y} bar_top={bar_top} canvas_h={canvas_h}")


if __name__ == "__main__":
    main()
