# -*- coding: utf-8 -*-
"""TASK-0158：5.13.1 凭据路径迁移后 find_auth_file 的优先级与降级路径。

全 mock 路径存在性，不触碰真实凭据文件（也不打印任何凭据内容）。
"""
import os
import sys
import unittest
from unittest import mock

_APP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _APP_ROOT not in sys.path:
    sys.path.insert(0, _APP_ROOT)

from services import workbuddy_client as wc  # noqa: E402

HOME = "/home/test"
DEFAULT = os.path.join(HOME, ".workbuddy", wc.AUTH_REL)
LEGACY = os.path.join(HOME, "AppData", "Local", wc.AUTH_BASENAME)
MAC_LEGACY = os.path.join(HOME, "Library", "Application Support", wc.AUTH_BASENAME)
SECOND = os.path.join("/d/code/tool_box/data/cache/workbuddy-second-config", wc.AUTH_REL)


class FindAuthFileTest(unittest.TestCase):
    def _find(self, existing, env=None):
        env = env or {}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(wc.os.path, "expanduser", return_value=HOME), \
                mock.patch.object(wc.os.path, "exists",
                                  side_effect=lambda p: str(p) in existing):
            return wc.find_auth_file()

    def test_new_layout_wins_over_legacy_after_migration(self):
        """复现本次缺陷：新+旧路径都在、.migrated 存在时，必须读新路径。"""
        path, looked = self._find({DEFAULT, LEGACY, DEFAULT + ".migrated"})
        self.assertEqual(path, DEFAULT)
        self.assertEqual(looked[0], DEFAULT)
        self.assertNotIn(LEGACY, looked)

    def test_legacy_fallback_before_migration(self):
        path, looked = self._find({LEGACY})
        self.assertEqual(path, LEGACY)
        self.assertEqual(looked[0], DEFAULT)

    def test_macos_legacy_fallback(self):
        env = {"LOCALAPPDATA": ""}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(wc.os.path, "expanduser", return_value=HOME), \
                mock.patch.object(wc.os.path, "exists",
                                  side_effect=lambda p: str(p) in {MAC_LEGACY}):
            path, _ = wc.find_auth_file()
        self.assertEqual(path, MAC_LEGACY)

    def test_env_override_has_highest_priority(self):
        override = "/tmp/custom.info"
        path, looked = self._find({DEFAULT, LEGACY, override},
                                  {"WORKBUDDY_AUTH_FILE": override})
        self.assertEqual(path, override)
        self.assertEqual(looked, [override])
        path, _ = self._find({DEFAULT}, {"WORKBUDDY_AUTH_FILE": override})
        self.assertIsNone(path)

    def test_dual_instance_config_dir_does_not_hijack_main_auth(self):
        """双开把 WORKBUDDY_CONFIG_DIR 指向隔离目录时，工具仍服务主实例。"""
        env = {"WORKBUDDY_CONFIG_DIR": os.path.dirname(os.path.dirname(SECOND))}
        path, looked = self._find({DEFAULT, LEGACY, DEFAULT + ".migrated", SECOND}, env)
        self.assertEqual(path, DEFAULT)
        self.assertNotIn(LEGACY, looked)

    def test_custom_config_dir_is_second_candidate(self):
        config = "/custom/config"
        custom = os.path.join(config, wc.AUTH_REL)
        path, _ = self._find({LEGACY, custom}, {"WORKBUDDY_CONFIG_DIR": config})
        self.assertEqual(path, custom)

    def test_no_fallback_to_legacy_when_migrated_marker_exists(self):
        """已迁移但新 .info 暂缺（登出）：宁可返回 None 让 activate 按新路径构造。"""
        path, looked = self._find({LEGACY, DEFAULT + ".migrated"})
        self.assertIsNone(path)
        self.assertNotIn(LEGACY, looked)

    def test_default_auth_file_ignores_config_env(self):
        with mock.patch.dict(os.environ, {"WORKBUDDY_CONFIG_DIR": "/other"}, clear=True), \
                mock.patch.object(wc.os.path, "expanduser", return_value=HOME):
            self.assertEqual(wc.default_auth_file(), DEFAULT)


if __name__ == "__main__":
    unittest.main()
