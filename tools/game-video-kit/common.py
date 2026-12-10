"""game-video-kit 公共模块：路径、配置加载、LLM 可插拔客户端。

设计原则：零新依赖（只用标准库），无 key 时诚实降级到本地模板，
不假装调用了大模型。LLM 走 OpenAI 兼容接口（ModelScope/SiliconFlow/本地 Ollama 均可）。
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = ROOT / "data" / "input" / "game_video_kit"
OUTPUT_DIR = ROOT / "data" / "output" / "game_video_kit"
PERSONA_PATH = INPUT_DIR / "persona.json"
TOPICS_PATH = INPUT_DIR / "topics.json"
CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


def load_json(path, default=None):
    """读 JSON，文件不存在返回 default（不静默吞掉格式错误）。"""
    p = Path(path)
    if not p.exists():
        return default
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def load_persona():
    persona = load_json(PERSONA_PATH)
    if not persona:
        raise FileNotFoundError(f"找不到人设卡：{PERSONA_PATH}")
    return persona


def load_topics():
    data = load_json(TOPICS_PATH, {"topics": []})
    return data.get("topics", [])


def find_topic(topic_id):
    """按 ID 精确查找选题，找不到返回 None。"""
    for t in load_topics():
        if t.get("id", "").lower() == str(topic_id).lower():
            return t
    return None


def get_config():
    cfg = load_json(CONFIG_PATH, {}) or {}
    return cfg


def llm_settings():
    """解析 LLM 配置：环境变量优先，其次 config.json。

    返回 (url, key, model) 或 (None, None, None) 表示未配置。
    """
    cfg = get_config()
    llm = cfg.get("llm", {})
    url = os.getenv("GAME_VIDEO_LLM_URL") or llm.get("base_url")
    key = os.getenv("GAME_VIDEO_LLM_KEY") or os.getenv("MODELSCOPE_ACCESS_TOKEN")
    model = os.getenv("GAME_VIDEO_LLM_MODEL") or llm.get("model")
    if not (url and model):
        return None, None, None
    return url, key, model


def call_llm(prompt, system=None, timeout=120):
    """调用 OpenAI 兼容 chat/completions 接口，成功返回文本，失败抛异常。

    由调用方决定是否降级，本函数不吞异常。
    """
    url, key, model = llm_settings()
    if not url:
        raise RuntimeError("未配置 LLM（GAME_VIDEO_LLM_URL / config.json.llm.base_url）")

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    endpoint = url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {"model": model, "messages": messages, "temperature": 0.8, "stream": False}
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"

    req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"LLM HTTP {e.code}: {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"LLM 网络错误：{e.reason}") from e

    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError(f"LLM 返回格式异常：{str(result)[:300]}") from e


def llm_label():
    """给产物打来源标签，诚实标注是否用了大模型。"""
    url, key, model = llm_settings()
    if not url:
        return "本地模板生成（未调用大模型）"
    return f"LLM 生成（model={model}）"


def write_output(topic_id, filename, content):
    """写产物到 data/output/game_video_kit/<话题ID>/，自动建目录。"""
    out_dir = OUTPUT_DIR / topic_id
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    path.write_text(content, encoding="utf-8")
    return path


def safe_name(name):
    """Windows 文件名安全化。"""
    return "".join(c for c in name if c not in '\\/:*?"<>|').strip() or "untitled"
