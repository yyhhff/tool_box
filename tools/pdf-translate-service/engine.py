"""
混合翻译引擎：pdf2zh-next (BabelDOC) + 禁译术语表 + 强化 system prompt

设计目标（TASK-0120）：
  集成 pdf2zh+Bing 的"公式/图表零失真" 与 pdf2zh-next+LLM 的"译文流畅"。
  实现方式：用 B 引擎（LLM 译文流畅）翻译，同时用禁译术语表(hyperscan 强制匹配)
  把公式符号、图表英文标注、技术缩写锁成原文 —— 一个引擎同时拿到保真 + 流畅，
  规避双引擎并行导致的内存溢出（实测本机 6GB 内存下双引擎必崩）。

运行环境要求：
  - Python 3.11 + pdf2zh-next==2.10.2（独立 venv）
  - 内存 >= 4GB 可用（onnx 版面模型加载约需 1.5GB）
  - 首次运行自动下载 DocLayout-YOLO 模型到 ~/.cache/babeldoc/models
"""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

# 任务状态
QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
CANCELLED = "cancelled"


def _env_bool(name: str, default: bool) -> bool:
    """读取布尔环境变量：0/false/no/off 视为 False，其余视为 True。"""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "false", "no", "off", "")


@dataclass
class TranslateJob:
    """一次翻译任务的状态。线程安全由 Servicer 的锁保护。"""

    id: str
    src_path: Path
    lang_in: str = "en"
    lang_out: str = "zh-CN"
    status: str = QUEUED
    progress: int = 0  # 已完成页数
    total: int = 0
    error: str = ""
    outputs: dict[str, str] = field(default_factory=dict)  # mono/dual/glossary -> 文件名
    created_at: float = 0.0
    finished_at: float = 0.0


class ProgressBridge:
    """把 pdf2zh 的 tqdm 回调桥接到任务进度。

    BabelDOC 的进度回调签名与 pdf2zh 1.x 不同（后者是 callback(tqdm)）。
    这里同时兼容两种：
      - pdf2zh 1.x: callback(tqdm_object) -> 读 .n / .total
      - 通用: callback(int) 或 callback(n, total)
    """

    def __init__(self, on_update: Callable[[int, int], None]):
        self.on_update = on_update

    def __call__(self, *args, **kwargs):
        n, total = 0, 0
        if args:
            first = args[0]
            if hasattr(first, "n") and hasattr(first, "total"):
                n, total = int(first.n), int(first.total or 0)
            elif isinstance(first, int):
                n = first
                if len(args) > 1 and isinstance(args[1], int):
                    total = args[1]
        self.on_update(n, total)


