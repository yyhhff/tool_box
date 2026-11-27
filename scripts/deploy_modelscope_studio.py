#!/usr/bin/env python3
"""创建并部署 ModelScope 国内站 Docker 创空间。

安全约束：
  - 只从环境变量 / Windows 用户级环境变量读取 ModelScope token。
  - 从不打印 token，不把 token 写入任何文件、git remote 或日志。
  - 推送时只在本次 git push 命令行中使用 token，并禁用 credential helper。
  - 所有输出都会把 token 替换为 ***。

用法：
  python scripts/deploy_modelscope_studio.py

可选环境变量：
  MODELSCOPE_API_TOKEN / MODELSCOPE_CN_TOKEN / MODELSCOPE_TOKEN / MS_TOKEN
  MODELSCOPE_ENDPOINT    默认 https://modelscope.cn
  STUDIO_REPO_NAME       默认 pdf-translate-service
  DEPLOY_DIR             默认 data/output/pdf-translate-modelscope-space
  FRONTEND_CONFIG        默认 data/output/pdf-translate-workbuddy-demo/config.js
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
API_BASE = os.getenv("MODELSCOPE_ENDPOINT", "https://modelscope.cn").rstrip("/") + "/openapi/v1"
REPO_NAME = os.getenv("STUDIO_REPO_NAME", "pdf-translate-service")
DEPLOY_DIR = Path(os.getenv("DEPLOY_DIR", ROOT / "data" / "output" / "pdf-translate-modelscope-space"))
FRONTEND_CONFIG = Path(os.getenv("FRONTEND_CONFIG", ROOT / "data" / "output" / "pdf-translate-workbuddy-demo" / "config.js"))
GIT_HOST = "www.modelscope.cn"

TOKEN_NAMES = (
    "MODELSCOPE_API_TOKEN",
    "MODELSCOPE_CN_TOKEN",
    "MODELSCOPE_TOKEN",
    "MS_TOKEN",
)


def redact(text: str, token: str | None) -> str:
    if token:
        text = text.replace(token, "***")
    return re.sub(r"oauth2:[^@]+@", "oauth2:***@", text)


def read_token() -> tuple[str, str]:
    """返回 (token, 来源名)。只检查存在性，不打印 token。"""
    for name in TOKEN_NAMES:
        value = os.getenv(name)
        if value:
            return value, f"process:{name}"

    if os.name == "nt":
        try:
            import winreg  # type: ignore

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                for name in TOKEN_NAMES:
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                    except FileNotFoundError:
                        continue
                    if value:
                        os.environ[name] = str(value)
                        return str(value), f"user:{name}"
        except Exception:
            pass

    raise SystemExit(
        "未找到 ModelScope token。请在 PowerShell 执行：\n"
        '  [Environment]::SetEnvironmentVariable("MODELSCOPE_API_TOKEN", "ms-xxx", "User")\n'
        "然后重新运行本脚本。token 不会被打印。"
    )


def api(method: str, path: str, token: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    url = API_BASE + path
    data = None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(redact(f"API {method} {path} 失败 HTTP {exc.code}: {body}", token))

    try:
        result = json.loads(body)
    except json.JSONDecodeError:
        raise SystemExit(redact(f"API {method} {path} 返回非 JSON: {body[:500]}", token))

    if result.get("success") is False:
        raise SystemExit(redact(f"API {method} {path} 业务失败: {result}", token))
    return result


def resolve_owner(token: str) -> str:
    result = api("GET", "/users/me", token)
    data = result.get("data")
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        for key in ("username", "name", "login", "user_name", "userId"):
            if data.get(key):
                return str(data[key])
    raise SystemExit("无法从 /users/me 解析用户名，请检查 token 权限。")


def ensure_studio(owner: str, token: str) -> bool:
    """返回 True 表示新建，False 表示已存在。"""
    try:
        api("GET", f"/studios/{owner}/{REPO_NAME}", token)
        return False
    except SystemExit as exc:
        if "HTTP 404" not in str(exc):
            raise

    payload = {
        "owner": owner,
        "repo_name": REPO_NAME,
        "display_name": "PDF 论文翻译服务",
        "description": "英译中 PDF 论文翻译：保留公式与版式，禁译技术术语，输出 mono/dual PDF 和术语表。",
        "visibility": "protected",
        "license": "apache-2.0",
        "sdk_type": "docker",
        "hardware": "platform/2v-cpu-8g-mem",
    }
    api("POST", "/studios", token, payload)
    return True


def sync_secrets(owner: str, token: str) -> None:
    desired = {
        "ENGINE_MODE": "real",
        "API_KEY": "pdf-translate-demo-key",
        "ALLOWED_ORIGINS": "*",
        "MAX_FILE_MB": "20",
        "ORDER_LIMIT": "5",
    }
    listed = api("GET", f"/studios/{owner}/{REPO_NAME}/secrets", token)
    existing: set[str] = set()
    data = listed.get("data")
    if isinstance(data, dict):
        for item in data.get("secrets") or data.get("items") or []:
            if isinstance(item, dict) and item.get("key"):
                existing.add(str(item["key"]))

    for key, value in desired.items():
        payload = {"key": key, "value": value, "description": "PDF 翻译服务运行配置"}
        if key in existing:
            api("PUT", f"/studios/{owner}/{REPO_NAME}/secrets", token, payload)
        else:
            api("POST", f"/studios/{owner}/{REPO_NAME}/secrets", token, payload)


def git_push(owner: str, token: str) -> None:
    if not (DEPLOY_DIR / "Dockerfile").exists():
        raise SystemExit(f"部署目录不完整，缺少 Dockerfile: {DEPLOY_DIR}")

    def run(args: list[str]) -> None:
        proc = subprocess.run(args, cwd=str(DEPLOY_DIR), capture_output=True, text=True)
        out = redact((proc.stdout or "") + (proc.stderr or ""), token)
        if proc.returncode != 0:
            raise SystemExit(f"Git 命令失败: {' '.join(args[:3])}\n{out[-3000:]}")
        if out.strip():
            print(out.strip()[-2000:])

    run(["git", "init", "-b", "master"])
    run(["git", "config", "user.name", "workbuddy-deploy"])
    run(["git", "config", "user.email", "deploy@localhost"])

    remote = f"https://oauth2:{token}@{GIT_HOST}/studios/{owner}/{REPO_NAME}.git"
    safe_remote = redact(remote, token)

    # 创空间 master 是受保护分支，禁止 force push。
    # 先拉取远程历史并 reset --soft 到它，让本地工作树成为"基于远程的新提交"，
    # 再普通 push（fast-forward），避免 non-fast-forward 拒绝。
    fetch = subprocess.run(
        ["git", "-c", "credential.helper=", "fetch", remote, "master"],
        cwd=str(DEPLOY_DIR), capture_output=True, text=True,
    )
    if fetch.returncode == 0:
        reset = subprocess.run(
            ["git", "reset", "--soft", "FETCH_HEAD"],
            cwd=str(DEPLOY_DIR), capture_output=True, text=True,
        )
        if reset.returncode != 0:
            raise SystemExit(f"Git reset 失败: {(reset.stderr or '')[-2000:]}")
        print(f"已基于远程 master 建立提交基线: {safe_remote}")
    else:
        # 远程还没有 master（首次部署），直接提交后普通推送即可
        print("远程暂无 master，按首次部署处理")

    run(["git", "add", "-A"])
    commit = subprocess.run(
        ["git", "commit", "-m", "deploy pdf translate service", "--allow-empty"],
        cwd=str(DEPLOY_DIR),
        capture_output=True,
        text=True,
    )
    if commit.returncode != 0:
        msg = redact((commit.stdout or "") + (commit.stderr or ""), token)
        if "nothing to commit" not in msg:
            raise SystemExit(f"Git commit 失败:\n{msg[-2000:]}")

    run(["git", "-c", "credential.helper=", "push", remote, "HEAD:master"])


def update_frontend(owner: str) -> str:
    host_url = f"https://{owner.lower()}-{REPO_NAME.lower()}.ms.show"
    studio_url = f"https://modelscope.cn/studios/{owner}/{REPO_NAME}"
    if FRONTEND_CONFIG.exists():
        text = FRONTEND_CONFIG.read_text(encoding="utf-8")
        text = text.replace(
            "连接 Hugging Face Space 免费翻译后端",
            "连接 ModelScope 国内站 Docker 创空间翻译后端",
        )
        text = text.replace("https://modelscope.cn/studios/REPLACE_OWNER/REPLACE_REPO", host_url)
        FRONTEND_CONFIG.write_text(text, encoding="utf-8")
        print(f"前端 API 地址已写入: {FRONTEND_CONFIG}")
    else:
        print(f"警告: 未找到前端配置文件 {FRONTEND_CONFIG}，请手动设置 API_BASE={host_url}")

    result_path = ROOT / "data" / "output" / "pdf-translate-modelscope-deploy-result.json"
    result_path.write_text(
        json.dumps(
            {
                "owner": owner,
                "repo_name": REPO_NAME,
                "host_url": host_url,
                "studio_url": studio_url,
                "api_health": host_url + "/api/health",
                "hardware": "platform/2v-cpu-8g-mem",
                "sdk_type": "docker",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"部署结果已写入: {result_path}")
    return host_url


def wait_health(host_url: str, owner: str) -> bool:
    # ModelScope 创空间: ms.show 域名常拒绝 SDK Token(403)；
    # API-Inference 专用域名在重新构建期间会短暂 404。两者都试，任一 200 即通过。
    # 构建可能要数分钟，健康检查失败不阻断部署（代码已推送即成功）。
    api_host = f"https://studio-{owner.lower()}-{REPO_NAME.lower()}.api-inference.modelscope.net"
    urls = [
        api_host.rstrip("/") + "/api/health",
        host_url.rstrip("/") + "/api/health",
    ]
    for attempt in range(12):  # 最多约 2 分钟，避免脚本长时间卡住
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    body = resp.read().decode("utf-8", errors="replace")
                if resp.status == 200:
                    print(f"健康检查通过: {url}")
                    return True
            except Exception:
                pass
        if attempt < 11:
            time.sleep(10)
    print("健康检查暂未通过（创空间可能仍在构建）。代码已推送成功，请稍后到创空间页面确认。")
    return False


if __name__ == "__main__":
    token, source = read_token()
    print(f"已读取 ModelScope token（来源: {source}，值已隐藏）")

    owner = resolve_owner(token)
    print(f"创空间 owner: {owner}")

    created = ensure_studio(owner, token)
    print("创空间已创建" if created else "创空间已存在，复用")

    sync_secrets(owner, token)
    print("运行配置已同步")

    git_push(owner, token)
    print("后端代码已推送")

    api("POST", f"/studios/{owner}/{REPO_NAME}/deploy", token)
    print("已触发部署")

    host_url = update_frontend(owner)
    wait_health(host_url, owner)
    print(f"创空间页面: https://modelscope.cn/studios/{owner}/{REPO_NAME}")
    print(f"独立域名: {host_url}")
