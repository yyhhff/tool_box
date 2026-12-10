"""本地 Whisper 字幕：用 faster-whisper 离线转 SRT/VTT。

首次使用需：pip install faster-whisper，模型自动下载到 ~/.cache/huggingface。
无依赖或未装模型时给出明确安装指引，不静默失败。
"""

import json
import os
from pathlib import Path

from common import OUTPUT_DIR, get_config, write_output

# huggingface.co 直连在国内常超时/被代理拦截，默认走镜像（用户已设则不覆盖）
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")


def _timestamp(sec, vtt=False):
    ms = int(sec * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    if vtt:
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _load_audio(path):
    """取 16kHz mono float32 音频数组。

    优先走 faster-whisper 自带 decode_audio；当 av>=15（已移除
    metadata_errors 参数）与 faster-whisper 1.2.1 不兼容时，降级为
    手动用 av 解码 + 重采样，效果一致。
    """
    try:
        from faster_whisper.audio import decode_audio

        return decode_audio(str(path))
    except TypeError:
        pass  # av 兼容问题，走手动解码

    import av
    import numpy as np

    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        for frame in container.decode(stream):
            resampled = resampler.resample(frame)
            if resampled is None:
                continue
            if isinstance(resampled, tuple):
                resampled = resampled[0]
            for rf in (resampled if isinstance(resampled, list) else [resampled]):
                if rf is not None:
                    chunks.append(rf.to_ndarray())
    if not chunks:
        raise RuntimeError(f"音频流解码为空：{path}")
    pcm = np.concatenate(chunks, axis=1)[0].astype("float32") / 32768.0
    return pcm


def transcribe(video_path, model_size=None):
    """返回 segments 列表：[{start, end, text}, ...]。"""
    video = Path(video_path)
    if not video.exists():
        raise FileNotFoundError(f"找不到视频：{video}")

    cfg = get_config()
    model_size = model_size or cfg.get("whisper", {}).get("model", "tiny")
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError(
            "未安装 faster-whisper。请执行：pip install faster-whisper\n"
            "（本地离线运行，首次会自动下载模型）"
        ) from e

    audio = _load_audio(video)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        audio, language="zh", vad_filter=True, beam_size=5
    )
    result = []
    for seg in segments:
        text = seg.text.strip()
        if text:
            result.append({"start": seg.start, "end": seg.end, "text": text})
    return result, info


def write_subtitles(topic_id, segments, formats=("srt", "vtt")):
    """输出 SRT/VTT/JSON 三个文件，返回路径字典。"""
    paths = {}
    for fmt in formats:
        lines = []
        for i, seg in enumerate(segments, 1):
            start = _timestamp(seg["start"], vtt=(fmt == "vtt"))
            end = _timestamp(seg["end"], vtt=(fmt == "vtt"))
            if fmt == "vtt":
                lines.append(f"{start} --> {end}\n{seg['text']}\n")
            else:
                lines.append(f"{i}\n{start} --> {end}\n{seg['text']}\n")
        header = "WEBVTT\n\n" if fmt == "vtt" else ""
        paths[fmt] = write_output(
            topic_id, f"{topic_id}_subtitle.{fmt}", header + "\n".join(lines)
        )

    paths["json"] = write_output(
        topic_id,
        f"{topic_id}_subtitle.json",
        json.dumps(segments, ensure_ascii=False, indent=2),
    )
    return paths
