"""The Chunky watcher must never generate while someone is on."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nas_pregen as np


class FakeNas:
    def __init__(self):
        self.sent, self.online, self.conns, self.up, self.saved = [], 0, set(), 100, {}
        self.progress, self.start = "[Chunky] Task running: 5%", "[Chunky] Task started"

    def rcon(self, command):
        self.sent.append(command)
        return {"chunky progress": self.progress, "chunky start": self.start}.get(command, "ok")

    def pid(self): return self.up
    def players(self): return self.online
    def connections(self, pid): return set(self.conns)
    def task(self): return self.saved


class PregenTest(unittest.TestCase):
    def setUp(self):
        self.now, self.nas = 0, FakeNas()
        self.p = np.Pregen(self.nas, clock=lambda: self.now)
        log, np.log = np.log, lambda text: None
        self.addCleanup(setattr, np, "log", log)

    def run_for(self, seconds):
        for _ in range(seconds // np.POLL):
            self.p.step()
            self.now += np.POLL

    def test_waits_a_minute_then_starts_the_right_area(self):
        self.run_for(58)
        self.assertEqual(self.nas.sent, [])
        self.run_for(6)
        for c in ("chunky center 0 0", f"chunky radius {np.RADIUS}", "chunky start"):
            self.assertIn(c, self.nas.sent)

    def test_player_online_pauses_once_and_blocks_start(self):
        self.nas.online = 3
        self.run_for(600)
        self.assertEqual(self.nas.sent, ["chunky pause"])

    def test_joining_player_pauses_before_they_count_as_online(self):
        self.run_for(70)
        self.nas.sent.clear()
        self.nas.conns = {"A"}
        self.run_for(4)
        self.assertEqual(self.nas.sent, ["chunky pause"])

    def test_status_pings_do_not_pause(self):
        self.run_for(70)
        self.nas.sent.clear()
        for i in range(20):
            self.nas.conns = {f"ping{i}"}
            self.run_for(2)
        self.assertNotIn("chunky pause", self.nas.sent)

    def test_continues_a_saved_task(self):
        self.nas.saved = {"center-x": "0.0", "center-z": "0.0", "radius": f"{np.RADIUS}.0",
                          "shape": "square", "cancelled": "false"}
        self.run_for(70)
        self.assertEqual(self.nas.sent, ["chunky continue"])

    def test_confirms_over_an_old_task(self):
        self.nas.start = "[Chunky] type chunky confirm"
        self.run_for(70)
        self.assertEqual(self.nas.sent[-1], "chunky confirm")

    def test_finished_task_is_left_alone(self):
        self.run_for(70)
        self.nas.progress = "[Chunky] No tasks running."
        self.run_for(np.CHECK_EVERY + 10)
        self.nas.sent.clear()
        self.run_for(1200)
        self.assertEqual(self.nas.sent, [])

    def test_resumes_after_a_server_restart(self):
        self.run_for(70)
        self.nas.up = 0
        self.run_for(20)
        self.nas.sent.clear()
        self.nas.up, self.nas.online = 200, None
        self.run_for(120)
        self.assertEqual(self.nas.sent, [])
        self.nas.online = 0
        self.run_for(70)
        self.assertIn("chunky start", self.nas.sent)

    def test_failed_pause_is_retried(self):
        self.nas.rcon = lambda c: self.nas.sent.append(c) or ""
        self.nas.online = 1
        self.run_for(6)
        self.assertEqual(self.nas.sent, ["chunky pause"] * 3)


if __name__ == "__main__":
    unittest.main()
