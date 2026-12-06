import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from obelisco.session import SessionLease, SessionState, controlled_session, session_status
from obelisco.telemetry import SensorError
from obelisco.cli import main

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.marker = Path(self.temp.name)/"session.lock"
        self.lease = SessionLease(self.marker)
        self.log = Mock()
        self.process = Mock()
        self.process.poll.return_value = 0
        self.preflight = Mock()
        self.launch = Mock(return_value=self.process)
        self.monitor = Mock(return_value=0)
        self.stop = Mock()

    def run_session(self):
        return controlled_session(self.log, self.preflight, self.launch,
                                  self.monitor, self.stop, self.lease)

    def events(self):
        return [c.kwargs["event"] for c in self.log.record.call_args_list]

    def test_normal(self):
        self.assertEqual(self.run_session(),0)
        self.assertEqual(self.events(),["state_preflight","state_authorized","state_starting",
                                      "state_running","state_stopping","state_stopped"])
        self.stop.assert_called_once_with(self.process)
        self.assertFalse(self.marker.exists())

    def test_invalid_state(self):
        with self.assertRaises(ValueError):
            SessionState(self.log).move("running")

    def test_exclusion(self):
        self.lease.acquire()
        with self.assertRaises(ValueError):
            SessionLease(self.marker).acquire()
        self.assertTrue(session_status(self.marker)["marker_present"])
        with self.assertRaises(ValueError):
            self.run_session()
        self.launch.assert_not_called()
        self.lease.release()
        self.assertFalse(session_status(self.marker)["marker_present"])

    def test_preflight_failure(self):
        self.preflight.side_effect=SensorError("invalid")
        with self.assertRaises(SensorError):
            self.run_session()
        self.launch.assert_not_called()
        self.assertEqual(self.events()[-1],"state_failed")
        self.assertFalse(self.marker.exists())

    def test_launch_uncertainty(self):
        self.launch.side_effect=OSError("launch")
        with self.assertRaises(OSError):
            self.run_session()
        self.assertEqual(self.events()[-1],"state_unknown")
        self.assertTrue(self.marker.exists())

    def test_monitor_failure(self):
        self.monitor.side_effect=OSError("disk")
        with self.assertRaises(OSError):
            self.run_session()
        self.stop.assert_called_once_with(self.process)
        self.assertEqual(self.events()[-1],"state_failed")
        self.assertFalse(self.marker.exists())

    def test_interrupt(self):
        self.monitor.side_effect=KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.run_session()
        self.stop.assert_called_once_with(self.process)
        self.assertFalse(self.marker.exists())

    def test_safety_result(self):
        self.monitor.return_value=3
        self.assertEqual(self.run_session(),3)
        self.assertFalse(self.marker.exists())

    def test_unconfirmed_exit(self):
        self.process.poll.return_value=None
        with self.assertRaises(RuntimeError):
            self.run_session()
        self.assertEqual(self.events()[-1],"state_unknown")
        self.assertTrue(self.marker.exists())

    def test_stop_failure(self):
        self.stop.side_effect=OSError("stop")
        with self.assertRaises(OSError):
            self.run_session()
        self.assertTrue(self.marker.exists())

    def test_log_failure_still_stops(self):
        def record(*args,**kwargs):
            if kwargs["event"]=="state_stopping":
                raise OSError("disk")
        self.log.record.side_effect=record
        with self.assertRaises(OSError):
            self.run_session()
        self.stop.assert_called_once_with(self.process)
        self.assertFalse(self.marker.exists())

    def test_ownership(self):
        self.lease.acquire()
        self.marker.write_text('{"token":"other"}',encoding="utf-8")
        with self.assertRaises(ValueError):
            self.lease.release()
        self.assertTrue(self.marker.exists())

    @patch("obelisco.session.session_status",return_value={"operational_authorization":False})
    @patch("obelisco.engine.subprocess.Popen")
    def test_status_read_only(self,popen,status):
        self.assertEqual(main(["session-status"]),0)
        popen.assert_not_called()
        status.assert_called_once()
