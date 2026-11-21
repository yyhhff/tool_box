#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tool_box 任务编号原子领号工具（TASK-0096）。

背景：AGENTS.md 第 4 步的领号动作是「读 tasks/next_id.txt → +1 写回」，非原子。
并行会话同时领号时各自读到同一当前值，写回互相覆盖，产生重号
（已实证 0051/0052/0056/0070 四次）。本工具用互斥锁把「读-改-写」变成临界区，
所有会话都通过它领号即可根治。

用法
----
CLI（agent 领号标准姿势；stdout 只输出一个数字，可直接 ``$(...)`` 取用）::

    python scripts/claim_id.py                            # 仓库根 = scripts/ 的上级目录
    python scripts/claim_id.py --task-file TASK-XXXX-xxx  # 用途写入锁元数据，便于排查
    python scripts/claim_id.py --repo <path>              # 指定仓库根（自测用沙箱）

并发自测（验收核心；建议对沙箱仓库跑，避免消耗真实编号）::

    python scripts/claim_id.py --repo <沙箱> --test-concurrent 8

API::

    from claim_id import claim_id, ClaimIDError
    new_id = claim_id(repo_root=None, task_file=None)  # 失败抛 ClaimIDError

锁协议
------
1. 加锁：``os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)`` 独占创建
   ``tasks/.claim_id.lock``——O_EXCL「存在即失败」由操作系统保证原子，并行进程
   只有一个创建成功；成功后立即写入 JSON 元数据 ``{"pid", "task_file", "timestamp"}``
   并关闭句柄（持有窗口仅为毫秒级读-改-写）。
2. 竞争：创建失败（FileExistsError）每 100ms 重试一次，共 50 次（约 5s），
   仍失败 → 库层抛 ClaimIDError / CLI stderr 中文提示并退出码 1，调用方稍后重试。
3. 陈旧锁恢复：锁文件 mtime 距今超过 60s → 判定为上次崩溃遗留（正常持有仅毫秒级），
   stderr 警告后强制清除并立即重试一次。
4. 释放：finally 中删除锁文件（异常路径同样释放）；删除前校验锁内 pid 是否仍是
   自己，防止「等待超时被接管后苏醒的旧持有者」误删新持有者的锁。
5. 领号（临界区内）：读 tasks/next_id.txt → int 解析（容忍 BOM/首尾空白）→ +1 →
   写 ``next_id.txt.tmp`` 后 ``os.replace`` 原子替换（Windows 原子语义），行尾风格
   保持与原文件一致（当前无换行尾）。tmp 用固定名：临界区内单写者（TASK-0045
   的第三方写者冲突场景在此不存在），崩溃残留会被下次领号覆盖，git 忽略于 *.tmp。

环境变量（可选，测试/运维调参用）
--------------------------------
- CLAIM_ID_MAX_RETRIES     锁竞争最大重试次数（默认 50）
- CLAIM_ID_POLL_INTERVAL   锁竞争重试间隔秒（默认 0.1）
- CLAIM_ID_STALE_SECONDS   陈旧锁判定阈值秒（默认 60）

零第三方依赖（Python 3.11 标准库），Windows / Git Bash 环境验证。
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import queue
import sys
import time
from pathlib import Path

# 仓库根默认 = scripts/ 的上级目录（本脚本所在位置推导，随仓库移动仍正确）
DEFAULT_REPO = Path(__file__).resolve().parents[1]

LOCK_NAME = ".claim_id.lock"
COUNTER_NAME = "next_id.txt"

MAX_RETRIES = int(os.environ.get("CLAIM_ID_MAX_RETRIES", "50"))
POLL_INTERVAL = float(os.environ.get("CLAIM_ID_POLL_INTERVAL", "0.1"))
STALE_SECONDS = float(os.environ.get("CLAIM_ID_STALE_SECONDS", "60"))

CONCURRENCY_BARRIER_TIMEOUT = 15.0  # 并发自测 worker 等待齐步的超时（秒）
CONCURRENCY_QUEUE_TIMEOUT = 120.0   # 并发自测主进程收单个结果的超时（秒）
CONCURRENCY_JOIN_TIMEOUT = 60.0     # 并发自测单 worker join 超时（秒）

TMP_REPLACE_RETRIES = 3             # os.replace 遇瞬时占用（如杀毒扫描）的重试次数
TMP_REPLACE_RETRY_INTERVAL = 0.05


class ClaimIDError(RuntimeError):
    """领号失败（锁超时 / 计数器损坏 / 写回失败等），message 为中文可读原因。"""


def _warn(msg: str) -> None:
    print(f"[claim_id] 警告：{msg}", file=sys.stderr)


def _resolve_repo(repo_root) -> Path:
    if repo_root is None:
        return DEFAULT_REPO
    return Path(repo_root).expanduser().resolve()


def _read_lock_metadata(lock_path: Path) -> str:
    """尽力读取锁元数据原文（用于错误信息），失败不抛错。"""
    try:
        return lock_path.read_text(encoding="utf-8")[:200]
    except OSError:
        return "不可读"


