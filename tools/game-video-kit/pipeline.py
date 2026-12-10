"""一键流水线：视频 → 字幕 → 高光 → 标题 → 发布清单。

CLI（main.py pipeline）与手机上传服务（server.py）共用本模块。
每步独立记录状态，字幕失败则高光跳过（依赖链），标题/导出不受影响。
"""

from common import OUTPUT_DIR
from export import build_package
from highlights import find_highlights, write_highlights
from subtitle import transcribe, write_subtitles
from titles import generate as generate_titles


def run_pipeline(topic_id, video_path, model=None, top_n=5):
    """同步执行全链路，返回结果字典（含每步状态、摘要、产物路径）。

    任何一步失败抛出前会把已完成步骤写进结果；字幕失败直接抛
    （后续高光无数据可用），标题/导出失败不阻断整体。
    """
    steps = []
    result = {
        "topic": topic_id,
        "video": str(video_path),
        "steps": steps,
        "highlights": [],
        "titles": None,
        "outputs": {},
        "output_dir": str(OUTPUT_DIR / topic_id),
        "error": None,
    }

    # 1. 字幕
    segments, info = transcribe(video_path, model)
    sub_paths = write_subtitles(topic_id, segments)
    steps.append({"name": "subtitle", "ok": True, "detail": f"{len(segments)} 段字幕"})
    result["outputs"]["subtitle"] = {k: str(v) for k, v in sub_paths.items()}

    # 2. 高光（依赖字幕；无命中不算失败）
    highlights = find_highlights(segments, top_n=top_n)
    if highlights:
        hl_paths = write_highlights(topic_id, highlights)
        result["outputs"]["highlights"] = {k: str(v) for k, v in hl_paths.items()}
    steps.append(
        {
            "name": "highlights",
            "ok": True,
            "detail": f"{len(highlights)} 个高光区间" if highlights else "未命中关键词，建议手动剪辑",
        }
    )
    result["highlights"] = highlights

    # 3. 标题
    try:
        title_paths, title_data = generate_titles(topic_id)
        result["titles"] = title_data
        result["outputs"]["titles"] = {k: str(v) for k, v in title_paths.items()}
        steps.append({"name": "titles", "ok": True, "detail": title_data.get("_source", "")})
    except Exception as e:  # 标题失败不阻断导出
        steps.append({"name": "titles", "ok": False, "detail": str(e)})

    # 4. 发布清单
    try:
        md, js = build_package(topic_id)
        result["outputs"]["export"] = {"md": str(md), "json": str(js)}
        steps.append({"name": "export", "ok": True, "detail": "双平台发布清单已生成"})
    except Exception as e:
        steps.append({"name": "export", "ok": False, "detail": str(e)})

    return result
