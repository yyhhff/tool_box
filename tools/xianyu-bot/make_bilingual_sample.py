# -*- coding: utf-8 -*-
"""闲鱼商品图 09：中英对照成品 · 逐句可核对（v3）。

素材来自线上真实翻译的双语成品 D:/code/tool_box/data/cache/p5_dual.pdf
（单页 1224x792pt，左半页英文原文，右半页中文译文）。

v3 相对 v2 的改动：
- 素材改为修复后的线上真实成品：右页算法区是「用原文覆盖的清晰英文伪代码」，
  不再是糊块。公式卖点卡展示的就是这块清晰伪代码。
- 所有截图均按单栏宽（225-232pt）裁剪后放大，不跨页裁大框，避免夹入无关内容。
- 主展示区单独放大中文译文正文，5 行完整、无半行残影，确保中文通顺可读。
- 版面改为「主展示卡 + 四卖点 2x2 小卡」，分别对应文字 / 格式 / 公式 / 图片。

视觉基线沿用 make_listing_extras.py：
800px 宽 / 白底 / 顶部 10px #2563EB 蓝条 / 微软雅黑 / Tailwind 色板 / 无 emoji。

运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_bilingual_sample.py
"""

from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont

IMG = Path("D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images")
SRC = Path("D:/code/tool_box/data/cache/p5_dual.pdf")
OUT = IMG / "09_中英对照示例.png"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

WHITE = (255, 255, 255)
BLUE = (37, 99, 235)        # #2563EB 品牌蓝
BLUE_DARK = (29, 78, 216)   # #1D4ED8 强调蓝
BLUE_50 = (239, 246, 255)   # #EFF6FF 浅蓝卡
GRAY_200 = (229, 231, 235)  # #E5E7EB 描边
GRAY_400 = (156, 163, 175)  # #9CA3AF 页脚
GRAY_500 = (107, 114, 128)  # #6B7280 副标题
GRAY_700 = (55, 65, 81)     # #374151 小字标注
GRAY_800 = (31, 41, 55)     # #1F2937 主文字

CANVAS_W = 800
CANVAS_H = 1040
MARGIN = 56
IMG_W = 688  # 800 - 56*2

# ---------------------------------------------------------------- 素材坐标（pt）
# 文字：英文正文 / 中文正文。小卡只取前 2 行（在完整句号处收尾，避免句中截断）。
EN_BODY_CARD = pymupdf.Rect(74, 83, 303, 107)   # "in our inter-procedural analysis. Taking the vulnerable code in Fig.1..."
ZH_BODY_CARD = pymupdf.Rect(686, 82, 911, 110)  # "在我们的过程间分析中。以图1中的漏洞代码为例，我们..."
ZH_BODY_MAIN = pymupdf.Rect(686, 82, 911, 147)  # 5 行完整，不含下一行残影

# 格式：英文章节标题 / 中文章节标题（单行标题，完整不截断）
EN_TITLE = pymupdf.Rect(74, 216, 230, 231)   # "B. Graph Node Embedding Phrase"
ZH_TITLE = pymupdf.Rect(686, 216, 782, 231)  # "B. 图节点嵌入短语"

# 公式：右页算法区，修复后用原文覆盖的清晰英文伪代码（232x109pt，标题 + 行号 1-9）
ALGO = pymupdf.Rect(921, 83, 1153, 192)

# 图片：左页 Fig.4 彩色节点/边结构图，图内英文标注保留
FIG4 = pymupdf.Rect(309, 558, 541, 694)

ZOOM = 4.0


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=0)


def ctext(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
          fnt: ImageFont.FreeTypeFont, fill) -> None:
    d.text((cx, cy), text, font=fnt, fill=fill, anchor="mm")


def render(doc: pymupdf.Document, rect: pymupdf.Rect) -> Image.Image:
    """按 pt 坐标裁剪单页，4x 渲染为 RGB 图像。"""
    pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM),
                            clip=rect, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def scale_w(img: Image.Image, width: int) -> Image.Image:
    """按目标宽度等比缩放。"""
    h = round(img.height * width / img.width)
    return img.resize((width, h), Image.Resampling.LANCZOS)


def fit(img: Image.Image, box_w: int, box_h: int) -> Image.Image:
    """等比缩放至完全放入 box，返回居中后的原点偏移。"""
    s = min(box_w / img.width, box_h / img.height)
    w, h = max(1, round(img.width * s)), max(1, round(img.height * s))
    return img.resize((w, h), Image.Resampling.LANCZOS)


def card(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, title: str) -> None:
    """浅蓝描边卖点卡 + 标题 + 分隔线。"""
    d.rounded_rectangle([x, y, x + w, y + h], radius=12,
                        fill=BLUE_50, outline=GRAY_200, width=1)
    d.text((x + 16, y + 12), title, font=font(17, True), fill=BLUE_DARK)
    d.line([x + 15, y + 40, x + w - 15, y + 40], fill=GRAY_200, width=1)


