#!/usr/bin/env python3
"""End-to-end checks for stay: sessions, aliases, resize, detach and adopt."""
import fcntl
import os
import pty
import select
import shutil
import signal
import struct
import subprocess
import sys
import termios
import time

BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("STAY_BIN", "./stay"))
BASE = "/tmp/stay-e2e"
ENV = dict(os.environ, STAY_DIR=BASE + "/sessions", TERM="xterm-256color", SHELL="/bin/bash")
FAILED = []


def check(cond, label):
    if cond:
        print("ok -", label)
    else:
        print("FAIL -", label)
        FAILED.append(label)


def spawn_pty(args, env=ENV):
    master, slave = pty.openpty()
    proc = subprocess.Popen(args, stdin=slave, stdout=slave, stderr=slave,
                            env=env, close_fds=True)
    os.close(slave)
    return proc, master


def read_for(fd, secs=0.7):
    out = b""
    end = time.time() + secs
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            out += data
    return out


def run(*args, timeout=5):
    return subprocess.run([BIN, *args], env=ENV, capture_output=True,
                          text=True, timeout=timeout)


def cleanup():
    if os.path.isdir(BASE + "/sessions"):
        r = run("list")
        for line in r.stdout.splitlines():
            name = line.split("\t")[0].strip()
            if name:
                try:
                    run("kill", name)
                except Exception:
                    pass


def test_sessions():
    shutil.rmtree(BASE, ignore_errors=True)
    p, fd = spawn_pty([BIN, "new", "work"])
    out = read_for(fd, 1.2)
    check(b"$" in out or b"#" in out, "new session produces a shell prompt")
    r = run("-l")
    check(r.returncode == 0 and "work\t" in r.stdout and "attached=1" in r.stdout,
          "list shows attached session")

    os.write(fd, b"echo STAY_$((20+22))\r")
    out = read_for(fd, 0.8)
    check(b"STAY_42" in out, "input reaches child shell")

    # second client shares output and receives history replay
    p2, fd2 = spawn_pty([BIN, "attach", "work"])
    out2 = read_for(fd2, 0.8)
    check(b"STAY_42" in out2, "second client receives history replay")
    os.write(fd2, b"echo SECOND\r")
    check(b"SECOND" in read_for(fd, 0.8), "first client sees second client input")
    check(b"SECOND" in read_for(fd2, 0.8), "second client sees its output")
    os.write(fd2, b"\x1c")
    read_for(fd2, 0.4)
    p2.wait(timeout=3)
    os.close(fd2)
    check(run("list").stdout.count("attached=1") == 1, "detach leaves only first client")

    # resize propagates to child
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 31, 101, 0, 0))
    time.sleep(0.3)
    os.write(fd, b"stty size\r")
    out = read_for(fd, 0.8)
    check(b"31 101" in out, "terminal resize reaches child")

    # detach by key, then reattach
    os.write(fd, b"\x1c")
    read_for(fd, 0.4)
    p.wait(timeout=3)
    os.close(fd)
    r = run("list")
    check("work\t" in r.stdout and "attached=0" in r.stdout, "detach keeps session running")

    p, fd = spawn_pty([BIN, "attach", "work"])
    out = read_for(fd, 0.8)
    check(b"SECOND" in out, "reattach replays history")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)

    # detach command from inside the session
    p, fd = spawn_pty([BIN, "attach", "work"])
    read_for(fd, 0.6)
    os.write(fd, f"{BIN} detach\r".encode())
    read_for(fd, 0.8)
    try:
        p.wait(timeout=3)
        detached = True
    except subprocess.TimeoutExpired:
        p.kill()
        detached = False
    os.close(fd)
    check(detached, "stay detach detaches attached client")
    check("attached=0" in run("list").stdout, "stay detach keeps session alive")

    r = run("kill", "work")
    check(r.returncode == 0 and "killed" in r.stdout, "kill stops session")
    time.sleep(0.2)
    check("work\t" not in run("list").stdout, "killed session disappears")


def test_replay_filter():
    p, fd = spawn_pty([BIN, "new", "replay"])
    read_for(fd, 1.0)
    os.write(fd, b"printf 'Q\\033[?69$pZ\\n'\r")
    out = read_for(fd, 0.8)
    check(b"\x1b[?69$p" in out, "live terminal queries reach the attached client")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)

    p2, fd2 = spawn_pty([BIN, "attach", "replay"])
    out2 = read_for(fd2, 0.9)
    check(b"\x1b[?69$p" not in out2, "history replay strips terminal queries")
    check(b"QZ" in out2, "history replay keeps normal output")
    os.write(fd2, b"\x1c")
    read_for(fd2, 0.3)
    p2.wait(timeout=3)
    os.close(fd2)
    check(run("kill", "replay").returncode == 0, "replay session kill")