class HybridTranslator:
    """混合翻译引擎封装。

    使用 pdf2zh_next 的编程入口 do_translate_file(settings)，
    注入禁译术语表与强化 prompt。
    """

    def __init__(
        self,
        glossary_csv: str | Path | None = None,
        system_prompt: str | None = None,
        workdir: str | Path | None = None,
        hf_endpoint: str = "https://hf-mirror.com",
        engine: str | None = None,
        siliconflow_api_key: str | None = None,
        siliconflow_model: str | None = None,
        siliconflow_base_url: str | None = None,
        modelscope_api_key: str | None = None,
        modelscope_model: str | None = None,
    ):
        self.glossary_csv = str(glossary_csv) if glossary_csv else None
        self.system_prompt = system_prompt
        self.workdir = Path(workdir) if workdir else Path(tempfile.gettempdir()) / "pdf-translate-service"
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.hf_endpoint = hf_endpoint
        # 翻译引擎可配置。默认 bing：免 key、国内节点稳定可达（SiliconFlowFree 的
        # 免费代理端点 api*.pdf2zh-next.com 在国内常被墙/超时，实测 24s ConnectTimeout）。
        # 可选 siliconflow：走官方 api.siliconflow.cn（国内可达），需 SILICONFLOW_API_KEY。
        # 可选 modelscope：走官方 api-inference.modelscope.cn/v1（国内可达、免费额度），
        # 需 MODELSCOPE_ACCESS_TOKEN；终端用户仍然免 Key。
        self.engine = (engine or os.getenv("TRANSLATE_ENGINE", "bing")).lower()
        self.siliconflow_api_key = siliconflow_api_key or os.getenv("SILICONFLOW_API_KEY")
        self.siliconflow_model = siliconflow_model or os.getenv("SILICONFLOW_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        self.siliconflow_base_url = siliconflow_base_url or os.getenv(
            "SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1"
        )
        # ModelScope API-Inference：官方国内 OpenAI 兼容端点，Token 放服务端。
        self.modelscope_api_key = (
            modelscope_api_key
            or os.getenv("MODELSCOPE_ACCESS_TOKEN")
            or os.getenv("MODELSCOPE_API_TOKEN")
            or os.getenv("MODELSCOPE_API_KEY")
            or os.getenv("MS_ACCESS_TOKEN")
        )
        self.modelscope_model = modelscope_model or os.getenv(
            "MODELSCOPE_MODEL", "Qwen/Qwen3.5-27B"
        )
        # 功能①：图内文字不翻译。翻译后在 postprocess 里用 DocLayout-YOLO 检测
        # 原 PDF 的图/表区域，用原文渲染覆盖译文对应区域，彻底避免图内标注被译。
        # 另在翻译前关闭表格 OCR 翻译（RapidOCR 会把表格内文字也送翻）。
        self.preserve_figure_text = _env_bool("PRESERVE_FIGURE_TEXT", True)
        self.figure_confidence = float(os.getenv("FIGURE_DETECT_CONFIDENCE", "0.7"))
        # 功能③：Algorithm 伪代码保真。用文本特征定位原文算法块并覆盖译文糊块。
        self.preserve_algorithm_text = _env_bool("PRESERVE_ALGORITHM_TEXT", True)
        # 功能②：异体字归一化。翻译出片后把 CJK 兼容表意字映射到标准字
        # （漏洞->漏洞），改 ToUnicode CMap，版式零改动。
        self.normalize_variant_chars = _env_bool("NORMALIZE_VARIANT_CHARS", True)
        self._lock = threading.Lock()

    def _build_settings(self, src: Path, out_dir: Path):
        """构造 pdf2zh_next SettingsModel。"""
        from pdf2zh_next.config.model import SettingsModel

        # 引擎字段是 pydantic 必填项，必须在构造时传入
        engine_settings = self._build_engine_settings()
        # 术语提取必须是支持 LLM 的引擎；Bing 不是 LLM，禁用自动术语提取。
        # 保真主力是禁译术语表（引擎无关的 hyperscan 强制替换），不受影响。
        term_settings = None if self.engine == "bing" else engine_settings
        settings = SettingsModel(
            translate_engine_settings=engine_settings,
            term_extraction_engine_settings=term_settings,
        )
        settings.basic.input_files = {str(src)}
        settings.translation.lang_in = "en"
        settings.translation.lang_out = "zh-CN"
        settings.translation.output = str(out_dir)
        # 功能①：图内文字不翻译 —— 关闭表格 OCR 翻译（RapidOCR 会把表格内
        # 文字也送去翻译）。矢量框架图的文字由 postprocess 图区域覆盖处理。
        if self.preserve_figure_text:
            settings.pdf.translate_table_text = False
        if self.engine == "bing":
            # Bing 是传统机器翻译引擎，不支持 glossary 和 system prompt。
            # 保真靠 Bing 引擎自身的公式/版式识别 + pdf2zh-next 的版面重建。
            settings.translation.no_auto_extract_glossary = True
        else:
            # LLM 引擎支持禁译术语表（hyperscan 强制替换）+ system prompt
            if self.glossary_csv:
                settings.translation.glossaries = self.glossary_csv
            if self.system_prompt:
                settings.translation.custom_system_prompt = self.system_prompt
        return settings

    def _build_engine_settings(self):
        """按 TRANSLATE_ENGINE 选择翻译引擎。"""
        from pdf2zh_next.config import translate_engine_model as tem

        if self.engine == "bing":
            return tem.BingSettings()
        if self.engine in ("siliconflow", "siliconflowfree"):
            if self.engine == "siliconflow":
                if not self.siliconflow_api_key:
                    raise RuntimeError(
                        "TRANSLATE_ENGINE=siliconflow 需要 SILICONFLOW_API_KEY 环境变量"
                    )
                return tem.SiliconFlowSettings(
                    siliconflow_api_key=self.siliconflow_api_key,
                    siliconflow_model=self.siliconflow_model,
                    siliconflow_base_url=self.siliconflow_base_url,
                )
            # siliconflowfree 保留作为可选（国内常不可达，不推荐）
            return tem.SiliconFlowFreeSettings()
        if self.engine in ("modelscope", "modelscopeinference"):
            if not self.modelscope_api_key:
                raise RuntimeError(
                    "TRANSLATE_ENGINE=modelscope 需要 MODELSCOPE_ACCESS_TOKEN 环境变量"
                )
            return tem.ModelScopeSettings(
                modelscope_api_key=self.modelscope_api_key,
                modelscope_model=self.modelscope_model,
            )
        raise ValueError(f"未知 TRANSLATE_ENGINE: {self.engine}")

    def translate(
        self,
        src: Path,
        out_dir: Path,
        job: TranslateJob | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, str]:
        """同步翻译一个 PDF，返回 {mono, dual, glossary} -> 路径。

        注意：pdf2zh_next 的进度回调需要在子进程中传递，其 do_translate_file
        不直接暴露 callback；进度通过轮询输出目录/日志推断，或由上层用页数估算。
        """
        from pdf2zh_next.high_level import do_translate_file

        os.environ["HF_ENDPOINT"] = self.hf_endpoint
        out_dir.mkdir(parents=True, exist_ok=True)
        settings = self._build_settings(src, out_dir)
        errors = do_translate_file(settings)

        # 收集产物（pdf2zh-next 命名: <base>.zh-CN.mono.pdf / .dual.pdf / .glossary.csv）
        result: dict[str, str] = {}
        base = src.stem
        for key, suffix in (
            ("mono", ".zh-CN.mono.pdf"),
            ("dual", ".zh-CN.dual.pdf"),
            ("glossary", ".zh-CN.glossary.csv"),
        ):
            candidate = out_dir / f"{base}{suffix}"
            if candidate.exists():
                result[key] = str(candidate)

        # 术语表清洗：BabelDOC 原始表带空列/自对照/噪声，原地清洗后再交付下载
        if "glossary" in result:
            try:
                from glossary_clean import clean_glossary

                clean_glossary(result["glossary"])
            except Exception as e:  # noqa: BLE001 - 清洗失败不影响主产物
                print(f"[glossary_clean] failed: {type(e).__name__}: {e}", flush=True)

        # 功能①：图内文字不翻译（用原文渲染覆盖译文的图/表区域）
        if self.preserve_figure_text:
            for key in ("mono", "dual"):
                if key in result:
                    try:
                        from postprocess import restore_figure_regions

                        rr = restore_figure_regions(
                            src, result[key], dual=(key == "dual"),
                            confidence=self.figure_confidence,
                        )
                        print(
                            f"[postprocess] {key} figure-restore: "
                            f"regions={rr.regions_restored} warnings={len(rr.warnings)}",
                            flush=True,
                        )
                    except Exception as e:  # noqa: BLE001 - 后处理失败不影响主产物
                        print(
                            f"[postprocess] {key} figure-restore failed: "
                            f"{type(e).__name__}: {e}", flush=True
                        )

        # 功能③：Algorithm 伪代码保真。DocLayout-YOLO 无 algorithm 类别，翻译引擎
        # 会把伪代码当普通段落翻译，导致上下标/求和号/箭头丢失糊成一团。
        # 用文本特征在原文定位 Algorithm 块，原文高清渲染覆盖译文对应区域。
        # 依赖：原始英文 PDF（src 即原文，单页宽）。失败不影响主产物。
        if self.preserve_algorithm_text:
            for key in ("mono", "dual"):
                if key in result:
                    try:
                        from postprocess import restore_algorithm_regions

                        ar = restore_algorithm_regions(
                            src, result[key], dual=(key == "dual"),
                        )
                        print(
                            f"[postprocess] {key} algorithm-restore: "
                            f"regions={ar.regions_restored} warnings={len(ar.warnings)}",
                            flush=True,
                        )
                    except Exception as e:  # noqa: BLE001 - 后处理失败不影响主产物
                        print(
                            f"[postprocess] {key} algorithm-restore failed: "
                            f"{type(e).__name__}: {e}", flush=True
                        )

        # 功能②：异体字归一化（改 ToUnicode CMap，版式零改动）
        if self.normalize_variant_chars:
            for key in ("mono", "dual"):
                if key in result:
                    try:
                        from postprocess import normalize_pdf

                        nr = normalize_pdf(result[key])
                        print(
                            f"[postprocess] {key}: cmaps={nr.changed_cmaps} "
                            f"mappings={nr.replaced_mappings} warnings={len(nr.warnings)}",
                            flush=True,
                        )
                    except Exception as e:  # noqa: BLE001 - 后处理失败不影响主产物
                        print(f"[postprocess] {key} failed: {type(e).__name__}: {e}", flush=True)
        return result


