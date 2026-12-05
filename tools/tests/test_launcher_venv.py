# -*- coding: utf-8 -*-
"""启动脚本环境约定测试（只读文本，不启动任何服务、不接触凭据）。

锁定 TASK-0105 的约定：被 PATH 污染的裸 python/pip 不得出现在启动脚本中。
xianyu-bot 两个 bat 用各自的绝对 venv，不在本测试约束范围内。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# (相对路径, 是否必须引用 toolbox-venv)
TARGETS = [
    ("tools/workbuddy-multi-account/start.bat", True),
    ("tools/game-video-kit/start_serve.bat", True),
    ("tools/annual_report_reader/start.bat", True),
    ("tools/check_env.bat", True),
    ("tools/xianyu-bot/start.bat", False),
    ("tools/xianyu-bot/start_webui.bat", False),
]


def _effective_lines(text):
    """去掉 rem/:: 注释行与空行，返回真正会执行的命令行。"""
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or re.match(r"^(rem\b|::)", line, re.IGNORECASE):
            continue
        out.append(line)
    return out


class TestLauncherVenv(unittest.TestCase):
    def test_target_scripts_exist(self):
        for rel, _ in TARGETS:
            with self.subTest(script=rel):
                self.assertTrue((ROOT / rel).is_file(), f"missing {rel}")

    def test_no_bare_python_or_pip(self):
        # command position only: *anywhere* would match ".py" file arguments
        bare = re.compile(
            r"^(?:python|python3|pip|pip3|py)\s+", re.IGNORECASE
        )
        for rel, _ in TARGETS:
            if rel.endswith("check_env.bat"):
                continue  # self-check script prints commands in echo strings
            with self.subTest(script=rel):
                text = (ROOT / rel).read_text(encoding="utf-8-sig")
                for line in _effective_lines(text):
                    if line.lower().startswith("echo "):
                        continue  # echo text is not executed
                    # "-m pip" is a module argument to the venv python, not a bare command
                    normalized = re.sub(r"-m\s+pip\b", "-m __pip_module__", line, flags=re.I)
                    self.assertIsNone(
                        bare.search(normalized),
                        f"{rel} still uses bare python/pip: {line!r}",
                    )

    def test_toolbox_venv_referenced(self):
        for rel, required in TARGETS:
            if not required:
                continue
            with self.subTest(script=rel):
                text = (ROOT / rel).read_text(encoding="utf-8-sig")
                self.assertIn(
                    "toolbox-venv\\Scripts\\python.exe",
                    text.replace("/", "\\"),
                    f"{rel} does not reference project venv",
                )

    def test_workbuddy_start_keeps_original_contract(self):
        text = (ROOT / "tools/workbuddy-multi-account/start.bat").read_text(
            encoding="utf-8-sig"
        )
        self.assertIn("cleanup_old_service.ps1", text)
        self.assertIn("port.json", text)
        self.assertIn("server.py", text)
        self.assertIn("-m pip install -r", text)
        self.assertNotIn("where python", text)

    def test_game_video_kit_serve_contract(self):
        text = (ROOT / "tools/game-video-kit/start_serve.bat").read_text(
            encoding="utf-8-sig"
        )
        self.assertIn('"tools\\game-video-kit\\main.py" serve', text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
