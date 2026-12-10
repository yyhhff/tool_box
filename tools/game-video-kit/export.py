"""双平台发布素材清单：把脚本/字幕/高光/标题整合成可照着发的清单。"""

import json
from pathlib import Path

from common import OUTPUT_DIR, find_topic, load_persona, safe_name, write_output
from titles import generate as generate_titles


def build_package(topic_id):
    """汇总某选题在输出目录里的所有产物，生成双平台发布清单。"""
    topic = find_topic(topic_id)
    if not topic:
        raise ValueError(f"找不到选题 {topic_id}")

    out_dir = OUTPUT_DIR / topic_id
    if not out_dir.exists():
        raise FileNotFoundError(
            f"还没有 {topic_id} 的产物，请先依次运行 script / subtitle / highlights / titles"
        )

    files = sorted(p.name for p in out_dir.iterdir() if p.is_file())
    _, titles = generate_titles(topic_id)
    persona = load_persona()

    md = [
        f"# 发布素材包：{topic['title']}",
        "",
        f"> 游戏：{topic['game']}｜选题：{topic_id}｜人设：{persona['name']}",
        "> 这是清单，不是自动发布。请人工终审后再发。",
        "",
        "## 抖音（15-60 秒高光切片）",
        "",
        f"- 标题（选一）：{titles['douyin']['titles'][0]}",
        f"- 备选：{titles['douyin']['titles'][1]} ｜ {titles['douyin']['titles'][2]}",
        f"- 标签：{' '.join(titles['douyin']['tags'])}",
        "- 画幅：9:16 竖屏，前 3 秒强钩子",
        "- 素材：优先用 highlights 清单里 15-60 秒的切片区间",
        "",
        "## B站（3-8 分钟完整实况）",
        "",
        f"- 标题（选一）：{titles['bilibili']['titles'][0]}",
        f"- 备选：{titles['bilibili']['titles'][1]} ｜ {titles['bilibili']['titles'][2]}",
        f"- 标签：{' '.join(titles['bilibili']['tags'])}",
        "- 画幅：16:9 横屏，可保留翻车与长线叙事",
        "- 素材：用完整录屏 + 字幕，钩子放开头",
        "",
        "## 合规终审清单（发布前逐项确认）",
        "",
        "- [ ] AI 辅助部分已按平台要求标识（真声皮套/AI 初稿均适用）",
        "- [ ] 没搬游戏 OST/BGM 或综艺原片做实质替代",
        "- [ ] 冲突点只在游戏事件，没制造现实情侣对立",
        "- [ ] 没有骂人/黄腔/地域黑/政治敏感内容",
        "- [ ] 人设红线已过一遍（见 persona.json）",
        "",
        "## 本选题已生成产物",
        "",
    ]
    md += [f"- {f}" for f in files]
    md.append("")

    md_path = write_output(topic_id, f"{topic_id}_publish_package.md", "\n".join(md))
    manifest = {
        "topic_id": topic_id,
        "game": topic["game"],
        "title": topic["title"],
        "files": files,
        "titles": titles,
        "package": str(md_path),
    }
    json_path = write_output(
        topic_id,
        f"{topic_id}_publish_manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2),
    )
    return md_path, json_path
