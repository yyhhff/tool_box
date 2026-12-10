"""TASK-0104: 运行时定位适配单测。不启动真实客户端、不接触真实凭据。"""
import os
import unittest
from unittest import mock

from services import auth_helper as ah


class VersionKeyTests(unittest.TestCase):
    def test_numeric_versions_sort_newest_last(self):
        keys = [ah._version_key(v) for v in ("5.9.10", "5.12.3", "5.10.2")]
        self.assertEqual(sorted(keys), [(5, 9, 10), (5, 10, 2), (5, 12, 3)])

    def test_non_numeric_version_rejected(self):
        for value in ("latest", "5.12.3-beta", "", "1.2.x"):
            self.assertIsNone(ah._version_key(value))


class FindRuntimeTests(unittest.TestCase):
    def setUp(self):
        # 隔离真实磁盘/环境变量/注册表，所有路径判定走 mock
        env_patch = mock.patch.dict(os.environ, {}, clear=False)
        env = env_patch.start()
        for key in ("WORKBUDDY_EXE", "LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            env.pop(key, None)
        self.addCleanup(env_patch.stop)

        reg_patch = mock.patch.object(ah, "_registry_runtime", return_value=[])
        self.mock_registry = reg_patch.start()
        self.addCleanup(reg_patch.stop)

        isdir_patch = mock.patch.object(ah.os.path, "isdir", return_value=False)
        self.mock_isdir = isdir_patch.start()
        self.addCleanup(isdir_patch.stop)

        isfile_patch = mock.patch.object(ah.os.path, "isfile", return_value=False)
        self.mock_isfile = isfile_patch.start()
        self.addCleanup(isfile_patch.stop)

    def _setup_roots(self, root):
        """固定根目录集合，避免真实 Programs/G: 路径干扰断言。"""
        roots_patch = mock.patch.object(ah, "_runtime_roots", return_value=[root])
        self.mock_roots = roots_patch.start()
        self.addCleanup(roots_patch.stop)

    def test_override_wins_even_when_versions_exist(self):
        os.environ["WORKBUDDY_EXE"] = r"G:\custom\app.exe"
        self.mock_isfile.return_value = True
        self.assertEqual(ah.find_runtime(), os.path.abspath(r"G:\custom\app.exe"))

    def test_override_missing_file_raises(self):
        os.environ["WORKBUDDY_EXE"] = r"G:\missing.exe"
        self.mock_isfile.return_value = False
        with self.assertRaises(ah.AuthHelperError) as ctx:
            ah.find_runtime()
        self.assertEqual(ctx.exception.reason, "INVALID_RUNTIME_PATH")

    def test_versioned_app_beats_top_level_shell_for_decrypt(self):
        root = r"G:\WorkBuddy"
        self._setup_roots(root)
        app = os.path.join(root, "versions", "5.12.3", "WorkBuddy-app.exe")
        shell = os.path.join(root, "WorkBuddy.exe")

        def isfile(path):
            return path in (app, shell)
        self.mock_isfile.side_effect = isfile
        self.mock_isdir.return_value = True
        with mock.patch.object(ah.os, "listdir", return_value=["5.12.3"]):
            self.assertEqual(ah.find_runtime(), app)
            # 重启 UI 仍走顶层启动壳
            self.assertEqual(ah.find_runtime(for_launch=True), shell)

    def test_latest_version_selected(self):
        root = r"G:\WorkBuddy"
        self._setup_roots(root)
        newest = os.path.join(root, "versions", "5.12.3", "WorkBuddy-app.exe")
        older = os.path.join(root, "versions", "5.10.2", "WorkBuddy-app.exe")
        self.mock_isdir.return_value = True
        self.mock_isfile.side_effect = lambda p: p in (newest, older)
        with mock.patch.object(ah.os, "listdir", return_value=["5.10.2", "5.12.3", "junk"]):
            self.assertEqual(ah.find_runtime(), newest)

    def test_legacy_single_exe_fallback(self):
        root = r"C:\Program Files\WorkBuddy"
        self._setup_roots(root)
        legacy = os.path.join(root, "WorkBuddy.exe")
        self.mock_isfile.side_effect = lambda p: p == legacy
        self.mock_isdir.return_value = False  # 无 versions 目录
        self.assertEqual(ah.find_runtime(), legacy)
        self.assertEqual(ah.find_runtime(for_launch=True), legacy)

    def test_no_runtime_raises(self):
        self._setup_roots(r"G:\WorkBuddy")
        self.mock_isfile.return_value = False
        with self.assertRaises(ah.AuthHelperError) as ctx:
            ah.find_runtime()
        self.assertEqual(ctx.exception.reason, "RUNTIME_NOT_FOUND")


class ClientProcessNamesTests(unittest.TestCase):
    """TASK-0107：kill 名单必须同时覆盖启动壳与版本目录真二进制。"""

    def test_covers_shell_and_versioned_app(self):
        with mock.patch.object(ah, "find_runtime",
                               side_effect=[r"G:\WorkBuddy\versions\5.12.3\WorkBuddy-app.exe",
                                            r"G:\WorkBuddy\WorkBuddy.exe"]):
            names = ah.client_process_names()
        self.assertIn("WorkBuddy.exe", names)
        self.assertIn("WorkBuddy-app.exe", names)

    def test_falls_back_to_known_names_when_runtime_missing(self):
        with mock.patch.object(ah, "find_runtime",
                               side_effect=ah.AuthHelperError("RUNTIME_NOT_FOUND")):
            names = ah.client_process_names()
        self.assertEqual(names, sorted(ah.CLIENT_PROCESS_NAMES))


if __name__ == "__main__":
    unittest.main()