def card_note(d: ImageDraw.ImageDraw, x: int, y: int, w: int, text: str) -> None:
    d.text((x + 16, y + 206), text, font=font(13), fill=GRAY_700)


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(SRC)
    assert doc.page_count == 1, f"期望单页，实际 {doc.page_count} 页"

    # 主展示：中文译文正文（大图，5 行完整）
    zh_main = scale_w(render(doc, ZH_BODY_MAIN), IMG_W)

    # 四个卖点卡素材
    s_en_body = scale_w(render(doc, EN_BODY_CARD), 306)
    s_zh_body = scale_w(render(doc, ZH_BODY_CARD), 306)
    s_en_title = scale_w(render(doc, EN_TITLE), 306)
    s_zh_title = scale_w(render(doc, ZH_TITLE), 306)
    s_algo = scale_w(render(doc, ALGO), 306)
    s_fig4 = fit(render(doc, FIG4), 306, 148)
    doc.close()

    im = Image.new("RGB", (CANVAS_W, CANVAS_H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, CANVAS_W, 10], fill=BLUE)

    # ------------------------------------------------------------ 标题区
    d.text((MARGIN, 44), "中英对照成品 · 逐句可核对",
           font=font(28, True), fill=GRAY_800)
    d.text((MARGIN, 94), "英文原文左，中文译文右，公式、图表、版式都在",
           font=font(16), fill=GRAY_500)

    # ------------------------------------------------------------ 主展示卡
    card_top = 134
    img_top = 175
    card_bottom = img_top + zh_main.height + 12
    d.rounded_rectangle([48, card_top, 752, card_bottom], radius=16,
                        fill=WHITE, outline=GRAY_200, width=1)
    im.paste(zh_main, (MARGIN, img_top))

    label_top = 145
    d.rounded_rectangle([64, label_top, 214, label_top + 26], radius=7,
                        fill=BLUE_50, outline=GRAY_200, width=1)
    d.text((72, label_top + 5), "译文正文 · 中文通顺",
           font=font(15, True), fill=BLUE_DARK)

    # ------------------------------------------------------------ 四卖点卡
    card_w, card_h = 336, 230
    gap_x, gap_y = 16, 16
    row1 = card_bottom + 20
    row2 = row1 + card_h + gap_y
    x1, x2 = MARGIN, MARGIN + card_w + gap_x

    for x in (x1, x2):
        card(d, x, row1, card_w, card_h, "文字翻译" if x == x1 else "格式保真")
        card(d, x, row2, card_w, card_h, "公式原样" if x == x1 else "图片保留")

    # ① 文字翻译：英文短句 + 中文短句，上下拼接
    y = row1 + 48 + 8
    im.paste(s_en_body, (x1 + 15, y))
    y += s_en_body.height + 6
    im.paste(s_zh_body, (x1 + 15, y))
    card_note(d, x1, row1, card_w, "逐句对照")

    # ② 格式保真：英文标题 + 中文标题各单行，上下拼接（在图片区内垂直居中）
    inner_h = s_en_title.height + s_zh_title.height + 14
    y = row1 + 48 + (152 - inner_h) // 2
    im.paste(s_en_title, (x2 + 15, y))
    y += s_en_title.height + 14
    im.paste(s_zh_title, (x2 + 15, y))
    card_note(d, x2, row1, card_w, "章节标题与结构对应一致")

    # ③ 公式原样：修复后清晰英文伪代码（行号 1-9，符号完整）
    im.paste(s_algo, (x1 + 15, row2 + 50))
    card_note(d, x1, row2, card_w, "伪代码 / 上下标原样保留")

    # ④ 图片保留：Fig.4 彩色节点结构图（图内英文标注不动）
    im.paste(s_fig4, (x2 + 15 + (306 - s_fig4.width) // 2, row2 + 50))
    card_note(d, x2, row2, card_w, "图内英文标注不动")

    # ------------------------------------------------------------ 底部提示条
    bar_top = row2 + card_h + 26
    d.rounded_rectangle([MARGIN, bar_top, 744, bar_top + 62], radius=14, fill=BLUE)
    ctext(d, 400, bar_top + 31, "文字 · 格式 · 公式 · 图片，四项效果一次看清",
          font(22, True), WHITE)

    d.text((MARGIN, bar_top + 86), "人工接单 · 文件仅用于本次翻译 · 交付后清理",
           font=font(18), fill=GRAY_400)

    im.save(OUT, quality=95)
    print(f"saved {OUT.name} size={im.size} bytes={OUT.stat().st_size} "
          f"main={zh_main.size} algo={s_algo.size} fig4={s_fig4.size} "
          f"card_bottom={card_bottom} bar_top={bar_top}")


if __name__ == "__main__":
    main()
