"""TASK-0052: port registry / bind-first tests. No real registry is touched."""
import json
import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import config
from services import port_registry as pr


class PortRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "port.json"

    def _free_port(self) -> int:
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.bind(("0.0.0.0", 0))
        port = probe.getsockname()[1]
        probe.close()
        return port

    def test_default_ports_are_dedicated_range(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(config.PORT_ENV, None)
            ports, strict = pr.candidate_ports()
        self.assertEqual(ports[0], 8010)
        self.assertTrue(all(8010 <= p <= 8029 for p in ports))
        self.assertFalse(strict)

    def test_manual_port_is_strict(self):
        with mock.patch.dict(os.environ, {config.PORT_ENV: "8123"}):
            ports, strict = pr.candidate_ports()
        self.assertEqual(ports, [8123])
        self.assertTrue(strict)

    def test_invalid_manual_port_rejected(self):
        with mock.patch.dict(os.environ, {config.PORT_ENV: "not-a-port"}):
            with self.assertRaises(ValueError):
                pr.candidate_ports()

    def test_bind_skips_occupied_port(self):
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.bind(("0.0.0.0", 0))
        blocker.listen(1)
        self.addCleanup(blocker.close)
        busy = blocker.getsockname()[1]
        free = self._free_port()
        while free == busy:
            free = self._free_port()

        sock, port = pr.bind_first_available([busy, free])
        self.addCleanup(sock.close)
        self.assertEqual(port, free)
        # A successful bind must already accept connections (no TOCTOU window).
        probe = socket.create_connection(("127.0.0.1", port), timeout=2)
        probe.close()

    def test_bind_all_busy_raises(self):
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.bind(("0.0.0.0", 0))
        blocker.listen(1)
        self.addCleanup(blocker.close)
        busy = blocker.getsockname()[1]
        with self.assertRaises(pr.PortUnavailable):
            pr.bind_first_available([busy, busy])

    def test_write_then_read_roundtrip(self):
        written = pr.write_port_file(8123, self.path)
        self.assertEqual(written, self.path)
        data = pr.read_port_file(self.path)
        self.assertEqual(data["service"], "workbuddy-multi-account")
        self.assertEqual(data["port"], 8123)
        self.assertEqual(data["url"], "http://127.0.0.1:8123/")
        self.assertEqual(data["health"], "http://127.0.0.1:8123/health")
        self.assertEqual(data["pid"], os.getpid())

    def test_write_leaves_no_temp_file(self):
        pr.write_port_file(8123, self.path)
        leftovers = [p.name for p in self.path.parent.glob("*.tmp")]
        self.assertEqual(leftovers, [])

    def test_read_rejects_foreign_service(self):
        data = {"schema": 1, "service": "french-learner", "port": 8001,
                "url": "http://127.0.0.1:8001/", "health": "http://127.0.0.1:8001/health"}
        self.path.write_text(json.dumps(data), encoding="utf-8")
        self.assertIsNone(pr.read_port_file(self.path))

    def test_read_rejects_old_schema_and_corruption(self):
        good = {"schema": 1, "service": "workbuddy-multi-account", "port": 8010,
                "url": "http://127.0.0.1:8010/", "health": "http://127.0.0.1:8010/health"}
        bad = dict(good, schema=99)
        self.path.write_text(json.dumps(bad), encoding="utf-8")
        self.assertIsNone(pr.read_port_file(self.path))
        self.path.write_text("{broken json", encoding="utf-8")
        self.assertIsNone(pr.read_port_file(self.path))
        self.assertIsNone(pr.read_port_file(self.path.parent / "missing.json"))

    def test_clear_respects_expected_pid(self):
        pr.write_port_file(8123, self.path)
        self.assertFalse(pr.clear_port_file(self.path, expected_pid=os.getpid() + 1))
        self.assertTrue(self.path.exists())
        self.assertTrue(pr.clear_port_file(self.path, expected_pid=os.getpid()))
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