def _maybe_clear_stale(lock_path: Path) -> bool:
    """锁文件 mtime 超过陈旧阈值则强制清除并返回 True（崩溃遗留恢复）。"""
    try:
        age = time.time() - os.path.getmtime(lock_path)
    except OSError:
        return False  # 锁刚消失（被持有者释放或他人清除），按正常竞争处理
    if age <= STALE_SECONDS:
        return False
    _warn(
        f"发现陈旧锁 {lock_path}（距今 {age:.0f}s，超过 {STALE_SECONDS:.0f}s 阈值），"
        "视为上次崩溃遗留，强制清除后重试"
    )
    try:
        os.unlink(lock_path)
    except OSError:
        pass  # 被其他进程抢先清除，属正常竞争
    return True


def _acquire_lock(lock_path: Path, task_file=None) -> dict:
    """独占创建锁文件（O_EXCL 原子语义），成功返回本进程的锁令牌。

    竞争时按 POLL_INTERVAL 重试 MAX_RETRIES 次；期间发现陈旧锁（超过
    STALE_SECONDS）强制清除并立即重试。超时抛 ClaimIDError。
    """
    token = {
        "pid": os.getpid(),
        "task_file": task_file or "",
        "timestamp": time.time(),
    }
    for _attempt in range(MAX_RETRIES):
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _maybe_clear_stale(lock_path):
                continue  # 清除陈旧锁后立即重试一次（不睡眠）
            time.sleep(POLL_INTERVAL)
            continue
        except OSError as e:
            raise ClaimIDError(f"锁文件创建失败：{lock_path}（{e}）") from e
        try:
            os.write(fd, json.dumps(token, ensure_ascii=False).encode("utf-8"))
        finally:
            os.close(fd)
        return token
    waited = MAX_RETRIES * POLL_INTERVAL
    raise ClaimIDError(
        f"领号失败：锁 {lock_path.name} 被其他会话持有，重试 {MAX_RETRIES} 次"
        f"（约 {waited:.1f}s）超时。锁元数据：{_read_lock_metadata(lock_path)}。"
        "请稍后重试领号。"
    )


def _release_lock(lock_path: Path, token: dict) -> None:
    """删除锁文件；先校验锁内 pid 仍是自己，避免误删接管者的锁。"""
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        _warn("释放锁时锁文件已不存在（可能已被陈旧锁恢复流程清除），跳过删除")
        return
    except (OSError, ValueError):
        data = None  # 内容损坏（如元数据写一半崩溃）：按自己的锁处理，删除
    if (
        isinstance(data, dict)
        and data.get("pid") is not None
        and data.get("pid") != token.get("pid")
    ):
        _warn(
            f"锁已被其他进程接管（锁内 pid={data.get('pid')}，"
            f"本进程 pid={token.get('pid')}），保留他人锁不删除"
        )
        return
    try:
        os.unlink(lock_path)
    except FileNotFoundError:
        pass  # 已被陈旧锁恢复流程清除
    except OSError as e:
        _warn(f"锁文件删除失败：{e}")


def _read_counter(counter_path: Path) -> tuple:
    """读计数器，返回 (当前值, 是否带行尾换行)。损坏时抛 ClaimIDError。"""
    try:
        raw = counter_path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise ClaimIDError(
            f"计数器文件不存在：{counter_path}（仓库根下应有 tasks/{COUNTER_NAME}）"
        ) from None
    except OSError as e:
        raise ClaimIDError(f"计数器文件读取失败：{counter_path}（{e}）") from e
    text = raw.strip()
    if not text:
        raise ClaimIDError(f"计数器文件为空：{counter_path}")
    try:
        value = int(text)
    except ValueError:
        raise ClaimIDError(
            f"计数器文件内容不是纯数字：{counter_path}（内容前 20 字符：{text[:20]!r}）"
        ) from None
    if value < 0:
        raise ClaimIDError(f"计数器文件为负数（{value}）：{counter_path}")
    return value, raw.endswith("\n")


def _write_counter_atomic(counter_path: Path, value: int, trailing_nl: bool) -> None:
    """tmp 写入 + os.replace 原子替换；行尾风格与原文件保持一致。"""
    tmp_path = counter_path.with_name(COUNTER_NAME + ".tmp")
    text = f"{value}" + ("\n" if trailing_nl else "")
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(TMP_REPLACE_RETRIES):
            try:
                os.replace(tmp_path, counter_path)
                return
            except PermissionError:
                if attempt == TMP_REPLACE_RETRIES - 1:
                    raise
                time.sleep(TMP_REPLACE_RETRY_INTERVAL)  # Windows 瞬时占用（杀毒扫描等）
    except OSError as e:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise ClaimIDError(
            f"计数器原子写回失败：{counter_path}（{e}）（可能被其他进程占用）"
        ) from e