class MockTranslator:
    """本地链路测试引擎：不加载重型模型，逐页模拟进度并生成真实可打开的演示 PDF。

    用途：在本机（内存不足以加载 onnx）端到端验证 上传→队列→进度→下载 全链路。
    产物带 "[LOCAL TEST - MOCK]" 标注，明确不是真译文。上服务器改用 HybridTranslator。
    """

    def __init__(self, workdir: str | Path | None = None, page_seconds: float = 0.6):
        self.workdir = Path(workdir) if workdir else Path(tempfile.gettempdir()) / "pdf-translate-service"
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.page_seconds = page_seconds

    def translate(
        self,
        src: Path,
        out_dir: Path,
        job: TranslateJob | None = None,
        on_progress: Callable[[int, int], None] | None = None,
    ) -> dict[str, str]:
        import csv
        import time

        import pymupdf

        doc = pymupdf.open(src)
        total = doc.page_count
        if job is not None:
            job.total = total
        if on_progress:
            on_progress(0, total)

        def stamped(kind: str, text: str) -> str:
            d = pymupdf.open(src)
            for page in d:
                page.insert_text((36, 30), text, fontsize=10, color=(0.8, 0.1, 0.1))
            path = out_dir / f"{src.stem}.zh-CN.{kind}.pdf"
            d.save(path)
            d.close()
            return str(path)

        # 逐页推进度（真实 API 轮询行为，只是翻译动作被模拟）
        for i in range(total):
            time.sleep(self.page_seconds)
            if on_progress:
                on_progress(i + 1, total)
        doc.close()

        out_dir.mkdir(parents=True, exist_ok=True)
        mono = stamped("mono", "[LOCAL TEST - MOCK TRANSLATION] formulas and layout preserved")
        dual = stamped("dual", "[LOCAL TEST - MOCK DUAL] bilingual comparison")
        glossary = out_dir / f"{src.stem}.zh-CN.glossary.csv"
        with glossary.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["英文术语", "中文译法"])
            w.writerow(["CPG", "代码属性图"])
            w.writerow(["AST", "抽象语法树"])
        return {"mono": mono, "dual": dual, "glossary": str(glossary)}


