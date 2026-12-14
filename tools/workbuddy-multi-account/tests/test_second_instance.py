"""TASK-0154: 第二实例开关 service/API 测试。全部 mock，不真启进程、不碰真实客户端。"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

# discover 默认只把 tests/ 放进 sys.path；补上应用根目录（与其他测试一致）。
_APP_ROOT = Path(__file__).resolve().parent.parent
if str(_APP_ROOT) not in sys.path:
    sys.path.insert(0, str(_APP_ROOT))

from services import second_instance_service as svc


class EnvCleanTests(unittest.TestCase):
    def test_all_dirty_vars_in_clean_list(self):
        """13 项关键脏变量必须全部在清洗清单（真机踩坑清单，防回归）。"""
        required = {
            "CODEBUDDY_MCP_CONFIG", "CODEBUDDY_DOCUMENT_IPC_ADDRESS",
            "CODEBUDDY_DOCUMENT_TOKEN", "CODEBUDDY_SESSION_ID",
            "CODEBUDDY_CONVERSATION_MESSAGE_ID", "CODEBUDDY_AUTH_FILE_PATH",
            "WORKBUDDY_STARTUP_PID", "WORKBUDDY_USER_DATA_DIR",
            "WORKBUDDY_APP_LIFETIME_JOB", "WORKBUDDY_PAC_RPC_SOCKET",
            "WORKBUDDY_PAC_RPC_TOKEN", "ELECTRON_RUN_AS_NODE", "PAC",
        }
        self.assertEqual(len(svc.DIRTY_ENV_VARS), 13)
        self.assertEqual(set(svc.DIRTY_ENV_VARS), required)

    def test_clean_env_removes_dirty_and_sets_config_dir(self):
        dirty = {k: " poisonous-value " for k in svc.DIRTY_ENV_VARS}
        with mock.patch.dict(os.environ, dirty, clear=False):
            env = svc.clean_env()
        for key in svc.DIRTY_ENV_VARS:
            self.assertNotIn(key, env, f"{key} 未被清洗")
        self.assertEqual(env["WORKBUDDY_CONFIG_DIR"], str(svc.SECOND_CONFIG_DIR))
        self.assertIn("workbuddy-second-config", env["WORKBUDDY_CONFIG_DIR"])

    def test_clean_env_does_not_mutate_os_environ(self):
        with mock.patch.dict(os.environ, {"ELECTRON_RUN_AS_NODE": "1"}):
            svc.clean_env()
            self.assertEqual(os.environ.get("ELECTRON_RUN_AS_NODE"), "1")


class MarkerTests(unittest.TestCase):
    def test_marker_matches_second_only(self):
        """隔离 configDir 名作特征；主窗口路径不含它 → 不会误杀。"""
        main = r"C:\Users\Karen\.workbuddy\app"
        second = r"D:\code\tool_box\data\cache\workbuddy-second-config\app"
        self.assertNotIn(svc.SECOND_MARKER, main)
        self.assertIn(svc.SECOND_MARKER, second)

    def test_query_pids_non_windows_returns_empty(self):
        with mock.patch.object(svc.sys, "platform", "linux"):
            self.assertEqual(svc.query_pids(), [])

    def test_query_pids_parses_only_digits(self):
        fake = mock.Mock(returncode=0, stdout="1234\n9999\nnoise\n 42 \n", stderr="")
        with mock.patch.object(svc.sys, "platform", "win32"), \
             mock.patch.object(svc.subprocess, "run", return_value=fake) as run:
            pids = svc.query_pids()
        self.assertEqual(pids, [1234, 9999, 42])
        cmd = run.call_args[0][0]
        self.assertIn("WorkBuddy-app.exe", " ".join(cmd))
        self.assertIn(svc.SECOND_MARKER, " ".join(cmd))


class FindBinaryTests(unittest.TestCase):
    def test_override_wins(self):
        with mock.patch.dict(os.environ, {"WORKBUDDY_APP_EXE": r"C:\fake\WorkBuddy-app.exe"}), \
             mock.patch.object(os.path, "isfile", return_value=True):
            self.assertEqual(svc.find_binary(), os.path.abspath(r"C:\fake\WorkBuddy-app.exe"))

    def test_override_missing_raises(self):
        with mock.patch.dict(os.environ, {"WORKBUDDY_APP_EXE": r"C:\nope.exe"}), \
             mock.patch.object(os.path, "isfile", return_value=False):
            with self.assertRaises(svc.SecondInstanceError):
                svc.find_binary()

    def test_falls_back_to_runtime_roots(self):
        env = {k: v for k, v in os.environ.items()
               if k not in ("WORKBUDDY_APP_EXE", "WORKBUDDY_EXE")}
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch("services.auth_helper._runtime_roots", return_value=[r"G:\WorkBuddy"]), \
             mock.patch("services.auth_helper._latest_app_binary",
                        return_value=r"G:\WorkBuddy\versions\5.13.1\WorkBuddy-app.exe"), \
             mock.patch.object(os.path, "isfile", return_value=True):
            self.assertIn("WorkBuddy-app.exe", svc.find_binary())


class StartStopTests(unittest.TestCase):
    def test_start_is_idempotent_when_running(self):
        with mock.patch.object(svc, "query_pids", return_value=[111, 222]), \
             mock.patch.object(svc.subprocess, "Popen") as popen:
            r = svc.start()
        self.assertTrue(r["already_running"])
        self.assertEqual(r["pids"], [111, 222])
        popen.assert_not_called()

    def test_start_uses_detached_and_clean_env(self):
        fake_proc = mock.Mock(pid=4321)
        with mock.patch.object(svc, "query_pids", return_value=[]), \
             mock.patch.object(svc, "find_binary", return_value=r"C:\app\WorkBuddy-app.exe"), \
             mock.patch.object(svc.subprocess, "Popen", return_value=fake_proc) as popen:
            r = svc.start()
        self.assertTrue(r["success"])
        self.assertFalse(r["already_running"])
        self.assertEqual(r["pid"], 4321)
        kwargs = popen.call_args[1]
        self.assertEqual(kwargs["env"]["WORKBUDDY_CONFIG_DIR"], str(svc.SECOND_CONFIG_DIR))
        self.assertIs(kwargs["stdin"], svc.subprocess.DEVNULL)
        self.assertIs(kwargs["stdout"], svc.subprocess.DEVNULL)
        self.assertNotEqual(kwargs["creationflags"] & svc._DETACHED_PROCESS, 0)

    def test_stop_when_nothing_running_is_noop(self):
        with mock.patch.object(svc, "query_pids", return_value=[]), \
             mock.patch.object(svc.subprocess, "run") as run:
            r = svc.stop()
        self.assertTrue(r["already_stopped"])
        run.assert_not_called()

    def test_stop_kills_only_matched_pids(self):
        ok = mock.Mock(returncode=0, stderr="")
        with mock.patch.object(svc, "query_pids", return_value=[111, 222]), \
             mock.patch.object(svc.subprocess, "run", return_value=ok) as run:
            r = svc.stop()
        self.assertFalse(r["already_stopped"])
        self.assertEqual(r["pids"], [111, 222])
        killed = [c[0][0][2] for c in run.call_args_list]
        self.assertEqual(killed, ["111", "222"])
        self.assertNotIn("333", killed)

    def test_stop_raises_on_kill_failure(self):
        bad = mock.Mock(returncode=1, stderr="access denied")
        with mock.patch.object(svc, "query_pids", return_value=[555]), \
             mock.patch.object(svc.subprocess, "run", return_value=bad):
            with self.assertRaises(svc.SecondInstanceError):
                svc.stop()


class ApiRouteTests(unittest.TestCase):
    def test_routes_registered(self):
        from api import second_instance as api
        paths = {r.path for r in api.router.routes}
        self.assertEqual(paths, {
            "/api/second-instance/status",
            "/api/second-instance/start",
            "/api/second-instance/stop",
            "/api/second-instance/sync-tasks",  # TASK-0156
        })

    def test_server_includes_router(self):
        import server
        paths = {getattr(r, "path", None) for r in server.app.routes}
        self.assertIn("/api/second-instance/status", paths)


if __name__ == "__main__":
    unittest.main()
