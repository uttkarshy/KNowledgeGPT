"""Synthetic cgroup counters. Never change real memory limits or signal real processes."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import watch


class Watch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.group = Path(tmp.name)
        for ctx in (patch.object(watch, "GROUP", self.group), patch.dict(os.environ, {"RAM": "6G"})):
            ctx.start()
            self.addCleanup(ctx.stop)
        (self.group / "memory.events").write_text("oom 0\noom_kill 0\noom_group_kill 0\n")
        (self.group / "memory.max").write_text(str(6 * 1024**3))
        (self.group / "memory.swap.max").write_text("0")
        (self.group / "cpu.stat").write_text("usage_usec 1000\n")

    def test_invalid_preflight_never_launches(self):
        with patch.object(watch.subprocess, "Popen") as popen:
            for filename, data in [("memory.events", "oom 0\noom_kill 0"),
                                   ("memory.events", "oom 1\noom_kill 0\noom_group_kill 0"),
                                   ("memory.max", "max"), ("memory.swap.max", "1")]:
                path = self.group / filename
                original = path.read_text()
                path.write_text(data)
                with self.subTest(filename=filename), self.assertRaises((KeyError, RuntimeError, ValueError)):
                    watch.run()
                path.write_text(original)
            popen.assert_not_called()

    def test_oom_during_work_stops_child(self):
        def event(_):
            (self.group / "memory.events").write_text("oom 0\noom_kill 1\noom_group_kill 0")
        with patch.object(watch.subprocess, "Popen") as popen, patch("os.killpg") as stop, \
             patch("time.sleep", side_effect=event), redirect_stdout(StringIO()):
            proc = popen.return_value
            proc.poll.return_value = None
            with self.assertRaises(RuntimeError):
                watch.run()
            stop.assert_called_once_with(proc.pid, watch.signal.SIGKILL)
            proc.wait.assert_called_once()

    def test_cpu_delta_and_child_exit_status(self):
        def done():
            (self.group / "cpu.stat").write_text("usage_usec 2001000")
            return 7
        with patch.object(watch.subprocess, "Popen") as popen, patch("os.killpg") as stop, \
             patch("time.monotonic_ns", side_effect=[0, 4000000000]), redirect_stdout(StringIO()) as out:
            proc = popen.return_value
            proc.poll.side_effect = done
            proc.returncode = 7
            self.assertEqual(watch.run(), 7)
            self.assertIn("cpu_seconds=2.000 elapsed=4.000 average_cores=0.500", out.getvalue())
            stop.assert_not_called()


if __name__ == "__main__":
    unittest.main()
