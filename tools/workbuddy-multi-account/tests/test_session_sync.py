"""TASK-0156: 双开两账号共享任务列表（sessions 双向同步）测试。

全部使用临时 sqlite db + mock 路径，不碰真实客户端 workbuddy.db。
覆盖：user_id='' 共享、不误改 cloud 行、双向合并、幂等、
写前备份、源/目标缺失降级、start 自动同步不阻断启动。
"""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_APP_ROOT = Path(__file__).resolve().parent.parent
if str(_APP_ROOT) not in sys.path:
    sys.path.insert(0, str(_APP_ROOT))

from services import session_sync_service as sync


def _make_db(path, rows):
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE sessions (id TEXT PRIMARY KEY, user_id TEXT, "
        "title TEXT, transport TEXT, updated_at INTEGER)"
    )
    conn.executemany("INSERT INTO sessions VALUES (?,?,?,?,?)", rows)
    conn.commit()
    conn.close()


def _read(path):
    conn = sqlite3.connect(str(path))
    rows = conn.execute("SELECT id,user_id,transport FROM sessions ORDER BY id").fetchall()
    conn.close()
    return {r[0]: (r[1], r[2]) for r in rows}


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.main = Path(self.tmp) / "main.db"
        self.second = Path(self.tmp) / "second.db"
        self.backup = Path(self.tmp) / "backup"
        self.patches = [
            mock.patch.object(sync, "_main_db_path", return_value=self.main),
            mock.patch.object(sync, "SECOND_DB_PATH", self.second),
            mock.patch.object(sync, "BACKUP_ROOT", self.backup),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_local_rows_become_shared_cloud_untouched(self):
        """两侧 local 会话合并并置 user_id=''；cloud 行归属不变。"""
        _make_db(self.main, [
            ("a", "", "主共享", "local", 100),
            ("b", "uid-main", "主私有", "local", 110),
            ("c", "uid-cloud", "云端", "cloud", 120),
        ])
        _make_db(self.second, [
            ("c", "uid-cloud", "云端", "cloud", 120),
            ("d", "uid-second", "第二私有", "local", 130),
        ])
        result = sync.sync_now()
        self.assertTrue(result["ok"])
        self.assertEqual(result["merged"], 3)  # a/b/d 三条 local
        for db in (self.main, self.second):
            rows = _read(db)
            self.assertEqual(rows["a"], ("", "local"))
            self.assertEqual(rows["b"], ("", "local"))
            self.assertEqual(rows["d"], ("", "local"))
            self.assertEqual(rows["c"], ("uid-cloud", "cloud"))  # cloud 不动

    def test_idempotent(self):
        """重复同步结果一致，不产生重复行。"""
        _make_db(self.main, [("a", "uid-main", "任务", "local", 100)])
        _make_db(self.second, [("b", "uid-second", "任务2", "local", 110)])
        first = sync.sync_now()
        second = sync.sync_now()
        self.assertTrue(first["ok"] and second["ok"])
        self.assertEqual(_read(self.main), _read(self.second))
        for db in (self.main, self.second):
            conn = sqlite3.connect(str(db))
            n = conn.execute("SELECT count(*) FROM sessions").fetchone()[0]
            conn.close()
            self.assertEqual(n, 2)  # 不重复

    def test_backup_created_before_write(self):
        """写前必须留下 db 备份目录。"""
        _make_db(self.main, [("a", "uid", "任务", "local", 100)])
        _make_db(self.second, [])
        sync.sync_now()
        backups = list(self.backup.iterdir())
        self.assertTrue(backups, "应生成写前备份目录")
        self.assertTrue(any("main.db" in f.name for b in backups for f in b.iterdir()))

    def test_second_db_missing_degrades(self):
        """第二 db 不存在时返回 ok=False，不抛异常。"""
        _make_db(self.main, [("a", "uid", "任务", "local", 100)])
        result = sync.sync_now()
        self.assertFalse(result["ok"])
        self.assertIn("不存在", result["error"])

    def test_newer_wins_on_conflict(self):
        """同 id 两侧都有时，取 updated_at 更新的一行。"""
        _make_db(self.main, [("x", "uid-main", "旧标题", "local", 100)])
        _make_db(self.second, [("x", "uid-second", "新标题", "local", 200)])
        sync.sync_now()
        for db in (self.main, self.second):
            conn = sqlite3.connect(str(db))
            title = conn.execute("SELECT title FROM sessions WHERE id='x'").fetchone()[0]
            conn.close()
            self.assertEqual(title, "新标题")


class StartAutoSyncTests(unittest.TestCase):
    def test_sync_failure_does_not_block_start(self):
        """同步失败时 start 仍报成功，仅在 message 里提示。"""
        from services import second_instance_service as svc

        with mock.patch.object(svc, "query_pids", return_value=[]), \
             mock.patch.object(svc, "find_binary", return_value="fake.exe"), \
             mock.patch.object(svc, "clean_env", return_value={}), \
             mock.patch.object(svc.subprocess, "Popen") as popen, \
             mock.patch("services.session_sync_service.sync_now",
                        return_value={"ok": False, "error": "测试故障"}):
            popen.return_value.pid = 123
            result = svc.start()
        self.assertTrue(result["success"])
        self.assertIn("未成功", result["message"])


if __name__ == "__main__":
    unittest.main()
