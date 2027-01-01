# STAY — recording storyboard

**Title:** “Your terminal disconnected. Your process didn't.”  
**Format:** asciicast v2, 100×30, dark terminal, green accent, ASCII-only command input  
**Final cast duration:** 63.5 seconds  
**Prompt:** `stay:/demo$`  
**Detach keystroke:** `Ctrl-\` (byte `0x1c`, shown as `^\` in terminal notation)

The recording is driven by `record_demo.py`. Commands are typed at 25–40 ms per
character; pauses below are real wall-clock pauses in the cast. PIDs in output
are dynamic (`<pid>`; the checked-in cast used PID `50`).

---

## Scene 1 — The problem (0:00–0:08.7)

**Marketing objective:** Show a realistic developer workflow: a long-running
process is already running in a normal terminal, outside any session manager.

**On-screen title:** `STAY  01 - A process is already running`

| Time | Action / exact command | Expected output | Pause / keystrokes |
|---|---|---|---|
| 0.0–1.3 | Initial prompt and scene setup | `stay:/demo$` | ~0.4 s initial wait |
| 1.35 | `title "01 - A process is already running"` + `Enter` | Clears screen; green `STAY` + dim `01 - A process is already running` | ~0.7 s after Enter |
| 3.20 | `./worker </dev/null &` + `Enter` | `[1] <pid>` then `[worker:<pid>] started (pid <pid>)` and `[worker] adoption enabled: prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY)` | ~1.0 s |
| 4.80 | `WORKER=$!` + `Enter` | No output; captures background PID | ~0.5 s |
| 5.55 | `kill -0 $WORKER && echo "worker $WORKER is alive"` + `Enter` | `worker <pid> is alive` | ~1.8 s |

**Narration / message:** A process is already running in your terminal. This is
the kind of work you would lose if the terminal went away.

**Transition:** `title "02 - Meet stay"` clears the screen for the product
introduction.

---

## Scene 2 — Meet STAY (0:08.7–0:16.6)

**Marketing objective:** Make the product immediately understandable with its
real CLI surface and an empty session list.

**On-screen title:** `STAY  02 - Meet stay`

| Time | Action / exact command | Expected output | Pause / keystrokes |
|---|---|---|---|
| 8.73 | `title "02 - Meet stay"` + `Enter` | Clears screen; green `STAY` + dim `02 - Meet stay` | ~0.8 s |
| 10.15 | `stay --help` + `Enter` | Full STAY help: usage, `new`/`attach`/`detach`/`list`/`adopt`/`kill`, aliases, and `detach from an attached terminal with Ctrl-\` | ~3.0 s |
| 13.50 | `stay list` + `Enter` | `no running sessions` | ~2.8 s |

**Narration / message:** Meet Stay — detachable terminal sessions with process
adoption. No running sessions yet.

**Transition:** `title "03 - Adopt a running process"` clears the screen.

---

## Scene 3 — The magic feature: adopt a running process (0:16.6–0:33.1)

**Marketing objective:** Demonstrate the differentiator: STAY adopts the
already-running worker process, makes it interactive, and keeps it alive after
detachment.

**On-screen title:** `STAY  03 - Adopt a running process`

| Time | Action / exact command | Expected output | Pause / keystrokes |
|---|---|---|---|
| 16.59 | `title "03 - Adopt a running process"` + `Enter` | Clears screen; green `STAY` + dim `03 - Adopt a running process` | ~0.9 s |
| 18.50 | `stay adopt $WORKER worker` + `Enter` | Attaches to the adopted worker; no banner, terminal is now the session PTY | ~1.8 s |
| 21.01 | `status` + `Enter` (echoed by the adopted process PTY) | `[worker:<pid>] running; uptime <n>s; commands 1` | ~1.7 s |
| 22.95 | `ping` + `Enter` | `pong from pid <pid> (uptime <n>s)` | ~1.7 s |
| ~24.8 | `Ctrl-\` (detach) | Blank line, then `[detached from worker]` and `stay:/demo$` prompt | ~1.4 s |
| 26.21 | `stay list` + `Enter` | `worker	pid=<pid>	attached=0` | ~2.4 s |
| 28.90 | `kill -0 $WORKER && echo "same PID $WORKER is still alive"` + `Enter` | `same PID <pid> is still alive` | ~2.6 s |

**Narration / message:** The process was already running. STAY adopted it with
its original PID, made it interactive, and it stays alive after detach.

**Transition:** `title "04 - Detach, reconnect, replay"` clears the screen.

---

## Scene 4 — Disconnect, reconnect, replay (0:33.1–0:52.1)

**Marketing objective:** Deliver the emotional payoff: attach, detach with the
real keyboard shortcut, verify the session persists, reconnect from a new
terminal, and see recent output replayed from memory.

**On-screen title:** `STAY  04 - Detach, reconnect, replay`

| Time | Action / exact command | Expected output | Pause / keystrokes |
|---|---|---|---|
| 33.10 | `title "04 - Detach, reconnect, replay"` + `Enter` | Clears screen; green `STAY` + dim title | ~0.8 s |
| 34.97 | `stay attach worker` + `Enter` | Replays history: prior `status`/`ping` echo and worker replies from Scene 3 | ~2.8 s |
| ~37.2 | `ping` + `Enter` | `pong from pid <pid> (uptime <n>s)` | ~1.8 s |
| ~40.2 | `Ctrl-\` (detach) | `[detached from worker]`, prompt returns | ~1.3 s |
| 41.54 | `stay list` + `Enter` | `worker	pid=<pid>	attached=0` | ~1.8 s |
| 43.59 | `title "Reconnect from a new terminal"` + `Enter` | Clears screen; green `STAY` + dim `Reconnect from a new terminal` | ~0.8 s |
| 45.43 | `stay attach worker` + `Enter` | Replays accumulated history from both previous attachments, including earlier `ping` reply | ~3.0 s |
| ~48.9 | `status` + `Enter` | `[worker:<pid>] running; uptime <n>s; commands 4` | ~1.6 s |
| ~50.8 | `Ctrl-\` (detach) | `[detached from worker]`, prompt returns | ~1.3 s |

**Narration / message:** Detach with `Ctrl-\`. The process keeps running. Open
a new terminal, attach again, and recent output is replayed from memory.

**Transition:** `outro` clears the screen for the closing product card.

---

## Scene 5 — Conversion (0:52.1–1:03.5)

**Marketing objective:** Leave one memorable product message, the correct
installation paths, and the repository URL.

**Exact command:** `outro` + `Enter` (no arguments; helper defined in `shellrc`)

**On-screen card (actual output):**

```text
  STAY

  Detach. Reattach. Adopt.

  Persistent terminal sessions for Linux.

  Ubuntu / Debian
  curl -fLO https://github.com/nikoshell/stay/releases/download/0.1.0/stay_0.1.0_amd64.deb
  sudo apt-get install ./stay_0.1.0_amd64.deb

  Nix
  nix run github:nikoshell/stay

  https://github.com/nikoshell/stay
```

**Pause:** ~10.5 seconds on the closing card before the recording ends at
63.5 s. The host harness kills the guest/cleans up temporary processes; no
additional commands are shown.

---

## Keystroke reference

| Keystroke | Meaning | Where used |
|---|---|---|
| `Enter` / `\r` | Run typed command; submit line to adopted worker | Every command |
| `Ctrl-\` / `0x1c` | STAY detach from attached client | Three times in Scenes 3–4 |
| Backspace / arrows | Not used | — |

## Visual theme notes

- Terminal size: 100 columns × 30 rows.
- Prompt: green `stay`, blue working directory, literal `$`.
- Scene titles: green bold `STAY`, dim scene label, cleared screen.
- No narration audio; the sequence must be understandable from the terminal
  alone.
- Recommended player: dark background, light monospace text, green accent
  palette. The cast stores ANSI colors from the shell output.
