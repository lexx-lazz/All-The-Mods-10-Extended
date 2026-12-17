"""Pre-generate the ATM10E overworld with Chunky, only while nobody is on.

Runs on the NAS as the systemd service atm10e-pregen (python3, no packages).
Empty for a minute: start or continue the task. Anyone connecting: pause it.
Connections are counted as well as players, so Chunky is already paused while
someone is still on the "Joining" screen.
"""
import json
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

CONTAINER = "minecraft-atm10-extended"
PORT = 25567                 # published on the NAS
INNER_PORT = 25565           # inside the container
DATA = Path("/opt/minecraft-atm10-extended")
CENTER, RADIUS = 0, 4000     # blocks; the square reaches RADIUS each way
POLL = 2                     # seconds
EMPTY_FOR = 60               # seconds without anyone before generating
CHECK_EVERY = 300            # seconds between progress checks


def log(text):
    print(text, flush=True)


class Nas:
    """Everything that touches the real server."""

    def rcon(self, command):
        try:
            out = subprocess.run(["docker", "exec", CONTAINER, "rcon-cli", command],
                                 capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return ""
        return out.stdout.strip() if out.returncode == 0 else ""

    def pid(self):
        """Host pid of the container, 0 while it is down. Changes on a restart."""
        out = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", CONTAINER],
                             capture_output=True, text=True)
        return int(out.stdout.strip() or 0) if out.returncode == 0 else 0

    def players(self):
        """Players online by server-list ping, None if it does not answer."""
        def varint(n):
            out = b""
            while True:
                n, low = n >> 7, n & 0x7F
                out += bytes([low | (0x80 if n else 0)])
                if not n:
                    return out

        def read_varint(f):
            n = 0
            for shift in range(0, 35, 7):
                b = f.read(1)[0]
                n |= (b & 0x7F) << shift
                if not b & 0x80:
                    return n
            raise ValueError("bad varint")

        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=5) as s, s.makefile("rb") as f:
                hello = b"\x00" + varint(767) + b"\x09127.0.0.1" + PORT.to_bytes(2, "big") + b"\x01"
                s.sendall(varint(len(hello)) + hello + b"\x01\x00")
                read_varint(f), read_varint(f)
                return int(json.loads(f.read(read_varint(f)))["players"]["online"])
        except (OSError, ValueError, KeyError, IndexError):
            return None

    def connections(self, pid):
        """Remote ends of open connections to the game port."""
        found = set()
        for name in ("tcp", "tcp6"):
            try:
                lines = Path(f"/proc/{pid}/net/{name}").read_text().splitlines()[1:]
            except OSError:
                continue
            for line in lines:
                _, local, remote, state = line.split()[:4]
                if state == "01" and int(local.split(":")[1], 16) == INNER_PORT:
                    found.add(remote)
        return found

    def task(self):
        """Chunky's saved overworld task as a dict, {} if there is none."""
        try:
            text = (DATA / "config/chunky/tasks/minecraft/overworld.properties").read_text()
        except OSError:
            return {}
        return dict(l.split("=", 1) for l in text.splitlines() if "=" in l and not l.startswith("#"))


class Pregen:
    def __init__(self, nas, clock=time.monotonic):
        self.nas, self.clock = nas, clock
        self.pid = None
        self.reset()

    def reset(self):
        self.state = "unknown"      # unknown | paused | running | held
        self.empty_since = None
        self.seen = set()
        self.next_check = 0

    def ours(self, task):
        try:
            return (float(task["center-x"]) == CENTER and float(task["center-z"]) == CENTER
                    and float(task["radius"]) == RADIUS and task["shape"] == "square")
        except (KeyError, ValueError):
            return False

    def pause(self, why):
        answer = self.nas.rcon("chunky pause")
        if answer:
            self.state = "paused"
            log(f"paused: {why}")

    def run(self):
        task = self.nas.task()
        if self.ours(task) and task.get("cancelled") == "false":
            answer = self.nas.rcon("chunky continue")
        else:
            for command in ("world minecraft:overworld", f"center {CENTER} {CENTER}",
                            f"radius {RADIUS}", "shape square", "quiet 60"):
                if not self.nas.rcon("chunky " + command):
                    return
            answer = self.nas.rcon("chunky start")
            if "confirm" in answer.lower():
                answer = self.nas.rcon("chunky confirm")
        if answer:
            self.state = "running"
            self.next_check = self.clock() + CHECK_EVERY
            log("generating: " + " ".join(answer.split()))

    def check(self):
        self.next_check = self.clock() + CHECK_EVERY
        answer = self.nas.rcon("chunky progress")
        if "No tasks running" in answer:
            # finished, or stopped by hand: either way leave it alone until
            # the next time the server empties
            self.state = "held"
            log("Chunky has no task running any more: finished, or stopped by hand")
        elif answer:
            log(" ".join(answer.split()))

    def step(self):
        pid = self.nas.pid()
        if pid != self.pid:
            self.pid = pid
            self.reset()
        if not pid:
            return
        now = self.nas.connections(pid)
        staying = now & self.seen       # a status ping is gone by the next look
        self.seen = now
        players = self.nas.players()
        if staying or players:
            self.empty_since = None
            if self.state != "paused":
                self.pause(f"{players or 0} playing, {len(staying)} connected")
            return
        if players is None:             # starting up, or too busy to answer
            return
        if self.empty_since is None:
            self.empty_since = self.clock()
        if self.state in ("unknown", "paused") and self.clock() - self.empty_since >= EMPTY_FOR:
            self.run()
        elif self.state == "running" and self.clock() >= self.next_check:
            self.check()


def main():
    nas = Nas()
    pregen = Pregen(nas)

    def stop(*_):
        # nobody would pause it for the next player once this is gone
        if pregen.state == "running":
            pregen.pause("the watcher is stopping")
        sys.exit(0)

    signal.signal(signal.SIGTERM, stop)
    log(f"watching {CONTAINER}: {RADIUS} blocks each way from {CENTER},{CENTER}")
    while True:
        pregen.step()
        time.sleep(POLL)


if __name__ == "__main__":
    main()
