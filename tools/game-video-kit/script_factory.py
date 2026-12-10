"""脚本工厂：人设卡 + 选题 → 分镜脚本初稿。

分镜结构固定为：钩子(0-3s) → 铺垫 → 冲突升级 → 反转/翻车 → 护短收尾。
有 LLM 用 LLM，无 key 走本地模板兜底（明确标注来源）。
"""

from common import (
    call_llm,
    find_topic,
    llm_label,
    llm_settings,
    load_persona,
    safe_name,
    write_output,
)


def _render_prompt(persona, topic, duration):
    return f"""请为一个情侣双人游戏视频写分镜脚本初稿。

【人设】{persona['name']}：{persona['tagline']}
性格：{'、'.join(persona['personality']['core'])}
口头禅：{'、'.join(persona['catchphrases'][:5])}
说话风格：{persona['personality']['voice_style']}

【选题】{topic['title']}
前3秒钩子：{topic['hook']}
冲突点：{topic['conflict']}
反转收尾：{topic['twist']}
游戏：{topic['game']}

【要求】
1. 严格按 5 段输出：钩子(0-3s)、铺垫、冲突升级、反转/翻车、护短收尾。
2. 每段给出：时间轴、画面内容、小野台词（真声，口语化短句）、对象台词、音效/BGM提示。
3. 总时长约 {duration} 秒，台词别太长，留呼吸感。
4. 冲突只发生在游戏事件上，收尾必须回到并肩作战，不制造现实对立。
5. 遵守红线：不骂人/不开黄腔/不地域黑/不政治、不搬运游戏OST与综艺原片。
6. 直接输出 Markdown 表格，不要额外解释。"""


def _local_template(persona, topic, duration):
    """无 LLM 时的本地模板兜底：结构完整、内容诚实标注为待人工填充。"""
    name = persona["name"]
    lines = [
        f"# 脚本初稿：{topic['title']}",
        "",
        f"> 来源：{llm_label()}｜选题：{topic['id']}｜游戏：{topic['game']}｜建议时长：{duration}s",
        f"> 人设：{name}（{persona['tagline']}）",
        "> 提示：本稿为骨架，台词需你按真声习惯改写后录制。",
        "",
        "| 段落 | 时间 | 画面 | 小野台词（真声） | 对象台词 | 音效/提示 |",
        "|------|------|------|------------------|----------|-----------|",
        f"| 钩子 | 0-3s | 直接上最刺激的画面/结果 | 「{topic['hook']}」 | — | 强音效切入，无铺垫 |",
        "| 铺垫 | 3-15s | 交代本局背景、两人分工 | 「家人们，今天这把我们来…」 | 「我负责…」 | 轻快BGM（注意版权，用平台曲库） |",
        f"| 冲突升级 | 15-{int(duration*0.5)}s | 拍分歧现场 | 「{topic['conflict']}」 | 「我不这么觉得！」 | 紧张音效、节奏加快 |",
        f"| 反转/翻车 | {int(duration*0.5)}-{int(duration*0.8)}s | 拍结果瞬间 | 「{topic['twist']}」 | 「啊？？」 | 静音0.5s再爆音效 |",
        f"| 护短收尾 | {int(duration*0.8)}-{duration}s | 两人并肩/相视 | 「算了，菜就多练——开玩笑的，我护着你」 | 「好嘛，下把我带你」 | 情绪落点，字幕出金句 |",
        "",
        "## 录制前自检",
        "",
        "- [ ] 前 3 秒有钩子，没有平铺直叙开场",
        "- [ ] 冲突点来自游戏事件，不是现实矛盾",
        "- [ ] 有一处护短/真心话收尾",
        "- [ ] 口头禅只用 1-2 个，不堆砌",
        "- [ ] 红线已过：无骂人/黄腔/地域黑/政治",
        "- [ ] 没搬游戏 OST 或综艺原片做实质替代",
        "- [ ] AI 辅助部分已按平台要求标识",
    ]
    return "\n".join(lines)


def generate(topic_id, duration=60, use_llm=True):
    topic = find_topic(topic_id)
    if not topic:
        raise ValueError(f"找不到选题 {topic_id}，用 list 命令查看全部选题")
    persona = load_persona()

    source = llm_label()
    if use_llm and llm_settings()[0]:
        try:
            body = call_llm(_render_prompt(persona, topic, duration))
            script = f"# 脚本初稿：{topic['title']}\n\n> 来源：{source}｜选题：{topic['id']}｜游戏：{topic['game']}\n\n{body}\n"
        except Exception as e:
            script = _local_template(persona, topic, duration)
            script = script.replace(
                "> 提示：", f"> ⚠ LLM 调用失败（{e}），已降级为本地模板。\n> 提示："
            )
    else:
        script = _local_template(persona, topic, duration)

    filename = f"{safe_name(topic_id)}_{safe_name(topic['game'])}_script.md"
    path = write_output(topic_id, filename, script)
    return path
