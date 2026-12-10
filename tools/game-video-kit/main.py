"""game-video-kit：情侣游戏视频 AI 内容工具箱。

三层架构的第二层：脚本工厂 / 字幕 / 高光 / 标题 / 双平台导出。
第一层（皮套+OBS录制）与第三层（发布）由人完成，见 setup_guide.md。
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import find_topic, llm_label, load_persona, load_topics, OUTPUT_DIR
from export import build_package
from highlights import find_highlights, write_highlights
from script_factory import generate as generate_script
from subtitle import transcribe, write_subtitles
from titles import generate as generate_titles


def cmd_persona(args):
    p = load_persona()
    if args.raw:
        print(json.dumps(p, ensure_ascii=False, indent=2))
        return
    print(f"【人设】{p['name']} —— {p['tagline']}")
    print(f"\n目标人群：{p['target_audience']}")
    print("\n性格核心：")
    for x in p["personality"]["core"]:
        print(f"  - {x}")
    print("\n口头禅：")
    for x in p["catchphrases"]:
        print(f"  - {x}")
    print("\n说话风格：")
    print(f"  {p['personality']['voice_style']}")
    print("\n红线（不可越）：")
    for x in p["red_lines"]:
        print(f"  - {x}")
    print("\n情侣互动规则：")
    for x in p["relationship"]["interaction_rules"]:
        print(f"  - {x}")
    print(f"\nLLM 状态：{llm_label()}")


def cmd_topics(args):
    topics = load_topics()
    if args.game:
        topics = [t for t in topics if args.game in t["game"]]
    print(f"共 {len(topics)} 条选题：\n")
    for t in topics:
        print(f"[{t['id']}] {t['game']}｜{t['title']}")
        print(f"     钩子：{t['hook']}")
        print(f"     首发：{t['platform']}\n")


def cmd_script(args):
    path = generate_script(args.topic, args.duration, use_llm=not args.no_llm)
    print(f"脚本已生成：{path}")


def cmd_subtitle(args):
    segments, info = transcribe(args.video, args.model)
    print(f"识别完成：{len(segments)} 段，语言={getattr(info, 'language', 'zh')}")
    paths = write_subtitles(args.topic, segments)
    for k, v in paths.items():
        print(f"  {k}: {v}")
    # 顺手存 segments 供 highlights 直接读（无需重复转写）
    print(f"提示：可运行 highlights --topic {args.topic} 直接从字幕挑高光")


def _load_segments(topic_id):
    seg_path = OUTPUT_DIR / topic_id / f"{topic_id}_subtitle.json"
    if not seg_path.exists():
        raise FileNotFoundError(
            f"找不到字幕 JSON：{seg_path}，请先运行 subtitle 命令"
        )
    with seg_path.open(encoding="utf-8") as f:
        return json.load(f)


def cmd_highlights(args):
    if args.video:
        segments, _ = transcribe(args.video, args.model)
    else:
        segments = _load_segments(args.topic)
    highlights = find_highlights(segments, top_n=args.top)
    if not highlights:
        print("未识别到明显高光片段（关键词/情绪词未命中）。可检查字幕内容或手动剪辑。")
        return
    paths = write_highlights(args.topic, highlights)
    print(f"挑出 {len(highlights)} 个高光区间：")
    for i, h in enumerate(highlights, 1):
        print(f"  {i}. {h['start']:.1f}s → {h['end']:.1f}s｜{h['reason']}")
    for k, v in paths.items():
        print(f"  {k}: {v}")


def cmd_titles(args):
    paths, data = generate_titles(args.topic)
    print(f"标题来源：{data['_source']}")
    for platform, label in (("douyin", "抖音"), ("bilibili", "B站")):
        print(f"\n【{label}】")
        for i, t in enumerate(data[platform]["titles"], 1):
            print(f"  {i}. {t}")
        print(f"  标签：{' '.join(data[platform]['tags'])}")
    for k, v in paths.items():
        print(f"  {k}: {v}")


def cmd_export(args):
    md, js = build_package(args.topic)
    print(f"发布清单已生成：{md}")
    print(f"机器可读清单：{js}")
    print("\n提醒：这是清单不是自动发布，请人工终审后再发。")


def cmd_pipeline(args):
    from pipeline import run_pipeline

    print(f"开始流水线：topic={args.topic}，video={args.video}")
    result = run_pipeline(args.topic, args.video, model=args.model, top_n=args.top)
    for s in result["steps"]:
        mark = "✔" if s["ok"] else "✘"
        print(f"  {mark} {s['name']}：{s['detail']}")
    print(f"\n产物目录：{result['output_dir']}")
    if result["error"]:
        print(f"错误：{result['error']}", file=sys.stderr)
        sys.exit(1)
    print("提醒：高光区间与标题请人工终审后再发。")


def cmd_serve(args):
    from server import serve

    serve(args.port)


def main():
    parser = argparse.ArgumentParser(
        description="game-video-kit：情侣游戏视频 AI 内容工具箱（脚本/字幕/高光/标题/双平台导出）"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("persona", help="查看人设卡")
    p.add_argument("--raw", action="store_true", help="输出原始 JSON")
    p.set_defaults(func=cmd_persona)

    p = sub.add_parser("topics", help="列出选题")
    p.add_argument("--game", help="按游戏筛选（饥困荒野/三角洲行动/和平精英）")
    p.set_defaults(func=cmd_topics)

    p = sub.add_parser("script", help="生成脚本初稿")
    p.add_argument("topic", help="选题 ID，如 J-01")
    p.add_argument("--duration", type=int, default=60, help="建议时长秒数，默认60")
    p.add_argument("--no-llm", action="store_true", help="强制用本地模板，不调大模型")
    p.set_defaults(func=cmd_script)

    p = sub.add_parser("subtitle", help="本地 Whisper 转字幕")
    p.add_argument("--topic", required=True, help="选题 ID（产物归档目录）")
    p.add_argument("--video", required=True, help="视频文件路径")
    p.add_argument("--model", help="Whisper 模型名，覆盖 config.json")
    p.set_defaults(func=cmd_subtitle)

    p = sub.add_parser("highlights", help="从字幕挑高光切片区间")
    p.add_argument("--topic", required=True, help="选题 ID")
    p.add_argument("--video", help="直接指定视频（不传则读已生成的字幕 JSON）")
    p.add_argument("--model", help="Whisper 模型名")
    p.add_argument("--top", type=int, default=5, help="最多几个高光，默认5")
    p.set_defaults(func=cmd_highlights)

    p = sub.add_parser("titles", help="生成多平台标题/标签")
    p.add_argument("topic", help="选题 ID")
    p.set_defaults(func=cmd_titles)

    p = sub.add_parser("export", help="生成双平台发布素材清单")
    p.add_argument("topic", help="选题 ID")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser(
        "pipeline", help="一键流水线：视频→字幕→高光→标题→发布清单"
    )
    p.add_argument("--topic", required=True, help="选题 ID，如 J-01")
    p.add_argument("--video", required=True, help="视频文件路径")
    p.add_argument("--model", help="Whisper 模型名，覆盖 config.json")
    p.add_argument("--top", type=int, default=5, help="最多几个高光，默认5")
    p.set_defaults(func=cmd_pipeline)

    p = sub.add_parser(
        "serve", help="手机上传服务：手机浏览器传视频，自动跑流水线"
    )
    p.add_argument("--port", type=int, default=8310, help="端口，默认8310")
    p.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    try:
        args.func(args)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        print(f"错误：{e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
