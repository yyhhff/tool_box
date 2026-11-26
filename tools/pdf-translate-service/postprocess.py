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
