"""
双开两账号共享任务列表：主 / 第二实例的 workbuddy.db sessions 双向同步（TASK-0156）

客户端 5.13+ 侧栏只查 `transport='local' AND (user_id=? OR user_id='')`：
空 user_id 对所有账号可见。双开时两个窗口用的是物理隔离的两份 db，
第二 db 默认只有 cloud 行、没有 local 行 → 第二账号侧栏空。

本服务把两侧 db 的 local 会话取并集、统一置 user_id=''，再写回两侧，
实现"两个账号共享同一份 local 任务列表"。只写 sessions 表，不碰：
- cloud 会话（它们的归属由客户端云端管理）
- auth/*.info（账号凭据仍完全隔离）
- 消息正文 / 工作区文件（只同步侧栏元数据）

安全约定：
- 写前把目标 db（含 -wal/-shm）备份到带时间戳目录，失败可回滚。
- 用短事务 + busy_timeout，两个客户端进程同时开着也能写，不长时间持锁。
- 任何异常返回 {"ok": False, "error": ...}，不向上抛导致面板 API 500。
"""
from __future__ import annotations

import logging
import os
import shutil
import sqlite3
import time
from datetime import datetime
from pathlib import Path

from config import BASE_DIR, CLIENT_DATA_ROOT

logger = logging.getLogger("session_sync_service")
logger.addHandler(logging.NullHandler())

DB_FILENAME = "workbuddy.db"
SECOND_DB_PATH = BASE_DIR / "data" / "cache" / "workbuddy-second-config" / DB_FILENAME
BACKUP_ROOT = BASE_DIR / "data" / "cache" / "workbuddy-multi-account" / "session-sync-backups"

_BUSY_TIMEOUT_MS = 5000  # 客户端进程持有 db 时等待写锁的最长时间


class SessionSyncError(RuntimeError):
    """同步失败，message 直接展示给用户。"""


def _main_db_path() -> Path:
    return Path(CLIENT_DATA_ROOT) / DB_FILENAME


def _backup_db(db_path: Path, backup_dir: Path) -> None:
    """备份 db 及其 -wal / -shm 伴随文件（若存在）。"""
    backup_dir.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(db_path) + suffix)
        if p.exists():
            shutil.copy2(str(p), str(backup_dir / p.name))


def _new_backup_dir() -> Path:
    return BACKUP_ROOT / datetime.now().strftime("%Y%m%d-%H%M%S-%f")


def _read_local_rows(db_path: Path) -> dict[str, dict]:
    """读 db 中所有 local 会话，返回 {id: 行字典}。db 不存在返回空。"""
    if not db_path.exists():
        return {}
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
    try:
        conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
        cur = conn.execute("PRAGMA table_info(sessions)")
        cols = [r[1] for r in cur.fetchall()]
        if "id" not in cols or "transport" not in cols:
            raise SessionSyncError(f"{db_path} 的 sessions 表缺少 id/transport 列")
        cur = conn.execute(
            "SELECT %s FROM sessions WHERE transport='local'" % ",".join(f'"{c}"' for c in cols)
        )
        rows = {}
        for values in cur.fetchall():
            row = dict(zip(cols, values))
            rows[row["id"]] = row
        return rows
    except sqlite3.Error as exc:
        raise SessionSyncError(f"读取 {db_path} 失败：{exc}") from exc
    finally:
        conn.close()


def _merge_rows(*sources: dict[str, dict]) -> dict[str, dict]:
    """按 id 合并多侧 local 行；同 id 取 updated_at 更新者，user_id 统一置空。"""
    merged: dict[str, dict] = {}
    for src in sources:
        for sid, row in src.items():
            row = dict(row)
            row["user_id"] = ""
            prev = merged.get(sid)
            if prev is None or (row.get("updated_at") or 0) >= (prev.get("updated_at") or 0):
                merged[sid] = row
    return merged


def _write_local_rows(db_path: Path, rows: dict[str, dict]) -> int:
    """把合并后的 local 行以 user_id='' UPSERT 到目标 db，并把目标原有 local 行也置空。

    返回实际写入行数（含仅更新归属的行）。不动任何 cloud 行。
    """
    if not db_path.exists():
        return 0
    _backup_db(db_path, _new_backup_dir())
    conn = sqlite3.connect(str(db_path), timeout=5)
    try:
        conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
        cur = conn.execute("PRAGMA table_info(sessions)")
        cols = [r[1] for r in cur.fetchall()]
        if "id" not in cols or "transport" not in cols or "user_id" not in cols:
            raise SessionSyncError(f"{db_path} 的 sessions 表缺少必要列")

        # 1) 目标端已有的 local 行统一置空（这样只在源端存在的行也变成共享）。
        conn.execute("UPDATE sessions SET user_id='' WHERE transport='local'")

        # 2) UPSERT 合并后的并集：只写两侧都有的列，避免跨版本列差异导致 SQL 报错。
        common = [c for c in cols if c != "user_id"]
        written = 0
        col_list = ", ".join('"%s"' % c for c in common)
        placeholders = ", ".join("?" for _ in common)
        updates = ", ".join('"%s"=excluded."%s"' % (c, c) for c in common if c != "id")
        set_clause = '"user_id"=\'\'' + ("," + updates if updates else "")
        sql = (
            "INSERT INTO sessions (%s, \"user_id\") VALUES (%s, ?) "
            "ON CONFLICT(id) DO UPDATE SET %s"
        ) % (col_list, placeholders, set_clause)

        for row in rows.values():
            values = [row.get(c) for c in common] + [""]  # 最后一列 user_id 固定空串
            conn.execute(sql, values)
            written += 1
        conn.commit()
        return written
    except sqlite3.Error as exc:
        conn.rollback()
        raise SessionSyncError(f"写入 {db_path} 失败：{exc}") from exc
    finally:
        conn.close()


def sync_now() -> dict:
    """双向同步主 db 与第二 db 的 local 会话，返回统计。

    任一侧失败返回 {"ok": False, "error": ...}，不抛给调用方。
    """
    main_db, second_db = _main_db_path(), SECOND_DB_PATH
    if not second_db.exists():
        return {"ok": False, "error": f"第二实例 db 不存在：{second_db}（请先启动双开）",
                "main_local": 0, "second_local": 0, "merged": 0, "written": 0}
    try:
        main_rows = _read_local_rows(main_db)
        second_rows = _read_local_rows(second_db)
        merged = _merge_rows(main_rows, second_rows)
        w_main = _write_local_rows(main_db, merged)
        w_second = _write_local_rows(second_db, merged)
        result = {
            "ok": True,
            "main_local_before": len(main_rows),
            "second_local_before": len(second_rows),
            "merged": len(merged),
            "written_to_main": w_main,
            "written_to_second": w_second,
        }
        logger.info("sessions 双向同步完成：%s", result)
        return result
    except SessionSyncError as exc:
        logger.warning("sessions 同步失败：%s", exc)
        return {"ok": False, "error": str(exc),
                "main_local": len(locals().get("main_rows", {})),
                "second_local": len(locals().get("second_rows", {}))}
