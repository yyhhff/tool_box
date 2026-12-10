"""手机上传服务：手机浏览器一键传录屏，电脑自动跑全流水线。

用法：python tools/game-video-kit/main.py serve [--port 8310]
前提：手机与电脑连同一 WiFi；启动后手机浏览器打开打印出的地址。

零新依赖（纯标准库 http.server）。安全边界：仅局域网、上传只收
音视频扩展名、文件下载仅限本工具 output 目录内（防路径穿越）。
"""

import json
import re
import socket
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from common import INPUT_DIR, OUTPUT_DIR, load_topics, safe_name
from pipeline import run_pipeline

UPLOAD_DIR = INPUT_DIR / "uploads"
ALLOWED_EXT = {".mp4", ".mov", ".mkv", ".flv", ".ts", ".webm", ".m4v", ".mp3", ".m4a", ".wav", ".aac", ".flac"}
CHUNK = 1024 * 1024  # 1MB 分块写盘，大文件不占内存

_jobs = {}  # job_id -> {state: running/done/error, result, error}
_lock = threading.Lock()

# 输出产物 → 可点击下载路径（/out/<topic>/<文件名>）用的白名单扩展名
SERVEABLE_EXT = {".md", ".srt", ".vtt", ".json", ".txt"}


def _local_ip():
    """取本机局域网 IP（连外部地址不实际发包，仅让内核选路由）。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def _worker(job_id, topic, video_path):
    try:
        result = run_pipeline(topic, video_path)
        with _lock:
            _jobs[job_id].update(state="done", result=result)
    except Exception as e:
        with _lock:
            _jobs[job_id].update(state="error", error=f"{type(e).__name__}: {e}")


def _render_page():
    topics = load_topics()
    groups = {}
    for t in topics:
        groups.setdefault(t["game"], []).append(t)
    options = ['<option value="">（可选：关联选题，出标题/发布清单）</option>']
    for game, ts in groups.items():
        opts = "".join(
            f'<option value="{t["id"]}">{t["id"]}｜{t["title"][:18]}</option>' for t in ts
        )
        options.append(f'<optgroup label="{game}">{opts}</optgroup>')
    html = PAGE.replace("<!--TOPICS-->", "".join(options))
    return html.encode("utf-8")


PAGE = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>游戏视频流水线</title>
<style>
  body{font-family:system-ui,-apple-system,sans-serif;max-width:640px;margin:0 auto;padding:24px 16px;background:#f6f7f9;color:#1a1a1a}
  h1{font-size:20px;margin:0 0 4px}
  .sub{color:#666;font-size:13px;margin-bottom:20px}
  select,input[type=file]{width:100%;padding:12px;margin:8px 0;border:1px solid #d9dce1;border-radius:10px;font-size:15px;box-sizing:border-box;background:#fff}
  button{width:100%;padding:14px;border:0;border-radius:10px;background:#ff4d6d;color:#fff;font-size:16px;font-weight:600}
  button:disabled{background:#c9cdd4}
  #bar{height:8px;border-radius:4px;background:#e6e8eb;margin:16px 0 4px;overflow:hidden;display:none}
  #bar div{height:100%;width:0;background:#ff4d6d;transition:width .2s}
  #status{font-size:14px;color:#555;margin-bottom:12px}
  .card{background:#fff;border:1px solid #e6e8eb;border-radius:12px;padding:14px;margin:10px 0}
  .card h3{margin:0 0 8px;font-size:15px}
  table{width:100%;border-collapse:collapse;font-size:13px}
  td,th{padding:5px 4px;border-bottom:1px solid #f0f1f3;text-align:left;vertical-align:top}
  .tag{display:inline-block;background:#fff0f3;color:#d6336c;border-radius:6px;padding:1px 7px;margin:2px 3px 0 0;font-size:12px}
  a{color:#0d6efd;text-decoration:none}
  .err{color:#c92a2a}
  ul{padding-left:18px;margin:6px 0}
  li{margin:3px 0;font-size:13px}
</style>
</head>
<body>
<h1>🎮 游戏视频流水线</h1>
<div class="sub">手机选录屏上传 → 电脑自动出字幕、高光切片、双平台标题和发布清单</div>

<select id="topic"><!--TOPICS--></select>
<input type="file" id="file" accept="video/*,audio/*">
<button id="btn" onclick="upload()">上传并处理</button>
<div id="bar"><div></div></div>
<div id="status"></div>
<div id="result"></div>

<script>
const $ = id => document.getElementById(id);

function upload() {
  const file = $("file").files[0];
  if (!file) { $("status").textContent = "先选一个视频文件"; return; }
  const topic = $("topic").value;
  $("btn").disabled = true; $("bar").style.display = "block";
  $("status").textContent = "上传中…"; $("result").innerHTML = "";

  const xhr = new XMLHttpRequest();
  xhr.open("POST", "/upload?topic=" + encodeURIComponent(topic) + "&name=" + encodeURIComponent(file.name));
  xhr.upload.onprogress = e => {
    if (e.lengthComputable) {
      const pct = Math.round(e.loaded / e.total * 100);
      $("bar").firstElementChild.style.width = pct + "%";
      $("status").textContent = "上传中 " + pct + "%";
    }
  };
  xhr.onload = () => {
    if (xhr.status !== 200) { fail("上传失败：" + xhr.responseText); return; }
    $("status").textContent = "已收到，电脑处理中（转写约 1-2 分钟）…";
    const job = JSON.parse(xhr.responseText).job;
    poll(job);
  };
  xhr.onerror = () => fail("网络中断，请确认与电脑在同一 WiFi");
  xhr.send(file);
}

async function poll(job) {
  try {
    const s = await (await fetch("/status/" + job)).json();
    if (s.state === "running") { setTimeout(() => poll(job), 3000); return; }
    if (s.state === "error") { fail(s.error); return; }
    render(s.result);
  } catch (e) { fail("查询状态失败：" + e); }
}

function fail(msg) {
  $("status").innerHTML = '<span class="err">' + msg + "</span>";
  $("btn").disabled = false;
}

function render(r) {
  $("status").textContent = "完成 ✔"; $("btn").disabled = false;
  let h = "";

  h += '<div class="card"><h3>高光切片</h3>';
  if (r.highlights && r.highlights.length) {
    h += "<table><tr><th>区间</th><th>理由</th></tr>";
    r.highlights.forEach(x => {
      h += "<tr><td>" + x.start.toFixed(1) + "s → " + x.end.toFixed(1) + "s<br>(" + x.duration.toFixed(0) + "s)</td><td>" + x.reason + "</td></tr>";
    });
    h += "</table>";
  } else { h += "未命中关键词，建议手动剪辑"; }
  h += "</div>";

  const t = r.titles;
  if (t) {
    h += '<div class="card"><h3>标题 · ' + (t._source || "") + '</h3>';
    [["douyin","抖音"],["bilibili","B站"]].forEach(([k,label]) => {
      if (!t[k]) return;
      h += "<b>" + label + "</b><ul>";
      t[k].titles.forEach(x => h += "<li>" + x + "</li>");
      h += "</ul>";
      (t[k].tags || []).forEach(g => h += '<span class="tag">' + g + "</span>");
      h += "<div style=\\"height:8px\\"></div>";
    });
    h += "</div>";
  }

  h += '<div class="card"><h3>产物文件（点击查看）</h3><ul>';
  Object.entries(r.outputs).forEach(([step, files]) => {
    Object.entries(files).forEach(([k, p]) => {
      const m = p.match(/[\\\\/][^\\\\/]+$/);
      const name = m ? m[0].slice(1) : p;
      const topicDir = r.outputDir.split(/[\\\\/]/).pop();
      const ext = name.slice(name.lastIndexOf(".")).toLowerCase();
      const url = SERVEABLE.has(ext) ? "/out/" + topicDir + "/" + name : null;
      h += "<li>" + step + "/" + k + "：" + (url ? '<a href="' + url + '">' + name + "</a>" : name) + "</li>";
    });
  });
  h += "</ul><div class='sub'>完整目录：" + r.outputDir + "</div></div>";

  $("result").innerHTML = h;
}

const SERVEABLE = new Set([".md",".srt",".vtt",".json",".txt"]);
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[serve] {self.address_string()} {fmt % args}")

    # ---------- GET ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/" or parsed.path == "/index.html":
            self._send(200, "text/html; charset=utf-8", _render_page())
            return
        m = re.fullmatch(r"/status/([A-Za-z0-9_-]+)", parsed.path)
        if m:
            with _lock:
                job = _jobs.get(m.group(1))
            if not job:
                self._send(404, "text/plain; charset=utf-8", "job 不存在")
                return
            self._send(200, "application/json; charset=utf-8", json.dumps(job, ensure_ascii=False).encode())
            return
        m = re.fullmatch(r"/out/([^/]+)/([^/]+)", unquote(parsed.path))
        if m:
            self._serve_output(m.group(1), m.group(2))
            return
        self._send(404, "text/plain; charset=utf-8", "not found")

    def _serve_output(self, topic, filename):
        """只放行 OUTPUT_DIR 内白名单扩展名的产物，防路径穿越。"""
        topic = safe_name(topic)
        filename = safe_name(filename)
        path = (OUTPUT_DIR / topic / filename).resolve()
        if not str(path).startswith(str(OUTPUT_DIR.resolve())):
            self._send(403, "text/plain; charset=utf-8", "forbidden")
            return
        if not path.exists() or path.suffix.lower() not in SERVEABLE_EXT:
            self._send(404, "text/plain; charset=utf-8", "not found")
            return
        ctype = "text/plain; charset=utf-8" if path.suffix in {".md", ".srt", ".vtt", ".txt"} else "application/json; charset=utf-8"
        self._send(200, ctype, path.read_bytes())

    # ---------- POST ----------
    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/upload":
            self._send(404, "text/plain; charset=utf-8", "not found")
            return

        qs = parse_qs(parsed.query)
        topic = (qs.get("topic") or [""])[0].strip()
        name = safe_name(unquote((qs.get("name") or ["video.mp4"])[0]))
        ext = Path(name).suffix.lower()
        if ext not in ALLOWED_EXT:
            self._send(400, "text/plain; charset=utf-8", f"不支持的文件类型：{ext}（仅音视频）")
            return

        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            self._send(400, "text/plain; charset=utf-8", "空文件")
            return

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        dest = UPLOAD_DIR / f"{uuid.uuid4().hex[:8]}_{name}"
        remaining = length
        with dest.open("wb") as f:
            while remaining > 0:
                chunk = self.rfile.read(min(CHUNK, remaining))
                if not chunk:
                    break
                f.write(chunk)
                remaining -= len(chunk)
        if remaining > 0:
            dest.unlink(missing_ok=True)
            self._send(400, "text/plain; charset=utf-8", "上传中断（连接提前关闭）")
            return

        job_id = uuid.uuid4().hex[:12]
        with _lock:
            _jobs[job_id] = {"state": "running", "topic": topic, "error": None, "result": None}
        threading.Thread(target=_worker, args=(job_id, topic or "UPLOAD", dest), daemon=True).start()
        self._send(200, "application/json; charset=utf-8", json.dumps({"job": job_id}).encode())

    # ---------- helpers ----------
    def _send(self, code, ctype, body):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(port=8310):
    ip = _local_ip()
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"手机上传服务已启动（同一 WiFi 下手机浏览器打开）：")
    print(f"  http://{ip}:{port}")
    print(f"  （本机测试 http://127.0.0.1:{port}，Ctrl+C 停止）")
    print(f"上传保存到：{UPLOAD_DIR}")
    print("注意：Windows 首次启动弹防火墙询问时选\"允许\"。")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
