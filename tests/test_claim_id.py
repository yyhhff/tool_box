# -*- coding: utf-8 -*-
"""scripts/claim_id.py 的单元测试与并发自测集成（TASK-0096）。

运行（仓库根下）::

    python -m unittest tests.test_claim_id -v
    python -m unittest discover -s tests -t . -v

覆盖：正常领号（+1 且写回）、行尾风格保持、锁竞争重试、锁竞争超时、
陈旧锁清除（伪造 61s+ 前的锁）、损坏计数器（非数字/空/缺失/负数）、
tmp+replace 原子写、异常路径锁释放、锁元数据写入与释放校验、
CLI 基本领号 / 损坏计数器退出码 1 / 锁超时快速失败 / --test-concurrent 8。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT = SCRIPTS_DIR / "claim_id.py"

sys.path.insert(0, str(SCRIPTS_DIR))

import claim_id  # noqa: E402  （sys.path 注入后导入）
from claim_id import ClaimIDError  # noqa: E402

CLI_TIMEOUT = 120  # 单个 CLI 子进程超时（秒），并发自测 8 进程约数秒


class ClaimIDTestBase(unittest.TestCase):
    """每个用例一个沙箱仓库：repo/tasks/next_id.txt，互不污染真实计数器。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="claim_id_test_")
        self.repo = Path(self._tmp.name)
        (self.repo / "tasks").mkdir()
        self.counter = self.repo / "tasks" / "next_id.txt"
        self.lock = self.repo / "tasks" / ".claim_id.lock"
        self.seed = 41
        self.counter.write_text(str(self.seed), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def hold_lock(self):
        """模拟一个活着的锁持有者（新鲜 mtime + 合法元数据）。"""
        token = {"pid": os.getpid() + 1, "task_file": "test-holder", "timestamp": time.time()}
        self.lock.write_text(json.dumps(token, ensure_ascii=False), encoding="utf-8")
        return token

    def counter_text(self) -> str:
        return self.counter.read_text(encoding="utf-8")


class TestClaimIdCore(ClaimIDTestBase):
    """核心领号路径（库层 API）。"""

    def test_normal_claim_increments_and_persists(self):
        claimed = claim_id.claim_id(repo_root=self.repo, task_file="unit-normal")
        self.assertEqual(claimed, self.seed + 1)
        self.assertEqual(self.counter_text(), str(self.seed + 1))
        self.assertFalse(self.lock.exists(), "成功领号后锁文件必须被释放")

    def test_write_back_preserves_trailing_newline_style(self):
        self.counter.write_text(str(self.seed) + "\n", encoding="utf-8")
        claim_id.claim_id(repo_root=self.repo)
        self.assertEqual(self.counter_text(), str(self.seed + 1) + "\n")

        self.counter.write_text(str(self.seed + 1), encoding="utf-8")  # 无行尾换行（真实仓库现状）
        claim_id.claim_id(repo_root=self.repo)
        self.assertEqual(self.counter_text(), str(self.seed + 2))

    def test_lock_contention_retries_then_succeeds(self):
        """他人持锁 0.3s 内释放 → 领号经重试后成功。"""
        self.hold_lock()
        releaser = threading.Timer(0.3, lambda: self.lock.unlink())
        releaser.start()
        try:
            claimed = claim_id.claim_id(repo_root=self.repo, task_file="contention")
        finally:
            releaser.join()
        self.assertEqual(claimed, self.seed + 1)
        self.assertFalse(self.lock.exists())

    def test_lock_timeout_raises_but_keeps_foreign_lock(self):
        """重试次数压到 2 次：他人始终持锁 → ClaimIDError，且不误删他人锁。"""
        self.hold_lock()
        with mock.patch.object(claim_id, "MAX_RETRIES", 2), \
                mock.patch.object(claim_id, "POLL_INTERVAL", 0.02):
            with self.assertRaises(ClaimIDError):
                claim_id.claim_id(repo_root=self.repo)
        self.assertTrue(self.lock.exists(), "超时失败不得删除持有者的锁")

    def test_stale_lock_cleared_with_warning(self):
        """伪造 61s+ 前的锁文件 → 视为崩溃遗留：警告、清除、领号成功。"""
        self.hold_lock()
        old = time.time() - claim_id.STALE_SECONDS - 5
        os.utime(self.lock, (old, old))
        captured = io.StringIO()
        with contextlib.redirect_stderr(captured):
            claimed = claim_id.claim_id(repo_root=self.repo)
        self.assertEqual(claimed, self.seed + 1)
        self.assertIn("陈旧", captured.getvalue())
        self.assertFalse(self.lock.exists())

    def test_corrupted_counter_raises(self):
        """非数字 / 空白 / 缺失的计数器 → ClaimIDError。"""
        for bad in ("abc", "", "  \r\n", "12x34"):
            with self.subTest(bad=bad):
                self.counter.write_text(bad, encoding="utf-8")
                with self.assertRaises(ClaimIDError):
                    claim_id.claim_id(repo_root=self.repo)
        self.counter.unlink()
        with self.assertRaises(ClaimIDError):
            claim_id.claim_id(repo_root=self.repo)

    def test_negative_counter_raises(self):
        self.counter.write_text("-5", encoding="utf-8")
        with self.assertRaises(ClaimIDError):
            claim_id.claim_id(repo_root=self.repo)

    def test_lock_released_on_failure_paths(self):
        """领号失败（计数器损坏）后锁文件也不得残留。"""
        self.counter.write_text("abc", encoding="utf-8")
        with self.assertRaises(ClaimIDError):
            claim_id.claim_id(repo_root=self.repo)
        self.assertFalse(self.lock.exists(), "异常路径也必须释放锁")

    def test_atomic_write_uses_tmp_then_replace(self):
        """写回必须走 tmp 文件 + os.replace，且 tmp 不残留。"""
        tmp_path = self.counter.with_name(claim_id.COUNTER_NAME + ".tmp")
        with mock.patch("os.replace", side_effect=os.replace) as fake_replace:
            claim_id.claim_id(repo_root=self.repo)
        fake_replace.assert_called_once_with(tmp_path, self.counter)
        self.assertFalse(tmp_path.exists(), "替换成功后 tmp 文件不得残留")
        self.assertEqual(self.counter_text(), str(self.seed + 1))


class TestLockProtocol(ClaimIDTestBase):
    """锁元数据写入与释放校验（防误删接管者锁）。"""

    def test_acquire_writes_metadata_and_release_removes(self):
        token = claim_id._acquire_lock(self.lock, task_file="TASK-0096-demo")
        self.assertTrue(self.lock.exists())
        data = json.loads(self.lock.read_text(encoding="utf-8"))
        self.assertEqual(data["pid"], os.getpid())
        self.assertEqual(data["task_file"], "TASK-0096-demo")
        self.assertIn("timestamp", data)
        claim_id._release_lock(self.lock, token)
        self.assertFalse(self.lock.exists())

    def test_release_refuses_foreign_lock(self):
        """锁内 pid 不是自己 → 不删除（防旧持有者苏醒误删新锁）。"""
        foreign = {"pid": os.getpid() + 987654, "task_file": "other", "timestamp": time.time()}
        self.lock.write_text(json.dumps(foreign), encoding="utf-8")
        own_token = {"pid": os.getpid(), "task_file": "me", "timestamp": time.time()}
        captured = io.StringIO()
        with contextlib.redirect_stderr(captured):
            claim_id._release_lock(self.lock, own_token)
        self.assertTrue(self.lock.exists(), "不得删除他人锁")
        self.assertIn("接管", captured.getvalue())

        claim_id._release_lock(self.lock, foreign)  # pid 匹配 → 正常释放
        self.assertFalse(self.lock.exists())


class TestCli(ClaimIDTestBase):
    """CLI 子进程级测试（含并发自测集成）。"""

    def run_cli(self, *args, env_extra=None):
        env = os.environ.copy()
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=CLI_TIMEOUT,
            cwd=str(REPO_ROOT),
        )

    def test_cli_claims_once(self):
        proc = self.run_cli("--repo", str(self.repo), "--task-file", "cli-basic")
        self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr}")
        self.assertEqual(int(proc.stdout.strip()), self.seed + 1)
        self.assertEqual(self.counter_text(), str(self.seed + 1))
        self.assertFalse(self.lock.exists())

    def test_cli_corrupted_counter_exits_1(self):
        self.counter.write_text("abc", encoding="utf-8")
        proc = self.run_cli("--repo", str(self.repo))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("领号失败", proc.stderr)

    def test_cli_lock_timeout_exits_1_fast(self):
        """锁被长期持有 → 中文提示 + 退出码 1（用环境变量压缩重试窗口避免慢测）。"""
        self.hold_lock()
        t0 = time.time()
        proc = self.run_cli(
            "--repo", str(self.repo),
            env_extra={"CLAIM_ID_MAX_RETRIES": "3", "CLAIM_ID_POLL_INTERVAL": "0.05"},
        )
        elapsed = time.time() - t0
        self.assertEqual(proc.returncode, 1)
        self.assertIn("领号失败", proc.stderr)
        self.assertLess(elapsed, 10, f"锁超时应快速失败，实际 {elapsed:.1f}s")

    def test_cli_concurrent_8_workers_no_duplicate(self):
        """并发自测集成：8 进程同时领号 → 全部成功、编号连续不重不漏。"""
        start = 100
        self.counter.write_text(str(start), encoding="utf-8")
        proc = self.run_cli("--repo", str(self.repo), "--test-concurrent", "8")
        self.assertEqual(proc.returncode, 0, f"stdout={proc.stdout}\nstderr={proc.stderr}")
        self.assertIn("全部成功", proc.stdout)
        ids = [int(m) for m in re.findall(r"worker pid=\d+ -> 编号 (\d+)", proc.stdout)]
        self.assertEqual(len(ids), 8, f"应有 8 个领号结果：{proc.stdout}")
        self.assertEqual(len(set(ids)), 8, f"编号不得重复：{ids}")
        self.assertEqual(sorted(ids), list(range(start + 1, start + 9)), f"编号应连续：{ids}")
        self.assertEqual(self.counter_text(), str(start + 8))
        self.assertFalse(self.lock.exists(), "并发自测结束后锁必须释放")


if __name__ == "__main__":
    unittest.main()
