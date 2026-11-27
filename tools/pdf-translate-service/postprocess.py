"""翻译后处理：CJK 兼容表意文字 -> 标准汉字（ToUnicode CMap 层归一化）。

背景
----
Bing 等翻译引擎输出中文时会使用 Unicode CJK Compatibility Ideographs
（U+F900–U+FAFF），如 漏(U+F94E) 洞(U+F93D) 了(U+F9BA) 不(U+F967)。
这些字形与标准字几乎一样，肉眼难辨，但：
  - 搜索 "漏洞" 搜不到（文本层是 漏洞）
  - 复制出来是异体字，学术引用/检索会出问题

为什么改 ToUnicode CMap
-----------------------
兼容字和标准字在这些 PDF 里共用同一个字形（glyph），视觉完全一致。
PDF 文本提取靠字体的 ToUnicode CMap 把字形编号映射回 Unicode。
因此只需把 CMap 里的 <F94E> 改成 <6F0F>，即可：
  - 视觉、版式、字体、字号 100% 不变（一个字节都不动内容流）
  - 搜索/复制得到标准字
比 redaction + 重写文本安全得多（后者会破坏字体子集和版式）。

兼容字映射用 Unicode NFKC（如 U+F94E -> U+6F0F 漏），覆盖整个兼容区。
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

_COMPAT_RANGES = ((0xF900, 0xFAFF), (0x2F800, 0x2FA1F))


def is_compat_ideograph(ch: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _COMPAT_RANGES)


def normalize_text(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def has_compat(text: str) -> bool:
    return any(is_compat_ideograph(ch) for ch in text)


@dataclass
class NormalizeResult:
    changed_cmaps: int = 0
    replaced_mappings: int = 0
    warnings: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"NormalizeResult(cmaps={self.changed_cmaps}, "
            f"mappings={self.replaced_mappings}, warnings={len(self.warnings)})"
        )


# 匹配 CMap 中 bfchar / bfrange 的目标 Unicode: <XXXX> 或 <XXXX><YYYY>
_HEX_TOKEN = re.compile(r"<([0-9A-Fa-f]{4,6})>")


def _patch_cmap_stream(cmap: str) -> tuple[str, int]:
    """把 CMap 中所有兼容字 Unicode 替换为 NFKC 标准字，返回 (新CMap, 替换数)。"""
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        raw = m.group(1)
        cp = int(raw, 16)
        ch = chr(cp)
        if is_compat_ideograph(ch):
            norm = unicodedata.normalize("NFKC", ch)
            if len(norm) == 1 and ord(norm) != cp:
                count += 1
                return f"<{ord(norm):04X}>"
        return m.group(0)

    new = _HEX_TOKEN.sub(repl, cmap)
    return new, count


def normalize_pdf(src: str | Path, dst: str | Path | None = None) -> NormalizeResult:
    """归一化 PDF 的 ToUnicode CMap，使异体字提取为标准字。版式零改动。

    src 可与 dst 相同（原地覆盖）。内部写临时文件后原子替换。
    """
    import os

    import pymupdf

    src = Path(src)
    dst = Path(dst) if dst else src
    result = NormalizeResult()
    doc = pymupdf.open(src)
    tmp = dst.with_name(dst.name + ".norm-tmp")
    patch_plan: list[tuple[int, str]] = []

    try:
        # 找出所有字体对象的 ToUnicode stream，构建替换计划
        for xref in range(1, doc.xref_length()):
            try:
                obj = doc.xref_object(xref)
            except Exception:
                continue
            if "/ToUnicode" not in obj:
                continue
            m = re.search(r"/ToUnicode\s+(\d+)\s+0\s+R", obj)
            if not m:
                continue
            tu_xref = int(m.group(1))
            try:
                cmap = doc.xref_stream(tu_xref).decode("latin-1")
            except Exception as e:  # noqa: BLE001
                result.warnings.append(f"xref {tu_xref} 读取失败: {e}")
                continue
            new_cmap, n = _patch_cmap_stream(cmap)
            if n:
                patch_plan.append((tu_xref, new_cmap))
                result.replaced_mappings += n

        # 应用替换
        for tu_xref, new_cmap in patch_plan:
            try:
                doc.update_stream(tu_xref, new_cmap.encode("latin-1"))
                result.changed_cmaps += 1
            except Exception as e:  # noqa: BLE001
                result.warnings.append(f"xref {tu_xref} 写入失败: {e}")

        if result.changed_cmaps:
            doc.save(tmp, garbage=3, deflate=True)
            doc.close()
            os.replace(tmp, dst)
        else:
            doc.close()
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
        try:
            doc.close()
        except Exception:
            pass

    return result


@dataclass
class AlgorithmRestoreResult:
    pages_scanned: int = 0
    regions_restored: int = 0
    warnings: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"AlgorithmRestoreResult(pages={self.pages_scanned}, "
            f"regions={self.regions_restored}, warnings={len(self.warnings)})"
        )


# 伪代码行首行号模式，如 "1: G ← 0;" / "12: 13: 14:" / "33: Return G;"
_LINE_NUMBER_RE = re.compile(r"^\s*\d{1,3}\s*:")
_ALGO_KEYWORDS = ("Algorithm", "Input:", "Output:", "Procedure", "Begin", "End for", "Return")


def _find_algorithm_rects(page, col_x0: float, col_x1: float) -> list[tuple[float, float, float, float]]:
    """在页面指定栏内，用文本特征定位 Algorithm 伪代码区矩形（PDF 坐标）。

    检测依据（DocLayout-YOLO 无 algorithm 类别，故用文本特征）：
      - 标题块含 "Algorithm\\s+\\d+"（或 Procedure）
      - 标题同栏下方存在行号块（^\\d+:，至少 3 行）
      - 区域从标题 y0 延伸到最后一个行号块 y1，并吃掉中间的 Input/Output/正文伪代码行
    返回 [(x0, y0, x1, y1), ...]。
    """
    blocks = page.get_text("blocks")  # (x0,y0,x1,y1,text,...)
    # 标题：Algorithm N / Procedure N，限制在本栏
    titles = []
    for b in blocks:
        tx = " ".join(b[4].split())
        if col_x0 - 6 <= b[0] <= col_x1 and re.search(r"\b(Algorithm|Procedure)\s+\d+", tx):
            titles.append(b)
    if not titles:
        return []

    rects: list[tuple[float, float, float, float]] = []
    for t in titles:
        tx0, ty0 = t[0], t[1]
        # 行号块：同栏（x 接近标题左边界）、在标题下方
        rows = [
            b for b in blocks
            if b[1] >= ty0 - 2 and abs(b[0] - tx0) < 24
            and _LINE_NUMBER_RE.match(b[4])
        ]
        if len(rows) < 3:
            continue
        # 底边 = 最后一个行号块的 y1，再加一点余量包住同行说明文字
        y1 = max(b[3] for b in rows) + 2
        # 右边界 = 这些行号块与同高度正文块的最大 x1（伪代码正文比行号宽）
        same_band = [
            b for b in blocks
            if b[1] >= ty0 - 2 and b[1] <= y1
            and col_x0 - 6 <= b[0] <= col_x1
            and (any(kw in " ".join(b[4].split()) for kw in _ALGO_KEYWORDS)
                 or _LINE_NUMBER_RE.match(b[4])
                 or re.search(r"[=+\-*/←→∈∑√]|end if|end for|for each|do\b", b[4]))
        ]
        x1 = max([t[2]] + [b[2] for b in same_band])
        x1 = min(x1, col_x1)
        rects.append((tx0 - 2, ty0 - 2, x1 + 2, y1))
    return rects


def restore_algorithm_regions(
    original_pdf: str | Path,
    translated_pdf: str | Path,
    dst: str | Path | None = None,
    dual: bool = False,
    scale: float = 4.0,
) -> AlgorithmRestoreResult:
    """把译文中损坏的 Algorithm 伪代码区用原文渲染覆盖。

    背景
    ----
    BabelDOC/DocLayout-YOLO 只识别 figure/table/formula 等 10 类，没有 algorithm 类；
    翻译引擎会把 Algorithm 伪代码当普通段落翻译，导致上下标、求和号、箭头、希腊字母
    丢失，糊成一团。本函数用【文本特征】在原文页定位 Algorithm 块，从原文高清渲染
    后覆盖译文对应位置，使伪代码与公式保持原样（与 restore_figure_regions 同理）。

    Args:
        original_pdf: 原始英文 PDF（单页宽）
        translated_pdf: 译文 PDF（mono 单页宽 / dual 双页宽左右对照）
        dst: 输出路径（None=原地覆盖 translated_pdf）
        dual: 译文是否为左右对照 dual PDF（是则译文右半页 x 偏移 +半页宽）
        scale: 渲染倍率
    """
    import os

    import pymupdf

    original_pdf = Path(original_pdf)
    translated_pdf = Path(translated_pdf)
    dst = Path(dst) if dst else translated_pdf
    result = AlgorithmRestoreResult()

    src = pymupdf.open(original_pdf)
    out = pymupdf.open(translated_pdf)
    tmp = dst.with_name(dst.name + ".algo-tmp")

    try:
        n = min(src.page_count, out.page_count)
        for pi in range(n):
            spage, opage = src[pi], out[pi]
            result.pages_scanned += 1

            # 原文页可能比译文页窄（dual 是双页宽）。原文栏范围按原文页宽算。
            sw = spage.rect.width
            # 单栏或双栏：把原文页按栏扫描（左栏 0..sw/2，右栏 sw/2..sw）
            # 对双栏论文，Algorithm 可能在任一栏；分别检测两栏。
            col_ranges = [(0, sw / 2), (sw / 2, sw)] if sw > 500 else [(0, sw)]
            rects: list[tuple[float, float, float, float]] = []
            for cx0, cx1 in col_ranges:
                rects.extend(_find_algorithm_rects(spage, cx0, cx1))

            for (x0, y0, x1, y1) in rects:
                src_rect = pymupdf.Rect(x0, y0, x1, y1)
                if src_rect.is_empty or src_rect.width < 20 or src_rect.height < 20:
                    continue

                # 目标 rect：dual 右半页需 x 偏移半个译文页宽
                dst_rect = pymupdf.Rect(src_rect)
                if dual:
                    shift = opage.rect.width / 2.0
                    dst_rect = pymupdf.Rect(
                        src_rect.x0 + shift, src_rect.y0,
                        src_rect.x1 + shift, src_rect.y1,
                    )

                try:
                    clip_pix = spage.get_pixmap(
                        matrix=pymupdf.Matrix(scale, scale), clip=src_rect, alpha=False
                    )
                    image_bytes = clip_pix.tobytes("png")
                    opage.add_redact_annot(dst_rect, fill=None)
                    opage.apply_redactions(
                        images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                        graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                        text=pymupdf.PDF_REDACT_TEXT_REMOVE,
                    )
                    opage.insert_image(dst_rect, stream=image_bytes, overlay=True)
                    result.regions_restored += 1
                except Exception as e:  # noqa: BLE001
                    result.warnings.append(
                        f"p{pi+1} 算法区 {tuple(round(v) for v in src_rect)} 覆盖失败: "
                        f"{type(e).__name__}: {e}"
                    )

        out.save(tmp, garbage=3, deflate=True)
        out.close()
        src.close()
        os.replace(tmp, dst)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
        for d in (src, out):
            try:
                d.close()
            except Exception:
                pass

    return result


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        r = normalize_pdf(arg)
        print(arg, r)


@dataclass
class FigureRestoreResult:
    pages_scanned: int = 0
    regions_restored: int = 0
    warnings: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"FigureRestoreResult(pages={self.pages_scanned}, "
            f"regions={self.regions_restored}, warnings={len(self.warnings)})"
        )


def restore_figure_regions(
    original_pdf: str | Path,
    translated_pdf: str | Path,
    dst: str | Path | None = None,
    dual: bool = False,
    confidence: float = 0.7,
    scale: float = 3.0,
) -> FigureRestoreResult:
    """把译文中"图/表区域"用原文渲染图覆盖，使图内文字保持原样。

    对 BabelDOC 把矢量框架图内英文标注翻译成中文的问题，这是唯一彻底的解法：
    检测原 PDF 的 figure/table 区域 -> 从原文高清渲染该区域 -> 覆盖译文对应位置。

    Args:
        original_pdf: 原始英文 PDF
        translated_pdf: 译文 PDF（mono 或 dual）
        dst: 输出路径（None=原地覆盖 translated_pdf）
        dual: 译文是否为左右对照 dual PDF（是则右半页 x 偏移 +半页宽）
        confidence: 布局检测置信度阈值
        scale: 渲染倍率（越高图越清晰）
    """
    import os

    import numpy as np
    import pymupdf

    from babeldoc.docvision.doclayout import DocLayoutModel

    original_pdf = Path(original_pdf)
    translated_pdf = Path(translated_pdf)
    dst = Path(dst) if dst else translated_pdf
    result = FigureRestoreResult()

    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    layout = DocLayoutModel.load_onnx()
    src = pymupdf.open(original_pdf)
    out = pymupdf.open(translated_pdf)
    tmp = dst.with_name(dst.name + ".fig-tmp")

    try:
        n = min(src.page_count, out.page_count)
        for pi in range(n):
            spage, opage = src[pi], out[pi]
            result.pages_scanned += 1

            # 用原文页检测图区域
            pix = spage.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            detections = layout.predict(img)[0]
            names = detections.names

            for box in detections.boxes:
                name = names.get(int(box.cls), "")
                if name not in ("figure", "table") or box.conf < confidence:
                    continue
                # 检测坐标是 1.5x 渲染图，换算回 PDF 坐标
                x1, y1, x2, y2 = [v / 1.5 for v in box.xyxy]
                src_rect = pymupdf.Rect(x1, y1, x2, y2)
                if src_rect.is_empty or src_rect.width < 10 or src_rect.height < 10:
                    continue

                # 目标 rect：dual 右半页需要 x 偏移半页宽
                dst_rect = pymupdf.Rect(src_rect)
                if dual:
                    shift = opage.rect.width / 2.0
                    dst_rect = pymupdf.Rect(
                        src_rect.x0 + shift, src_rect.y0,
                        src_rect.x1 + shift, src_rect.y1,
                    )

                try:
                    # 从原文高清渲染该区域
                    clip_pix = spage.get_pixmap(
                        matrix=pymupdf.Matrix(scale, scale), clip=src_rect, alpha=False
                    )
                    image_bytes = clip_pix.tobytes("png")
                    # 擦除译文该区域文字（保留图形/图片），再贴原文图
                    opage.add_redact_annot(dst_rect, fill=None)
                    opage.apply_redactions(
                        images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                        graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                        text=pymupdf.PDF_REDACT_TEXT_REMOVE,
                    )
                    opage.insert_image(dst_rect, stream=image_bytes, overlay=True)
                    result.regions_restored += 1
                except Exception as e:  # noqa: BLE001
                    result.warnings.append(f"p{pi+1} 区域 {name} 覆盖失败: {type(e).__name__}: {e}")

        out.save(tmp, garbage=3, deflate=True)
        out.close()
        src.close()
        os.replace(tmp, dst)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
        for d in (src, out):
            try:
                d.close()
            except Exception:
                pass

    return result
