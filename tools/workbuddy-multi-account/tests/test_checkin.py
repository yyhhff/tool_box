# -*- coding: utf-8 -*-
"""TASK-0159 回归：签到失败不得谎报成功 / 幂等判定边界 / refresh uid 校验。

全部使用 mock 与 tempfile，绝不触碰真实 workbuddy.db、凭据快照或云端签到接口。
"""
import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

_APP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _APP_ROOT not in sys.path:
    sys.path.insert(0, _APP_ROOT)

from api import checkin as checkin_api  # noqa: E402
from models import Account, Base, CheckinRecord  # noqa: E402
from services import account_service as svc  # noqa: E402
from services import checkin_service as checkin_svc  # noqa: E402
from services.workbuddy_client import is_already_checked_in  # noqa: E402


class IdempotentCheckTest(unittest.TestCase):
    """只有 HTTP 2xx 空 body 或明确"已签"业务码才算幂等。"""

    def test_401_empty_body_is_not_already_checked_in(self):
        self.assertFalse(is_already_checked_in(401, None))
        self.assertFalse(is_already_checked_in(-1, None))
        self.assertFalse(is_already_checked_in(500, None))

    def test_2xx_empty_body_and_business_code_are_idempotent(self):
        self.assertTrue(is_already_checked_in(200, None))
        self.assertTrue(is_already_checked_in(400, {"code": 10001}))
        self.assertTrue(is_already_checked_in(400, {"msg": "今日已签到"}))

    def test_normal_success_response_is_not_idempotent(self):
        self.assertFalse(is_already_checked_in(200, {"code": 0, "data": {"credit": 100}}))


class DailyCheckinTest(unittest.TestCase):
    """服务层真实返回：401 不产假 0 分成功。"""

    @staticmethod
    def _service(status, claim):
        client = mock.Mock()
        client.checkin_status.return_value = status
        client.daily_checkin.return_value = claim
        return checkin_svc.CheckinService(client)

    def test_status_401_reports_login_required(self):
        r = self._service((401, None), (200, {})).daily_checkin()
        self.assertFalse(r["success"])
        self.assertIn("登录态失效", r["message"])

    def test_claim_401_empty_body_reports_failure_not_already(self):
        s = {"code": 0, "data": {"total_credits": 2400}}
        r = self._service((200, s), (401, None)).daily_checkin()
        self.assertFalse(r["success"])
        self.assertIn("领取失败", r["message"])

    def test_claim_2xx_empty_body_is_idempotent(self):
        s = {"code": 0, "data": {"total_credits": 2400}}
        r = self._service((200, s), (200, None)).daily_checkin()
        self.assertTrue(r["success"])
        self.assertTrue(r["already"])
        self.assertEqual(r["points"], 0)

    def test_normal_claim_returns_credit(self):
        s = {"code": 0, "data": {"total_credits": 2400}}
        r = self._service((200, s), (200, {"code": 0, "data": {"credit": 100}})).daily_checkin()
        self.assertTrue(r["success"])
        self.assertEqual(r["points"], 100)


class SaveRecordTest(unittest.TestCase):
    """失败结果不写 0 分 success 记录。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="wb_checkin_")
        self.addCleanup(self._tmp.cleanup)
        self.engine = create_engine("sqlite:///" + (Path(self._tmp.name) / "t.db").as_posix())
        Base.metadata.create_all(self.engine)
        self.addCleanup(self.engine.dispose)
        self.Session = sessionmaker(bind=self.engine)

    def _count(self):
        s = self.Session()
        try:
            return s.query(CheckinRecord).count()
        finally:
            s.close()

    def test_failure_writes_nothing(self):
        result = {"daily_checkin": {"success": False, "message": "登录态失效"},
                  "growth_tasks": []}
        with mock.patch.object(checkin_svc, "get_db", lambda: iter([self.Session()])):
            checkin_svc.CheckinService(mock.Mock()).save_checkin_record("acc", result)
        self.assertEqual(self._count(), 0)

    def test_success_writes_record(self):
        result = {"daily_checkin": {"success": True, "points": 100},
                  "growth_tasks": []}
        with mock.patch.object(checkin_svc, "get_db", lambda: iter([self.Session()])):
            checkin_svc.CheckinService(mock.Mock()).save_checkin_record("acc", result)
        s = self.Session()
        try:
            rows = s.query(CheckinRecord).all()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].points, 100)
            self.assertEqual(rows[0].status, "success")
        finally:
            s.close()


class StartCheckinApiTest(unittest.TestCase):
    """API 层：ok=True 但 daily 失败必须 422 + 真实原因。"""

    def setUp(self):
        db = mock.MagicMock()
        db.query.return_value.filter.return_value.first.return_value = object()
        self.db_patch = mock.patch.object(checkin_api, "get_db", lambda: iter([db]))
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

    def _call(self, result):
        with mock.patch("services.checkin_service.run_account_checkin", return_value=result):
            return asyncio.run(checkin_api.start_checkin(
                checkin_api.CheckinRequest(account_id="acc")))

    def test_failed_daily_returns_422_with_reason(self):
        result = {"ok": True, "daily_checkin": {"success": False,
                  "message": "登录态失效，请重新 bind"}, "total_points": 0}
        with self.assertRaises(HTTPException) as ctx:
            self._call(result)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertIn("登录态失效", ctx.exception.detail)

    def test_no_credential_returns_422(self):
        with self.assertRaises(HTTPException) as ctx:
            self._call({"ok": False, "message": "账号无凭据快照"})
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertIn("凭据", ctx.exception.detail)

    def test_real_success_returns_success(self):
        result = {"ok": True, "daily_checkin": {"success": True,
                  "message": "成功领取 100 积分"}, "total_points": 100}
        r = self._call(result)
        self.assertTrue(r["success"])
        self.assertIn("100", r["message"])
        self.assertIs(r["data"], result)


class RefreshUidGuardTest(unittest.TestCase):
    """refresh 不得把其他账号的凭据刷进目标账号。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="wb_refresh_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.snapshot = self.root / "snapshot.info"
        self.auth = self.root / "auth.info"
        self.snapshot.write_text(json.dumps({"account": {"uid": "849f-old"}}), encoding="utf-8")
        self.engine = create_engine("sqlite:///" + (self.root / "t.db").as_posix())
        Base.metadata.create_all(self.engine)
        self.addCleanup(self.engine.dispose)
        self.Session = sessionmaker(bind=self.engine)
        s = self.Session()
        s.add(Account(id="acc", name="my-work", credential_path=str(self.snapshot)))
        s.commit()
        s.close()

    def _refresh(self):
        with mock.patch.object(svc, "get_db", lambda: iter([self.Session()])), \
             mock.patch.object(svc, "find_auth_file", return_value=(str(self.auth), [])), \
             mock.patch.object(svc, "load_session", return_value={"auth": {"accessToken": "x"}}):
            return svc.account_service.refresh_snapshot("acc")

    def test_mismatch_rejected_and_snapshot_untouched(self):
        self.auth.write_text(json.dumps({"account": {"uid": "3773-new"}}), encoding="utf-8")
        r = self._refresh()
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "UID_MISMATCH")
        self.assertEqual(json.loads(self.snapshot.read_text(encoding="utf-8"))["account"]["uid"],
                         "849f-old")

    def test_matching_uid_refreshes_snapshot(self):
        self.auth.write_text(json.dumps({"account": {"uid": "849f-old"}}), encoding="utf-8")
        r = self._refresh()
        self.assertTrue(r["ok"])
        self.assertEqual(self.snapshot.read_text(encoding="utf-8"),
                         self.auth.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
