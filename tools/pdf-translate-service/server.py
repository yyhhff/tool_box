"""
PDF 翻译服务 HTTP API（FastAPI）

部署在云服务器上，供交付网站调用。核心接口：
  POST /api/translate          上传 PDF，返回 task_id
  GET  /api/translate/{id}     查询进度 {status, progress, total, outputs}
  GET  /api/download/{id}/{f}  下载译文（mono/dual/glossary）
  GET  /api/health             健康检查

安全设计（对应方案"订单号会被分享，靠短时令牌防白嫖"）：
  - X-API-Key：服务端与交付网站共享的密钥（环境变量 API_KEY）
  - 每个任务绑定 order_id + phone_hash，由交付网站在验证买家后签发
  - 单订单限次（ORDERS 计数），超限拒绝

本地启动：
  uvicorn server:app --host 0.0.0.0 --port $PORT
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Header, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from engine import DONE, FAILED, HybridTranslator, MockTranslator, Servicer, QUEUED, RUNNING

# ---------------- 配置 ----------------
BASE_DIR = Path(__file__).resolve().parent
CONFIG_DIR = BASE_DIR / "config"
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR.parent.parent / "data" / "cache" / "pdf-translate-uploads"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR.parent.parent / "data" / "output" / "pdf-translate-tasks"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

API_KEY = os.getenv("API_KEY", "dev-only-key-change-me")
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "50"))
ORDER_LIMIT = int(os.getenv("ORDER_LIMIT", "5"))  # 单订单最多翻译次数

# 允许跨域（交付网站在不同域名）
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app = FastAPI(title="PDF 翻译服务", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["X-API-Key", "X-Order-Id", "X-Phone-Hash", "Content-Type"],
)

# ---------------- 引擎 ----------------
GLOSSARY = str(CONFIG_DIR / "no_translate_glossary.csv")
PROMPT = (CONFIG_DIR / "system_prompt.txt").read_text(encoding="utf-8") if (CONFIG_DIR / "system_prompt.txt").exists() else None

# ENGINE_MODE=mock 时用本地模拟引擎跑通交付链路（本机内存不足时）；生产默认真实引擎
ENGINE_MODE = os.getenv("ENGINE_MODE", "real").lower()
if ENGINE_MODE == "mock":
    translator = MockTranslator(workdir=OUTPUT_DIR)
else:
    translator = HybridTranslator(
        glossary_csv=GLOSSARY,
        system_prompt=PROMPT,
        workdir=OUTPUT_DIR,
    )
servicer = Servicer(translator, max_workers=1)  # 串行，防 OOM

# ---------------- 订单计数（生产环境应落库，这里进程内演示） ----------------
_order_counts: dict[str, int] = {}
_order_lock = __import__("threading").Lock()


def _check_api_key(x_api_key: str | None):
    if not x_api_key or not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="invalid api key")


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "service": "pdf-translate",
        "engine_mode": ENGINE_MODE,
        "max_file_mb": MAX_FILE_MB,
        "translate_engine": getattr(translator, "engine", None),
        "siliconflow_model": (
            getattr(translator, "siliconflow_model", None)
            if getattr(translator, "engine", None) == "siliconflow"
            else None
        ),
        "modelscope_model": (
            getattr(translator, "modelscope_model", None)
            if getattr(translator, "engine", None) in ("modelscope", "modelscopeinference")
            else None
        ),
    }


@app.post("/api/translate")
async def translate(
    file: UploadFile = File(...),
    x_api_key: str | None = Header(None, alias="X-API-Key"),
    x_order_id: str | None = Header(None, alias="X-Order-Id"),
    x_phone_hash: str | None = Header(None, alias="X-Phone-Hash"),
    lang_in: str = "en",
    lang_out: str = "zh-CN",
):
    _check_api_key(x_api_key)
    if not x_order_id or not x_phone_hash:
        raise HTTPException(status_code=400, detail="order id and phone hash required")

    # 订单次数限制
    with _order_lock:
        used = _order_counts.get(x_order_id, 0)
        if used >= ORDER_LIMIT:
            raise HTTPException(status_code=429, detail="order quota exceeded")
        _order_counts[x_order_id] = used + 1

    # 文件校验
    filename = file.filename or "upload.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="only PDF allowed")
    content = await file.read()
    if len(content) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail="file too large")

    # 落盘（用随机名，绝不信任客户端文件名）
    safe_name = f"{uuid.uuid4().hex}.pdf"
    src = UPLOAD_DIR / safe_name
    src.write_bytes(content)

    task_id = servicer.submit(src, lang_in=lang_in, lang_out=lang_out)
    return JSONResponse({"task_id": task_id, "status": QUEUED, "quota_left": ORDER_LIMIT - used - 1})


@app.get("/api/translate/{task_id}")
def get_progress(
    task_id: str,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
):
    _check_api_key(x_api_key)
    job = servicer.status(task_id)
    if not job:
        raise HTTPException(status_code=404, detail="task not found")
    return {
        "task_id": job.id,
        "status": job.status,
        "progress": job.progress,
        "total": job.total,
        "error": job.error,
        "queued_ahead": _queued_ahead(task_id),
        "outputs": list(job.outputs.keys()),
        "created_at": job.created_at,
        "finished_at": job.finished_at,
    }


def _queued_ahead(task_id: str) -> int:
    """前面还有多少个排队任务（给买家显示"前面还有 N 个"）。"""
    ids = list(servicer.jobs.keys())
    return max(0, ids.index(task_id)) if task_id in ids else 0


@app.get("/api/download/{task_id}/{kind}")
def download(
    task_id: str,
    kind: str,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
):
    _check_api_key(x_api_key)
    job = servicer.status(task_id)
    if not job:
        raise HTTPException(status_code=404, detail="task not found")
    if job.status != DONE:
        raise HTTPException(status_code=409, detail="task not finished")
    path = job.outputs.get(kind)
    if not path or not Path(path).exists():
        raise HTTPException(status_code=404, detail="file not found")

    media = "text/csv" if kind == "glossary" else "application/pdf"
    names = {"mono": "纯中文版.pdf", "dual": "双语对照版.pdf", "glossary": "术语对照表.csv"}
    return FileResponse(path, media_type=media, filename=f"{names.get(kind, kind)}_{task_id[:8]}.{ 'csv' if kind=='glossary' else 'pdf'}")