class Servicer:
    """单线程池翻译任务调度器：串行执行，避免并发加载 onnx 模型导致 OOM。"""

    def __init__(self, translator: HybridTranslator, max_workers: int = 1):
        self.translator = translator
        self.jobs: dict[str, TranslateJob] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="translate")
        self._futures: dict[str, object] = {}

    def submit(self, src: Path, lang_in: str = "en", lang_out: str = "zh-CN") -> str:
        import time

        job_id = uuid.uuid4().hex[:16]
        job = TranslateJob(
            id=job_id,
            src_path=src,
            lang_in=lang_in,
            lang_out=lang_out,
            status=QUEUED,
            created_at=time.time(),
        )
        with self._lock:
            self.jobs[job_id] = job
            queued = sum(1 for j in self.jobs.values() if j.status == QUEUED)
        job.progress = 0
        fut = self._pool.submit(self._run, job)
        with self._lock:
            self._futures[job_id] = fut
        return job_id

    def _run(self, job: TranslateJob):
        import time

        with self._lock:
            job.status = RUNNING
        out_dir = self.translator.workdir / job.id

        def _progress(n: int, total: int):
            with self._lock:
                job.progress = n
                if total:
                    job.total = total

        try:
            result = self.translator.translate(job.src_path, out_dir, job=job, on_progress=_progress)
            with self._lock:
                job.outputs = result
                job.status = DONE
                job.progress = job.total or 100
                job.finished_at = time.time()
        except Exception as e:  # noqa: BLE001 - 后台任务必须捕获一切
            with self._lock:
                job.status = FAILED
                job.error = f"{type(e).__name__}: {e}"
                job.finished_at = time.time()

    def status(self, job_id: str) -> TranslateJob | None:
        with self._lock:
            job = self.jobs.get(job_id)
            if not job:
                return None
            # 返回快照，避免外部改动内部状态
            import copy

            return copy.copy(job)

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            job = self.jobs.get(job_id)
            fut = self._futures.get(job_id)
            if not job or job.status in (DONE, FAILED, CANCELLED):
                return False
            if fut:
                fut.cancel()
            job.status = CANCELLED
            return True
