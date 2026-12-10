"""高光拆条：从字幕片段中按关键词/情绪/时长挑出可切片的高光区间。

注意：本模块只产出"时间轴 + 推荐理由 + 建议时长"的清单，不直接切割原片。
原因：① 保留人工终审权（避免切坏原片）；② 避免对字幕时间点误判导致成片翻车。
确认清单后用 ffmpeg -ss/-to 或剪映按时间轴导出即可。
"""

import json

from common import get_config, write_output


def _score(seg, keywords):
    """给字幕片段打分：关键词命中 + 感叹号 + 情绪词密度。"""
    text = seg["text"]
    score = 0
    for kw in keywords:
        if kw in text:
            score += 3
    score += text.count("！") + text.count("!")
    score += min(len(text) // 20, 3)
    return score


def find_highlights(segments, top_n=5):
    """返回高光清单：{start, end, duration, reason, text, score}。

    策略：按时间顺序把"相邻的高分片段"合并成一个区间（而不是各自扩展再判重叠）。
    这样同一段剧情里的多个爆点会合成一条完整切片，reason 汇总所有命中的关键词，
    不会因为区间重叠而漏掉后半段的高光。
    """
    cfg = get_config()
    hcfg = cfg.get("highlights", {})
    keywords = hcfg.get("keyword_boost", [])
    min_gap = hcfg.get("min_gap_sec", 3.0)
    max_clip = hcfg.get("max_clip_sec", 60.0)
    merge_gap = min_gap * 2  # 相邻高分片段间隔小于此值则合并

    hot = [seg for seg in segments if _score(seg, keywords) > 0]
    hot.sort(key=lambda s: s["start"])

    groups = []
    for seg in hot:
        if groups and seg["start"] - groups[-1][-1]["end"] <= merge_gap:
            groups[-1].append(seg)
        else:
            groups.append([seg])

    highlights = []
    for group in groups:
        start = max(0.0, group[0]["start"] - min_gap)
        end = min(group[-1]["end"] + min_gap, group[0]["start"] + max_clip)
        hits = []
        for seg in group:
            for kw in keywords:
                if kw in seg["text"] and kw not in hits:
                    hits.append(kw)
        reason = "命中情绪/关键词：" + "、".join(hits) if hits else "情绪强度高（感叹词密集）"
        highlights.append(
            {
                "start": round(start, 2),
                "end": round(end, 2),
                "duration": round(end - start, 2),
                "reason": reason,
                "text": " / ".join(s["text"] for s in group)[:120],
                "score": sum(_score(s, keywords) for s in group),
            }
        )

    # 按综合分排序取前 N，再按时间输出（保证清单从前往后看）
    highlights.sort(key=lambda h: h["score"], reverse=True)
    highlights = highlights[:top_n]
    highlights.sort(key=lambda h: h["start"])
    return highlights


def write_highlights(topic_id, highlights):
    """输出 Markdown 清单 + JSON，ffmpeg 导出命令附上。"""
    md = [f"# 高光切片清单：{topic_id}", ""]
    md.append("> 本清单为建议区间，请人工过一遍再导出（避免切坏原片）。")
    md.append("")
    md.append("| # | 起止时间 | 时长 | 推荐理由 | 字幕原文 |")
    md.append("|---|----------|------|----------|----------|")
    for i, h in enumerate(highlights, 1):
        md.append(
            f"| {i} | {h['start']:.1f}s → {h['end']:.1f}s | {h['duration']:.1f}s | "
            f"{h['reason']} | {h['text'][:40]} |"
        )
    md.append("")
    md.append("## ffmpeg 导出示例（确认后执行）")
    md.append("")
    md.append("```bash")
    for i, h in enumerate(highlights, 1):
        md.append(
            f"ffmpeg -ss {h['start']:.1f} -to {h['end']:.1f} -i input.mp4 "
            f"-c:v libx264 -preset fast -c:a aac clip_{i}.mp4"
        )
    md.append("```")
    md.append("")
    md.append("## 抖音切片建议")
    md.append("- 时长控制在 15-60 秒，竖屏 9:16（横屏素材需裁切/加背景）")
    md.append("- 前 3 秒必须有钩子，从高光区间内最刺激的 3 秒起手")

    paths = {
        "md": write_output(topic_id, f"{topic_id}_highlights.md", "\n".join(md)),
        "json": write_output(
            topic_id,
            f"{topic_id}_highlights.json",
            json.dumps(highlights, ensure_ascii=False, indent=2),
        ),
    }
    return paths
