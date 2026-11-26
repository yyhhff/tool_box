# -*- coding: utf-8 -*-
"""闲鱼商品图扩充：重绘 01 主图 + 新增 06/07/08 三张卖点图。

视觉基线沿用 01_主图.png 与 05_术语表示例.png：
白底 / 顶部 11px #2563EB 蓝条 / 微软雅黑 / Tailwind 色板 / 圆角浅蓝卡片 / 无 emoji。

运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_listing_extras.py

说明：
    01 主图按 data/cache/make_xianyu_assets.py 的原始坐标重绘，仅两处文字变化：
    副标题改为「直接在原 PDF 上重建译文，排版可核对」；第 4 条卖点由
    「附自动术语表，方便论文写作对照」改为「附术语对照表，核对专业词汇更方便」。
    其余文案、字号、位置、颜色与排版完全不变。
    异体字 U+F94E / U+F985 微软雅黑无字形，仅这两个字符回退到微软正黑
    （C:/Windows/Fonts/msjh.ttc，字形与雅黑同族），避免出现豆腐块。
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IMG = Path("D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images")

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_COMPAT = "C:/Windows/Fonts/msjh.ttc"  # 仅用于 U+F94E / U+F985 异体字
FONT_COMPAT_BOLD = "C:/Windows/Fonts/msjhbd.ttc"  # 异体字加粗，字重与右侧一致

WHITE = (255, 255, 255)
BLUE = (37, 99, 235)       # #2563EB 品牌蓝
BLUE_DARK = (29, 78, 216)  # #1D4ED8 强调蓝
BLUE_50 = (239, 246, 255)  # #EFF6FF 浅蓝卡
BLUE_100 = (219, 234, 254)  # #DBEAFE
BLUE_300 = (147, 197, 253)  # #93C5FD
GRAY_100 = (243, 244, 246)  # #F3F4F6 浅灰卡
GRAY_200 = (229, 231, 235)  # #E5E7EB 描边
GRAY_300 = (209, 213, 219)  # #D1D5DB 示意行块
GRAY_400 = (156, 163, 175)  # #9CA3AF 页脚
GRAY_500 = (107, 114, 128)  # #6B7280 副标题
GRAY_700 = (55, 65, 81)     # #374151 次级文字
GRAY_800 = (31, 41, 55)     # #1F2937 主文字
GRAY_900 = (17, 24, 39)     # #111827 强调标题


def font(size: int, bold: bool = False, compat: bool = False) -> ImageFont.FreeTypeFont:
    if compat:
        path = FONT_COMPAT_BOLD if bold else FONT_COMPAT
    else:
        path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size, index=0)


def ctext(d: ImageDraw.ImageDraw, cx: float, cy: float, text: str,
          fnt: ImageFont.FreeTypeFont, fill) -> None:
    """以中心点绘制文字。"""
    d.text((cx, cy), text, font=fnt, fill=fill, anchor="mm")


def right_text(d: ImageDraw.ImageDraw, right: float, y: float, text: str,
               fnt: ImageFont.FreeTypeFont, fill) -> None:
    """右对齐绘制文字（PIL anchor 兼容性更好）。"""
    d.text((right - d.textlength(text, font=fnt), y), text, font=fnt, fill=fill)


def new_canvas(h: int):
    img = Image.new("RGB", (800, h), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 800, 10], fill=BLUE)  # 与主图一致的 11px 蓝条
    return img, d


def file_icon(d: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """简洁文件图标：蓝色圆角本体 + 折角 + 内部行线。"""
    w, h = 46, 56
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=BLUE)
    d.polygon([(x + 34, y), (x + w, y + 12), (x + 34, y + 12)], fill=BLUE_100)
    for i, lw in enumerate((22, 28, 18)):
        d.rectangle([x + 10, y + 24 + i * 10, x + 10 + lw, y + 26 + i * 10],
                    fill=BLUE_100)


def draw_mini_preview(d: ImageDraw.ImageDraw, x: int, y: int, w: int, kind: str) -> None:
    """卡片内的小型文件预览示意，用行块表达交付物类型。"""
    if kind == "mono":
        d.rectangle([x, y, x + w, y + 7], fill=GRAY_300)
        d.rectangle([x, y + 24, x + w - 22, y + 31], fill=GRAY_300)
        d.rounded_rectangle([x, y + 48, x + 78, y + 82], radius=5,
                            fill=BLUE_50, outline=BLUE_300, width=1)
        ctext(d, x + 39, y + 65, "E = mc²", font(11), GRAY_700)
        d.rectangle([x, y + 94, x + w, y + 101], fill=GRAY_300)
    elif kind == "bilingual":
        split = x + 104
        d.line([split, y, split, y + 112], fill=GRAY_200, width=1)
        for i, (lw, rw) in enumerate(((78, 82), (62, 72), (80, 66), (54, 78))):
            yy = y + i * 28
            d.rectangle([x, yy, x + lw, yy + 7], fill=BLUE_100)
            d.rectangle([split + 6, yy, split + 6 + rw, yy + 7], fill=GRAY_300)
    elif kind == "glossary":
        d.rounded_rectangle([x, y, x + w, y + 130], radius=6,
                            outline=GRAY_200, width=1)
        d.rectangle([x + 1, y + 1, x + w - 1, y + 26], fill=BLUE_50)
        d.line([x + 1, y + 26, x + w - 1, y + 26], fill=GRAY_200, width=1)
        d.line([x + 108, y + 1, x + 108, y + 129], fill=GRAY_200, width=1)
        for i in range(3):
            yy = y + 42 + i * 28
            d.rectangle([x + 10, yy, x + 74, yy + 6], fill=GRAY_300)
            d.rectangle([x + 118, yy, x + 172, yy + 6], fill=GRAY_300)


# ---------------------------------------------------------------- 01 主图
def redraw_cover() -> None:
    """按原始坐标重绘主图，仅修正副标题与第 4 条卖点措辞。"""
    w = h = 800
    im = Image.new("RGB", (w, h), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 10], fill=BLUE)

    d.text((56, 58), "PDF 论文翻译 · 英译中", font=font(30, True), fill=GRAY_800)
    d.text((56, 112), "直接在原 PDF 上重建译文，排版可核对", font=font(20), fill=GRAY_500)

    d.rounded_rectangle([56, 178, 744, 318], radius=18, fill=BLUE_50)
    d.text((84, 202), "保留公式与原版式", font=font(48, True), fill=BLUE_DARK)
    d.text((84, 270), "同页双语对照，逐句核对不迷路", font=font(22), fill=GRAY_700)

    items = [
        "图 / 表内英文标注保持原文",
        "技术术语锁定，VulSPG / R-GCN 不误译",
        "异体字归一，漏洞就是可检索的漏洞",
        "附术语对照表，核对专业词汇更方便",  # ← 唯一修改处
    ]
    y = 360
    for text in items:
        d.ellipse([60, y + 8, 78, y + 26], fill=BLUE)
        d.text((94, y), text, font=font(24), fill=GRAY_800)
        y += 62

    d.rounded_rectangle([56, 642, 744, 724], radius=16, fill=GRAY_100)
    d.text((84, 662), "支持 2 页试译 · 看效果满意再继续", font=font(26, True), fill=GRAY_900)
    d.text((56, 748), "人工接单 · 文件仅用于本次翻译 · 交付后清理", font=font(18), fill=GRAY_400)

    im.save(IMG / "01_主图.png", quality=95)
    print("saved 01_主图.png", im.size)


# ---------------------------------------------------------------- 06 交付总览
CARDS = [
    ("01", "纯中文版", ["直接阅读，", "公式版式保持原样"], "mono", False),
    ("02", "双语对照版", ["同页左右对照，", "逐句核对不迷路"], "bilingual", True),
    ("03", "术语对照表", ["中英术语对照，", "机器抽取供参考"], "glossary", False),
]


def make_delivery_overview() -> None:
    im, d = new_canvas(800)
    d.text((56, 58), "交付三份文件，按需取用", font=font(30, True), fill=GRAY_800)
    d.text((56, 112), "三份文件各有用处，读、核对、查术语都方便", font=font(18), fill=GRAY_500)

    for idx, (no, title, lines, kind, emphasize) in enumerate(CARDS):
        x = 56 + idx * 236
        y = 250 if idx != 1 else 230
        h = 390 if idx != 1 else 410
        w = 216
        fill = BLUE_50 if emphasize else WHITE
        outline = BLUE_300 if emphasize else GRAY_200
        d.rounded_rectangle([x, y, x + w, y + h], radius=16,
                            fill=fill, outline=outline, width=2 if emphasize else 1)

        right_text(d, x + w - 18, y + 18, no, font(14), GRAY_400)
        file_icon(d, x + 20, y + 30)
        d.text((x + 20, y + 108), title, font=font(22, True), fill=GRAY_800)
        d.line([x + 20, y + 150, x + w - 20, y + 150], fill=GRAY_200, width=1)
        for i, line in enumerate(lines):
            d.text((x + 20, y + 166 + i * 26), line, font=font(14), fill=GRAY_500)
        draw_mini_preview(d, x + 20, y + 240, w - 40, kind)

    d.text((56, 748), "人工接单 · 文件仅用于本次翻译 · 交付后清理", font=font(18), fill=GRAY_400)

    im.save(IMG / "06_三文件交付总览.png", quality=95)
    print("saved 06_三文件交付总览.png", im.size)


# ---------------------------------------------------------------- 07 公式保真
def doc_panel(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int,
              label: str, left: bool) -> None:
    d.rounded_rectangle([x, y, x + w, y + h], radius=12,
                        fill=WHITE, outline=GRAY_200, width=1)
    d.rectangle([x + 1, y + 1, x + w - 1, y + 43], fill=BLUE_50)
    d.line([x + 1, y + 43, x + w - 1, y + 43], fill=GRAY_200, width=1)
    d.text((x + 18, y + 13), label, font=font(16, True), fill=BLUE_DARK)

    bx = x + 18
    if left:
        widths = (270, 246, 264)
    else:
        widths = (252, 268, 232)
    for i, lw in enumerate(widths):
        yy = y + 64 + i * 26
        d.rectangle([bx, yy, bx + lw, yy + 8], fill=GRAY_300)

    fx0, fx1 = x + 30, x + w - 30
    fy0, fy1 = y + 150, y + 230
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=8,
                        fill=BLUE_50, outline=BLUE_300, width=1)
    ctext(d, (fx0 + fx1) / 2, (fy0 + fy1) / 2, "E = mc²", font(30), GRAY_800)

    below = (250, 180) if left else (242, 196)
    for i, lw in enumerate(below):
        yy = y + 254 + i * 26
        d.rectangle([bx, yy, bx + lw, yy + 8], fill=GRAY_300)


def make_formula_fidelity() -> None:
    im, d = new_canvas(620)
    d.text((56, 40), "公式与版式，原样保留", font=font(28, True), fill=GRAY_800)
    d.text((56, 88), "符号、上下标与位置关系，与原文保持一致", font=font(16), fill=GRAY_500)

    doc_panel(d, 56, 150, 304, 350, "英文原文", left=True)
    doc_panel(d, 440, 150, 304, 350, "中文译文", left=False)

    # 中间箭头
    d.line([372, 340, 420, 340], fill=BLUE, width=3)
    d.polygon([(424, 340), (412, 333), (412, 347)], fill=BLUE)
    ctext(d, 398, 314, "翻译", font(12), GRAY_500)

    d.rounded_rectangle([56, 530, 744, 596], radius=14, fill=BLUE_50)
    ctext(d, 400, 563, "公式原样保留 · 不转文字不变乱码",
          font(22, True), BLUE_DARK)

    im.save(IMG / "07_公式版式保真.png", quality=95)
    print("saved 07_公式版式保真.png", im.size)


# ---------------------------------------------------------------- 08 异体字归一
def make_variant_normalization() -> None:
    im, d = new_canvas(620)
    d.text((56, 40), "异体字归一化，检索不再落空", font=font(28, True), fill=GRAY_800)
    d.text((56, 88), "字形一样，编码不同：PDF 里搜不到，交付后能搜到",
           font=font(16), fill=GRAY_500)

    cards = [
        (56, GRAY_100, GRAY_200, "翻译前", GRAY_500, "漏洞", font(60, True, True),
         "（异体字）", "搜索无结果", GRAY_500, "未找到匹配", GRAY_400),
        (430, BLUE_50, BLUE_300, "翻译后", BLUE_DARK, "漏洞", font(60, True),
         "（标准字）", "可检索 · 可复制", BLUE_DARK, "已找到匹配", BLUE_DARK),
    ]
    for (x, fill, outline, tag, tag_color, glyph, glyph_fnt,
         note, result, result_color, found, found_color) in cards:
        w, y, h = 314, 150, 320
        d.rounded_rectangle([x, y, x + w, y + h], radius=16,
                            fill=fill, outline=outline, width=2)
        d.text((x + 24, y + 22), tag, font=font(18, True), fill=tag_color)
        cx = x + w / 2
        ctext(d, cx, y + 130, glyph, glyph_fnt, GRAY_800)
        ctext(d, cx, y + 186, note, font(14), GRAY_500)
        ctext(d, cx, y + 224, result, font(20, True), result_color)

        sx0, sx1 = x + 40, x + w - 40
        d.rounded_rectangle([sx0, y + 248, sx1, y + 288], radius=8,
                            fill=WHITE, outline=GRAY_200, width=1)
        ctext(d, cx, y + 268, "搜索「漏洞」", font(14), GRAY_700)
        ctext(d, cx, y + 306, found, font(14), found_color)

    d.line([382, 310, 420, 310], fill=BLUE, width=3)
    d.polygon([(424, 310), (412, 303), (412, 317)], fill=BLUE)
    ctext(d, 403, 286, "归一化", font(12), GRAY_500)

    d.rounded_rectangle([56, 510, 744, 580], radius=14, fill=BLUE_50)
    ctext(d, 400, 545, "交付文件统一标准汉字，引用复制不出错",
          font(20, True), BLUE_DARK)

    im.save(IMG / "08_异体字归一化.png", quality=95)
    print("saved 08_异体字归一化.png", im.size)


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    redraw_cover()
    make_delivery_overview()
    make_formula_fidelity()
    make_variant_normalization()


if __name__ == "__main__":
    main()