def test_response_input_filter():
    p, fd = spawn_pty([BIN, "new", "filt"])
    read_for(fd, 1.0)
    os.write(fd, b"\x1b[6;35;116;770;1276t")
    time.sleep(0.2)
    os.write(fd, b"echo CLEAN\r")
    out = read_for(fd, 0.8)
    check(b"1276t" not in out, "late terminal replies are not echoed by the shell")
    check(b"CLEAN" in out, "shell still accepts input after a filtered terminal reply")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)
    check(run("kill", "filt").returncode == 0, "response filter session kill")


def test_command_session():
    p, fd = spawn_pty([BIN, "new", "cmds", "sleep", "30"])
    out = read_for(fd, 1.2)
    check(b"sleep 30" in out, "command is injected into the session shell")
    os.write(fd, b"\x1a")
    out = read_for(fd, 0.8)
    check(b"Stopped" in out, "Ctrl-Z stops the command")
    check(b"$" in out or b"#" in out, "Ctrl-Z returns to the session shell prompt")
    os.write(fd, b"fg\r")
    read_for(fd, 0.5)
    r = subprocess.run(["pgrep", "-x", "sleep"], capture_output=True, text=True)
    check(r.returncode == 0, "fg resumes the stopped command")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)
    check(run("kill", "cmds").returncode == 0, "command session kill")


def test_aliases():
    p, fd = spawn_pty([BIN])
    out = read_for(fd, 1.0)
    check(b"$" in out or b"#" in out, "bare stay opens default session")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)
    r = run("-d", "default")
    check(r.returncode == 0 and "detached default" in r.stdout, "alias -d detaches default")
    r = run("-l")
    check("default\t" in r.stdout, "alias -l lists default")
    check(run("kill", "default").returncode == 0, "default session kill")
    check(run("attach", "missing").returncode != 0, "attach missing session fails")
    check(run("adopt", "not-a-pid").returncode != 0, "adopt invalid pid fails")


TARGET = r'''
import ctypes, sys, time
ctypes.CDLL(None).prctl(0x59616d61, ctypes.c_ulong(0xffffffffffffffff), 0, 0, 0)
print("READY", flush=True)
while True:
    try:
        line = sys.stdin.readline()
    except Exception:
        line = ""
    if line:
        print("ECHO:" + line.strip(), flush=True)
    else:
        time.sleep(0.05)
'''


def test_adopt(mode):
    target_path = BASE + "/target.py"
    with open(target_path, "w") as f:
        f.write(TARGET)
    kwargs = dict(stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                  stderr=subprocess.PIPE)
    if mode == "session_leader":
        kwargs["start_new_session"] = True
    else:
        kwargs["process_group"] = 0
    t = subprocess.Popen([sys.executable, target_path], **kwargs)
    ready = t.stdout.readline()
    check(ready.strip() == b"READY", f"adopt target ready ({mode})")
    p, fd = spawn_pty([BIN, "-a", str(t.pid)])
    read_for(fd, 0.8)
    os.write(fd, b"hello adopted\n")
    out = read_for(fd, 1.0)
    check(b"ECHO:hello adopted" in out, f"adopted process reads/writes pty ({mode})")
    r = run("list")
    check(f"adopt-{t.pid}\t" in r.stdout, f"adopt session listed ({mode})")
    os.write(fd, b"\x1c")
    read_for(fd, 0.3)
    p.wait(timeout=3)
    os.close(fd)
    r = run("kill", f"adopt-{t.pid}")
    check(r.returncode == 0, f"adopt session kill ({mode})")
    try:
        t.wait(timeout=2)
    except subprocess.TimeoutExpired:
        t.kill()
    for stream in (t.stdin, t.stdout, t.stderr):
        if stream:
            stream.close()


def main():
    try:
        test_sessions()
        test_replay_filter()
        test_response_input_filter()
        test_command_session()
        test_aliases()
        test_adopt("session_leader")
        test_adopt("pgrp_leader")
    finally:
        cleanup()
        shutil.rmtree(BASE, ignore_errors=True)
    if FAILED:
        print(f"{len(FAILED)} failure(s): {FAILED}")
        return 1
    print("all e2e checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
