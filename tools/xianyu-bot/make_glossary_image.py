# -*- coding: utf-8 -*-
"""重做闲鱼商品图 05_术语表示例.png：干净的术语对照表。

配色/字体沿用 01_主图.png 的视觉基线（Tailwind 色板 + 微软雅黑）。
运行：
    D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe tools/xianyu-bot/make_glossary_image.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---- 与现有图一致的画布 ----
W, H = 800, 620
BAR_H = 11  # 01_主图.png 顶部蓝条实测高度

# ---- 配色（采样自 01_主图.png，Tailwind 色板） ----
WHITE = (255, 255, 255)
BLUE = (37, 99, 235)      # #2563EB 品牌蓝（顶部条 / 点缀）
BLUE_DARK = (29, 78, 216)  # #1D4ED8 强调蓝（表头）
BLUE_50 = (239, 246, 255)  # #EFF6FF 浅蓝（表头底）
ROW_ALT = (248, 250, 252)  # #F8FAFC 斑马纹
GRAY_200 = (229, 231, 235)  # #E5E7EB 分隔线
GRAY_500 = (107, 114, 128)  # #6B7280 副标题灰
GRAY_700 = (55, 65, 81)     # #374151 中文译法
GRAY_800 = (31, 41, 55)     # #1F2937 英文术语
GRAY_900 = (17, 24, 39)     # #111827 主标题

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

OUT = Path(
    "D:/code/tool_box/data/output/pdf-translate-xianyu-listing/images/05_术语表示例.png"
)

TERMS = [
    ("Vulnerability detection", "漏洞检测"),
    ("Software security", "软件安全"),
    ("Deep learning models", "深度学习模型"),
    ("Slice Property Graph", "切片属性图"),
    ("Program slicing", "程序切片"),
    ("False positives", "假阳性"),
    ("False negatives", "假阴性"),
    ("relational graph convolutional network", "关系图卷积网络"),
    ("attention weight", "注意力权重"),
    ("code representation", "代码表示"),
    ("control flow graph (CFG)", "控制流图"),
    ("program dependency graph", "程序依赖图"),
    ("abstract syntax tree (AST)", "抽象语法树"),
    ("code property graph (CPG)", "代码属性图"),
    ("Divide By Zero", "除零错误"),
    ("Uninitialized Memory", "未初始化内存"),
    ("Vulnerable code", "漏洞代码"),
    ("graph-based code representations", "基于图的代码表示"),
    ("slicing criterion", "切片准则"),
    ("data dependency", "数据依赖"),
    ("control dependency", "控制依赖"),
    ("interprocedural analysis", "过程间分析"),
    ("vulnerability patterns", "漏洞模式"),
    ("Semantic-based Vulnerability Candidates", "基于语义的漏洞候选"),
]


def main():
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(FONT_BOLD, 28)
    f_sub = ImageFont.truetype(FONT_REG, 14)
    f_head = ImageFont.truetype(FONT_BOLD, 14)
    f_en = ImageFont.truetype(FONT_REG, 13)
    f_zh = ImageFont.truetype(FONT_REG, 13)

    # 顶部品牌蓝条
    d.rectangle([0, 0, W, BAR_H], fill=BLUE)

    # 标题 / 副标题
    d.text((48, 26), "交付物之一：术语对照表", font=f_title, fill=GRAY_900)
    d.text(
        (48, 68),
        "翻译中抽取的中英术语对照，便于核对与复用（机器抽取，供参考）",
        font=f_sub,
        fill=GRAY_500,
    )

    # 表格几何
    x0, x1 = 40, 760
    col_split = 420
    tbl_top, tbl_bot = 96, 606
    head_h = 30
    row_top = tbl_top + head_h
    row_h = (tbl_bot - row_top) / len(TERMS)
    assert row_h >= 19, f"行高过小：{row_h}"

    # 表格外框 + 表头底色 + 分隔线
    d.rounded_rectangle(
        [x0, tbl_top, x1, tbl_bot], radius=10, outline=GRAY_200, width=1
    )
    d.rounded_rectangle(
        [x0 + 1, tbl_top + 1, x1 - 1, row_top - 1],
        radius=9,
        fill=BLUE_50,
    )
    d.line([x0 + 1, row_top - 1, x1 - 1, row_top - 1], fill=GRAY_200, width=1)
    d.line(
        [col_split, tbl_top + 1, col_split, tbl_bot - 1], fill=GRAY_200, width=1
    )

    # 表头文字（垂直近似居中）
    d.text((x0 + 20, tbl_top + 7), "英文术语", font=f_head, fill=BLUE_DARK)
    d.text((col_split + 20, tbl_top + 7), "中文译法", font=f_head, fill=BLUE_DARK)

    # 数据行：斑马纹 + 双列文字
    for i, (en, zh) in enumerate(TERMS):
        top = row_top + i * row_h
        bottom = row_top + (i + 1) * row_h
        if i % 2 == 1:
            d.rectangle([x0 + 1, top, x1 - 1, bottom], fill=ROW_ALT)
        # 文字按行高垂直居中
        ty = top + (row_h - 14) / 2
        d.text((x0 + 20, ty), en, font=f_en, fill=GRAY_800)
        d.text((col_split + 20, ty), zh, font=f_zh, fill=GRAY_700)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(f"saved: {OUT}  size={img.size}  row_h={row_h:.2f}")


if __name__ == "__main__":
    main()
