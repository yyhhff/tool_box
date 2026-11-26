"""BabelDOC 自动术语表清洗（规则来源：术语表清洗规则.md，R1-R7）。

把 BabelDOC 产出的 ``source,target,tgt_lng`` 三列原始术语表，加工成可交付给
买家的两列中英术语对照表：去 BOM、去空列、去自对照、去噪声、拼写修正、
缩写译法规范化与大小写/单复数归一去重。

保守原则（R7）：宁可少删，不可误删有价值术语；判断不了的保留。
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

# R1/R2：交付表头，严格两列
HEADER = ("英文术语", "中文译法")

# R6：有明确全称和通用中文名的缩写 -> 中文译法。
# 注意：VulSPG / R-GCN / SPG / LSTM / GRU / FFmpeg 是锁定术语，禁止映射。
ABBREVIATION_ZH = {
    "cfg": "控制流图",
    "pdg": "程序依赖图",
    "cpg": "代码属性图",
    "ast": "抽象语法树",
    "syvc": "基于语法的漏洞候选项",
    "syvcs": "基于语法的漏洞候选项",
}

# R6：英文误译短语修正
PHRASE_FIX_ZH = {
    "code property graph": "代码属性图",
}

# R5：仅在语义完全等价时做单复数归一（归一后的 key）
PLURAL_CANONICAL = {
    "syvcs": "syvc",
    "vulnerable statements": "vulnerable statement",
}

# R4.6：拼写错误/断词修正 -> (规范 key, 规范中文译法)。修正后保留并参与去重。
SPELL_FIX = {
    "unsignedint": ("unsigned int", "无符号整型"),
    "uint max": ("uint_max", "无符号整数最大值"),
    "patched coda": ("patched code", "已修补代码"),
    "saro dataset": ("sard dataset", "SARD 数据集"),
}

# R5：规范英文写法（key -> 输出 source）
CANONICAL_SOURCE = {
    "unsigned int": "unsigned int",
    "uint_max": "UINT_MAX",
    "patched code": "Patched code",
    "sard dataset": "SARD dataset",
}

# R4.4/R4.5：代码标识符 / API / 函数名 / OCR 乱码（精确命中）
CODE_IDENTIFIERS = frozenset(
    {
        "malloc", "calloc", "realloc", "free", "zalloc", "memset", "memcpy",
        "strcpy", "strlen", "printf", "fopen", "fclose", "av_malloc", "av_free",
        "ff_png_zallo",
    }
)

# R4.3：版权 / 许可 / 时间声明关键词
_NOISE_PHRASES = ("licensed use", "copyright", "rights reserved", "utc")

# R4.1 作者引用：Zhou et al. / Li et al.
_AUTHOR_RE = re.compile(r"\bet\s+al\.?$", re.IGNORECASE)
# R4.2 日期：May 07,2025
_DATE_RE = re.compile(
    r"^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s*\d{4}$",
    re.IGNORECASE,
)
# R4.5 OCR 乱码：连续下划线、或短 token 中夹路径斜杠
_OCR_RE = re.compile(r"__|(?<!\s)/")


def _norm(value: str) -> str:
    return " ".join(value.split()).strip().lower()


def _has_chinese(value: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in value)


def _noise_reason(source: str) -> str | None:
    """返回命中的 R4 子规则编号；无法归因则返回 None（R7 保留）。"""
    key = _norm(source)
    if key in CODE_IDENTIFIERS:
        return "R4.4 代码标识符/函数名"
    if " " not in source.strip() and _OCR_RE.search(source):
        return "R4.5 OCR 乱码"
    if _AUTHOR_RE.search(source.strip()):
        return "R4.1 作者引用"
    if _DATE_RE.match(source.strip()):
        return "R4.2 日期"
    if any(phrase in key for phrase in _NOISE_PHRASES):
        return "R4.3 版权/许可/时间声明"
    return None


def clean_glossary(src_csv: str | Path, dst_csv: str | Path | None = None) -> dict:
    """清洗 BabelDOC 原始术语表。

    Args:
        src_csv: 输入 csv 路径（source,target,tgt_lng 或已清洗的中文两列）。
        dst_csv: 输出路径；None 表示原地覆盖 src_csv。

    Returns:
        dict: input_rows / output_rows / removed_self_pairs / removed_noise /
              normalized（以上均为计数）, output_path（字符串路径），
              另附 removed_self_examples / removed_noise_examples /
              normalized_examples 供逐条核验。
    """
    src = Path(src_csv)
    dst = Path(dst_csv) if dst_csv is not None else src

    # R1：utf-8-sig 读取自动去掉 BOM
    with src.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or ())
        # 兼容重复清洗：已输出中文表头时也能读回
        if "英文术语" in fields and "中文译法" in fields:
            src_col, tgt_col = "英文术语", "中文译法"
        else:
            src_col, tgt_col = "source", "target"
        raw_rows = [(row.get(src_col) or "", row.get(tgt_col) or "") for row in reader]

    kept: list[tuple[str, str]] = []
    seen: dict[str, tuple[int, str, str]] = {}  # key -> (kept 下标, source, target)
    removed_self: list[dict] = []
    removed_noise: list[dict] = []
    normalized: list[dict] = []
    n_self = n_noise = n_norm = 0

    for source, target in raw_rows:
        source, target = source.strip(), target.strip()
        if not source or not target:
            continue

        original = f"{source},{target}"
        key = _norm(source)

        # R4.6：拼写错误/断词先修正为确定形式，再参与去重（不丢弃）
        if key in SPELL_FIX:
            fixed_key, fixed_target = SPELL_FIX[key]
            normalized.append(
                {"source": source, "before": target, "after": fixed_target, "reason": "R4.6 拼写修正"}
            )
            key, target = fixed_key, fixed_target
            n_norm += 1

        # R5：单复数归一（仅语义等价项）
        if key in PLURAL_CANONICAL:
            key = PLURAL_CANONICAL[key]

        # R5：规范英文写法
        if key in CANONICAL_SOURCE:
            source = CANONICAL_SOURCE[key]

        # R6：缩写/短语译法规范化（先做，使 CPG,CPG 等不再被当作自对照丢弃）
        canonical = ABBREVIATION_ZH.get(key) or PHRASE_FIX_ZH.get(key)
        if canonical is not None and target != canonical:
            normalized.append(
                {"source": source, "before": target, "after": canonical, "reason": "R6 译法规范化"}
            )
            target = canonical
            n_norm += 1

        # R4：噪声过滤（拼写修正过的条目不再按噪声处理）
        reason = _noise_reason(source)
        if reason is not None:
            removed_noise.append({"row": original, "reason": reason})
            n_noise += 1
            continue

        # R3：英英自对照（大小写/空格归一后相同）
        if _norm(source) == _norm(target):
            removed_self.append({"row": original, "reason": "R3 英英自对照"})
            n_self += 1
            continue

        # R5：归一去重，保留信息量更大（有中文译法）的一条，否则保留首次出现
        if key in seen:
            index, old_source, old_target = seen[key]
            if _has_chinese(target) and not _has_chinese(old_target):
                seen[key] = (index, source, target)
                kept[index] = (source, target)
                n_norm += 1
            else:
                normalized.append(
                    {"source": source, "before": target, "after": f"合并至 {old_source}", "reason": "R5 归一去重"}
                )
            continue

        seen[key] = (len(kept), source, target)
        kept.append((source, target))

    # R1/R2：UTF-8 无 BOM、严格两列、保持原始相对顺序
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerows(kept)

    return {
        "input_rows": len(raw_rows),
        "output_rows": len(kept),
        "removed_self_pairs": n_self,
        "removed_noise": n_noise,
        "normalized": n_norm,
        "output_path": str(dst),
        "removed_self_examples": removed_self,
        "removed_noise_examples": removed_noise,
        "normalized_examples": normalized,
    }
