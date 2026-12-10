"""多版本标题/标签生成：抖音钩子句 vs B站故事句，可 LLM 可本地模板。"""

from common import (
    call_llm,
    find_topic,
    llm_label,
    llm_settings,
    load_persona,
    write_output,
)

PLATFORM_TAGS = {
    "douyin": [
        "#情侣日常", "#情侣游戏", "#游戏日常", "#情侣搞笑", "#游戏高光",
    ],
    "bilibili": [
        "#情侣", "#游戏实况", "#游戏日常", "#双人游戏",
    ],
}
GAME_TAGS = {
    "饥困荒野": ["#饥困荒野", "#饥荒手游", "#沙盒生存"],
    "三角洲行动": ["#三角洲行动", "#三角洲", "#出红了"],
    "和平精英": ["#和平精英", "#吃鸡", "#绝地求生手游"],
}


def _render_prompt(persona, topic):
    return f"""为情侣游戏视频写标题和标签，输出 JSON（不要 markdown 代码块）。

游戏：{topic['game']}
选题：{topic['title']}
钩子：{topic['hook']}
冲突：{topic['conflict']}
人设：{persona['name']}，{persona['tagline']}

要求：
- douyin：3 个标题，每个 ≤20 字，前 3 秒强钩子、口语化、带悬念或反差
- bilibili：3 个标题，每个 ≤30 字，故事化、有信息量、适合完整实况
- 每个平台配 6 个标签（含游戏标签 + 情侣/实况标签）
- 禁止标题党到与内容无关；禁止低俗擦边

输出格式：
{{"douyin": {{"titles": ["...", "...", "..."], "tags": ["#..."]}}, "bilibili": {{"titles": ["...", "...", "..."], "tags": ["#..."]}}}}"""


def _local_titles(topic):
    """本地模板：基于选题字段拼出可用标题，诚实标注来源。"""
    game = topic["game"]
    title = topic["title"]
    hook = topic["hook"]
    # 避免截断英文单词：按语义取完整短句，超长再截断
    twist_short = topic["twist"].split("，")[0][:12]
    dy_titles = [
        hook[:20] if len(hook) <= 20 else hook[:19] + "…",
        f"{game}：{title[:14]}" if len(title) <= 14 else f"{game}：{title[:13]}…",
        f"对象这波操作，我直接{twist_short}",
    ]
    bili_titles = [
        title,
        f"【{game}】情侣双人实况：{topic['conflict']}",
        f"和对象玩{game}，{topic['twist']}",
    ]
    return {
        "douyin": {
            "titles": dy_titles,
            "tags": (PLATFORM_TAGS["douyin"] + GAME_TAGS.get(game, []))[:6],
        },
        "bilibili": {
            "titles": bili_titles,
            "tags": (PLATFORM_TAGS["bilibili"] + GAME_TAGS.get(game, []))[:6],
        },
    }


def generate(topic_id):
    topic = find_topic(topic_id)
    if not topic:
        raise ValueError(f"找不到选题 {topic_id}")
    persona = load_persona()

    source = llm_label()
    if llm_settings()[0]:
        try:
            import json

            body = call_llm(_render_prompt(persona, topic))
            data = json.loads(body.strip().strip("```json").strip("```").strip())
            # 结构校验，坏了就降级
            if not all(
                k in data and "titles" in data[k] and "tags" in data[k]
                for k in ("douyin", "bilibili")
            ):
                raise ValueError("LLM 返回结构不符合预期")
        except Exception:
            data = _local_titles(topic)
            source = "本地模板生成（LLM 不可用，已降级）"
    else:
        data = _local_titles(topic)

    data["_source"] = source
    data["_topic_id"] = topic_id
    data["_game"] = topic["game"]

    md = [f"# 标题/标签：{topic['title']}", "", f"> 来源：{source}", ""]
    for platform, label in (("douyin", "抖音"), ("bilibili", "B站")):
        md.append(f"## {label}")
        md.append("")
        md.append("标题（选一个）：")
        for i, t in enumerate(data[platform]["titles"], 1):
            md.append(f"{i}. {t}")
        md.append("")
        md.append("标签：" + " ".join(data[platform]["tags"]))
        md.append("")

    paths = {
        "md": write_output(topic_id, f"{topic_id}_titles.md", "\n".join(md)),
        "json": write_output(
            topic_id, f"{topic_id}_titles.json", __import__("json").dumps(data, ensure_ascii=False, indent=2)
        ),
    }
    return paths, data