def claim_id(repo_root=None, task_file=None) -> int:
    """原子领取下一个任务编号：读 next_id.txt → +1 → 原子写回，返回新编号。

    repo_root：仓库根目录（默认 scripts/ 的上级目录）；task_file：领号用途，
    仅写入锁元数据便于排查。失败抛 ClaimIDError（锁文件在 finally 中必被释放）。
    """
    repo = _resolve_repo(repo_root)
    tasks_dir = repo / "tasks"
    try:
        os.makedirs(tasks_dir, exist_ok=True)
    except OSError as e:
        raise ClaimIDError(f"tasks 目录不可用：{tasks_dir}（{e}）") from e
    lock_path = tasks_dir / LOCK_NAME
    counter_path = tasks_dir / COUNTER_NAME
    token = _acquire_lock(lock_path, task_file)
    try:
        current, trailing_nl = _read_counter(counter_path)
        new_id = current + 1
        _write_counter_atomic(counter_path, new_id, trailing_nl)
        return new_id
    finally:
        _release_lock(lock_path, token)


# ---------------------------------------------------------------- 并发自测 --

def _concurrent_worker(repo_str: str, task_file: str, barrier, q) -> None:
    """并发自测 worker：齐步后领号，结果（成功/失败）回传主进程。"""
    try:
        barrier.wait(timeout=CONCURRENCY_BARRIER_TIMEOUT)
        claimed = claim_id(repo_root=repo_str, task_file=task_file)
        q.put(("ok", os.getpid(), claimed, ""))
    except Exception as e:  # worker 内任何异常都带回主进程判定，不在子进程打印
        q.put(("err", os.getpid(), None, f"{type(e).__name__}: {e}"))


def run_concurrent_test(repo_root, n: int) -> int:
    """N 个进程同时领号，校验全部成功且编号连续不重不漏。返回退出码。"""
    repo = _resolve_repo(repo_root)
    if n < 1:
        print(f"[claim_id] 领号失败：--test-concurrent 需要 N >= 1，收到 {n}", file=sys.stderr)
        return 1
    ctx = multiprocessing.get_context("spawn")
    barrier = ctx.Barrier(n)
    q = ctx.Queue()
    workers = [
        ctx.Process(
            target=_concurrent_worker,
            args=(str(repo), "concurrent-selftest", barrier, q),
        )
        for _ in range(n)
    ]
    for w in workers:
        w.start()
    results = []
    for _ in range(n):
        try:
            results.append(q.get(timeout=CONCURRENCY_QUEUE_TIMEOUT))
        except queue.Empty:
            break
    for w in workers:
        w.join(timeout=CONCURRENCY_JOIN_TIMEOUT)
    q.close()
    q.join_thread()

    ok = [(pid, claimed) for status, pid, claimed, _err in results if status == "ok"]
    errors = [f"pid={pid} {err}" for status, pid, _claimed, err in results if status == "err"]
    missing = n - len(results)
    ids = sorted(claimed for _pid, claimed in ok)

    print(f"并发自测：N={n} 仓库={repo}")
    for pid, claimed in sorted(ok, key=lambda x: x[1]):
        print(f"  worker pid={pid} -> 编号 {claimed}")
    for err in errors:
        print(f"  失败：{err}")
    if missing:
        print(f"  失败：{missing} 个 worker 未在时限内返回结果")

    if len(ok) == n and len(set(ids)) == n and ids == list(range(ids[0], ids[0] + n)):
        final_counter = "不可读"
        try:
            final_counter = (repo / "tasks" / COUNTER_NAME).read_text(encoding="utf-8-sig").strip()
        except OSError:
            pass
        print(f"结论：{n}/{n} 全部成功，编号 {ids[0]}-{ids[-1]} 连续无重复")
        print(f"计数器最终值：{final_counter}（预期 {ids[-1]}）")
        return 0
    dup = len(ids) - len(set(ids))
    print(f"结论：失败（成功 {len(ok)}/{n}，重复编号 {dup} 个，明细见上）")
    return 1


# ------------------------------------------------------------------- CLI --

def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="tool_box 任务编号原子领号工具（TASK-0096）：互斥锁保护下读 next_id.txt → +1 → 原子写回",
    )
    parser.add_argument(
        "--repo",
        default=None,
        help="仓库根目录（默认：脚本位置的上级目录，即本仓库根）",
    )
    parser.add_argument(
        "--task-file",
        default=None,
        help="领号用途（如任务短名），写入锁元数据便于排查",
    )
    parser.add_argument(
        "--test-concurrent",
        type=int,
        default=None,
        metavar="N",
        help="并发自测：N 个进程同时领号，校验全部成功且编号连续不重不漏",
    )
    args = parser.parse_args(argv)

    if args.test_concurrent is not None:
        return run_concurrent_test(args.repo, args.test_concurrent)

    try:
        claimed = claim_id(repo_root=args.repo, task_file=args.task_file)
    except ClaimIDError as e:
        print(f"[claim_id] 领号失败：{e}", file=sys.stderr)
        return 1
    print(claimed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
