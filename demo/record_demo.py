#!/usr/bin/env python3
"""Record the STAY asciinema demo by driving a real terminal.

Asciinema runs in --headless mode and records the terminal byte stream produced
by this script. The script drives either:
  * an already-booted QEMU guest over its serial PTY (serial mode), or
  * a local interactive bash PTY (local mode).

Every command is typed with realistic delays into a real shell; nothing is
fabricated. Ctrl-\\ is delivered directly to the stay client (not intercepted
by asciinema's interactive pause key, because asciinema is headless here).
"""
import argparse
import fcntl
import os
import pty
import shlex
import select
import signal
import struct
import subprocess
import sys
import termios
import threading
import time
import tty

TITLE = "STAY — Your work doesn't have to stay connected."
COLS, ROWS = 100, 30


def write_all(fd, data):
    while data:
        n = os.write(fd, data)
        data = data[n:]


def set_winsize(fd):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))


def wait_for_serial_prompt(serial_path, timeout=25.0):
    """Ensure the already-booted guest shell is responsive before recording."""
    fd = os.open(serial_path, os.O_RDWR | os.O_NOCTTY)
    tty.setraw(fd)
    set_winsize(fd)
    deadline = time.time() + timeout
    buf = b""
    last_nudge = 0.0
    try:
        while time.time() < deadline:
            if time.time() - last_nudge > 0.5:
                try:
                    write_all(fd, b"\r")
                except OSError:
                    pass
                last_nudge = time.time()
            r, _, _ = select.select([fd], [], [], 0.1)
            if r:
                try:
                    chunk = os.read(fd, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                buf += chunk
                if b"stay" in buf and (b"$ " in buf or b"# " in buf):
                    return True
    finally:
        os.close(fd)
    raise RuntimeError(f"guest prompt did not appear; tail={buf[-600:]!r}")


class TerminalDriver:
    """A minimal terminal: output is echoed to stdout (recorded), input is typed."""

    def __init__(self, fd):
        self.fd = fd
        self.output = bytearray()
        self.lock = threading.Lock()
        self.stop = False
        self.reader = threading.Thread(target=self._pump, daemon=True)
        self.reader.start()

    def _pump(self):
        while not self.stop:
            try:
                r, _, _ = select.select([self.fd], [], [], 0.05)
            except (OSError, ValueError):
                break
            if not r:
                continue
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                break
            if not data:
                break
            with self.lock:
                self.output += data
            write_all(1, data)  # asciinema records this byte stream

    def wait_for(self, needle, timeout=8.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self.lock:
                if needle in self.output:
                    return True
            time.sleep(0.02)
        return False

    def type_text(self, text, delay=0.028):
        for ch in text:
            os.write(self.fd, ch.encode())
            time.sleep(delay)

    def command(self, text, delay=0.028, settle=0.6):
        if os.environ.get("DEMO_DEBUG"):
            sys.stderr.write(f"[{time.time():.2f}] CMD {text!r}\n")
        self.type_text(text, delay=delay)
        os.write(self.fd, b"\r")
        time.sleep(settle)

    def key(self, byte, settle=0.35):
        os.write(self.fd, byte)
        time.sleep(settle)

    def close(self):
        self.stop = True
        self.reader.join(timeout=1)


def run_storyboard(d):
    """Timed ~65 second storyboard. Keep in sync with recording-script.md."""
    time.sleep(0.35)

    # Scene 1 — The problem: a process already running outside stay.
    d.command('title "01 - A process is already running"', settle=0.7)
    d.command("./worker </dev/null &", settle=1.0)
    d.command("WORKER=$!", settle=0.5)
    d.command('kill -0 $WORKER && echo "worker $WORKER is alive"', settle=1.8)

    # Scene 2 — Meet stay.
    d.command('title "02 - Meet stay"', settle=0.8)
    d.command("stay --help", delay=0.032, settle=3.0)
    d.command("stay list", delay=0.032, settle=2.8)

    # Scene 3 — Adopt an already-running process.
    d.command('title "03 - Adopt a running process"', settle=0.9)
    d.command("stay adopt $WORKER worker", settle=1.8)
    d.command("status", delay=0.04, settle=1.7)
    d.command("ping", delay=0.04, settle=1.7)
    d.key(b"\x1c", settle=1.4)  # Ctrl-\ detach
    d.command("stay list", delay=0.032, settle=2.4)
    d.command('kill -0 $WORKER && echo "same PID $WORKER is still alive"',
              settle=2.6)

    # Scene 4 — Detach, reconnect, replay.
    d.command('title "04 - Detach, reconnect, replay"', settle=0.8)
    d.command("stay attach worker", settle=2.8)
    d.command("ping", delay=0.04, settle=1.8)
    d.key(b"\x1c", settle=1.3)  # Ctrl-\ detach
    d.command("stay list", settle=1.8)
    d.command('title "Reconnect from a new terminal"', settle=0.8)
    d.command("stay attach worker", settle=3.0)
    d.command("status", delay=0.04, settle=1.6)
    d.key(b"\x1c", settle=1.3)  # Ctrl-\ detach

    # Scene 5 — Conversion card.
    d.command("outro", delay=0.05, settle=0.4)
    time.sleep(10.5)


def drive_serial(serial_path):
    fd = os.open(serial_path, os.O_RDWR | os.O_NOCTTY)
    tty.setraw(fd)
    set_winsize(fd)
    d = TerminalDriver(fd)
    try:
        # Ask for a fresh prompt on the already-booted guest shell.
        d.key(b"\r", settle=0.35)
        d.wait_for(b"$ ", timeout=5.0)
        run_storyboard(d)
        time.sleep(0.2)
    finally:
        d.close()
        os.close(fd)
    return 0


def drive_local(workdir, stay_dir, shellrc):
    env = os.environ.copy()
    env.update({
        "TERM": "xterm-256color",
        "SHELL": "/bin/bash",
        "HOME": workdir,
        "STAY_DIR": stay_dir,
        "HISTFILE": "/dev/null",
    })
    local_rc = os.path.join(workdir, ".stay-demo-rc")
    with open(local_rc, "w") as f:
        f.write(open(shellrc).read())
    master, slave = pty.openpty()
    set_winsize(slave)

    def child_setup():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)

    proc = subprocess.Popen(
        ["bash", "--noprofile", "--rcfile", local_rc, "-i"],
        stdin=slave, stdout=slave, stderr=slave,
        cwd=workdir, env=env, preexec_fn=child_setup, close_fds=True,
    )
    os.close(slave)
    d = TerminalDriver(master)
    try:
        if not d.wait_for(b"stay", timeout=5.0):
            raise RuntimeError("local shell prompt did not appear")
        run_storyboard(d)
        time.sleep(0.2)
    finally:
        d.close()
        try:
            os.close(master)
        except OSError:
            pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "serial"])
    ap.add_argument("--serial", metavar="SERIAL_PTY")
    ap.add_argument("--workdir")
    ap.add_argument("--stay-dir")
    ap.add_argument("--shellrc")
    ap.add_argument("--cast", default="demo.cast")
    ap.add_argument("--drive-serial", metavar="SERIAL_PTY")
    ap.add_argument("--drive-local", action="store_true")
    args = ap.parse_args()

    if args.drive_serial:
        return drive_serial(args.drive_serial)
    if args.drive_local:
        if not (args.workdir and args.stay_dir and args.shellrc):
            ap.error("--drive-local requires --workdir --stay-dir --shellrc")
        return drive_local(args.workdir, args.stay_dir, args.shellrc)

    cast_path = os.path.abspath(args.cast)
    if os.path.exists(cast_path):
        os.unlink(cast_path)
    if not args.mode:
        ap.error("--mode is required")

    if args.mode == "serial":
        if not args.serial:
            ap.error("--serial is required in serial mode")
        wait_for_serial_prompt(args.serial)
        child_cmd = shlex.join([sys.executable, os.path.abspath(__file__),
                                "--drive-serial", args.serial])
        cwd = "/"
        env = os.environ.copy()
    else:
        if not (args.workdir and args.stay_dir):
            ap.error("--workdir and --stay-dir are required in local mode")
        shellrc = args.shellrc or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "shellrc")
        child_cmd = shlex.join([sys.executable, os.path.abspath(__file__),
                                "--drive-local", "--workdir", args.workdir,
                                "--stay-dir", args.stay_dir,
                                "--shellrc", shellrc])
        cwd = args.workdir
        env = os.environ.copy()

    asciinema_cmd = [
        "asciinema", "rec", "-q", "--headless", "--overwrite",
        "-f", "asciicast-v2",
        "--window-size", f"{COLS}x{ROWS}",
        "--title", TITLE,
        "--command", child_cmd,
        cast_path,
    ]
    result = subprocess.run(asciinema_cmd, cwd=cwd, env=env,
                            stdin=subprocess.DEVNULL)
    if result.returncode != 0:
        raise SystemExit(f"asciinema failed with status {result.returncode}")
    if not os.path.exists(cast_path) or os.path.getsize(cast_path) < 100:
        raise SystemExit("recording failed: cast file missing or empty")
    print(f"recorded {cast_path} ({os.path.getsize(cast_path)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
