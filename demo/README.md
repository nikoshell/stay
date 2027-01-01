# STAY demo recording kit

**Working title:** “Your terminal disconnected. Your process didn't.”

This directory contains a reproducible asciinema demo for
[STAY](https://github.com/nikoshell/stay), a persistent terminal session
manager for Linux. The recording tells a short story instead of walking through
every flag:

1. A long-running process is already running outside STAY.
2. `stay --help` and `stay list` introduce the tool.
3. `stay adopt` takes over the already-running process.
4. The session is detached with `Ctrl-\`, reattached from a new terminal, and
   recent output is replayed from memory.
5. A closing card gives the product message and install commands.

## Demo concept

**Tagline:** *Detach. Reattach. Adopt.*  
**Emotional message:** *Your terminal disconnected. Your process didn't.*

The demo is intentionally silent and watchable without narration: every claim
is shown by a real command and real output. The visual language is a dark
terminal with a clean green-accented prompt, 100×30 cells, and minimal title
cards.

## Target audience

- Linux developers and backend engineers
- DevOps / SRE engineers working over SSH
- Open-source maintainers running long-lived terminal jobs
- Anyone looking for a lighter, scriptable alternative to a full terminal
  multiplexer for detach/reattach workflows

## Marketing objective

Make a developer understand STAY's value within the first 20 seconds, remember
the process-adoption differentiator, and reach the install command at the end
with enough technical credibility to try it.

## Files

| File | Purpose |
|---|---|
| `demo.cast` | Final 63.5-second asciicast v2 recording |
| `demo.sh` | Validates dependencies and records the demo reproducibly |
| `record_demo.py` | Terminal driver used by `demo.sh` |
| `recording-script.md` | Full timed storyboard with exact commands and output |
| `demo-short.md` | Condensed 30-second cut for social/README promotion |
| `marketing-copy.md` | SEO title, description, launch copy, keywords, CTA |
| `shellrc` | Presentation prompt and title/outro helpers |
| `worker.c` | Demo long-running process; opts in to ptrace adoption |
| `guest-init.c` | Init program for the isolated QEMU recording fallback |

## Prerequisites

For normal local recording on Linux x86-64:

- Linux x86-64 with working `AF_UNIX` sockets
- `stay` installed on `PATH`, or the built `./stay` binary in the repo root, or
  `STAY_BIN=/path/to/stay`
- `asciinema` 3.x (`asciinema rec --headless` and `--command`)
- `bash`, `python3`, `cc` (C compiler)
- A writable temporary directory

For the isolated QEMU fallback (`--qemu`, also selected automatically if the
host sandbox blocks `AF_UNIX` sockets):

- `qemu-system-x86_64`
- A readable Linux x86-64 kernel image (auto-detected from
  `/run/current-system/kernel`, `/boot/kernels/*-bzImage`, `/boot/vmlinuz*`, or
  set `STAY_DEMO_KERNEL`)
- `cpio`, `gzip`

The included `demo.cast` was recorded inside an isolated QEMU Linux guest on
x86-64 because the authoring sandbox blocked `AF_UNIX` socket creation. This
does not weaken the host sandbox: STAY, Bash, the worker, and the kernel all run
inside the guest.

## How to run the demo

From the repository root:

```sh
./demo/demo.sh
```

The script auto-selects local recording when `AF_UNIX` sockets work, otherwise
it uses the isolated QEMU guest. Force a mode with:

```sh
./demo/demo.sh --local    # normal Linux host with working AF_UNIX
./demo/demo.sh --qemu     # isolated QEMU guest
```

The recording is written to `demo/demo.cast`.

To watch it:

```sh
asciinema play demo/demo.cast
```

## Reproducing the recording

```sh
# from the repository root
./demo/demo.sh --qemu
```

What `demo.sh` does:

1. Validates `stay`, `asciinema`, `python3`, `bash`, and `cc`.
2. Compiles `worker.c` (the already-running process).
3. In QEMU mode, builds a minimal initramfs containing Bash, STAY, the worker,
   and `guest-init.c`, boots it, and records over the serial console.
4. Runs `record_demo.py` under `asciinema rec --headless` at 100×30.
5. Cleans up the QEMU guest, temporary files, and any local demo processes on
   exit or error.

With a normal local Linux environment, `./demo/demo.sh --local` creates a
temporary `STAY_DIR`, starts an interactive Bash shell in a PTY, and drives the
same storyboard.

## Process adoption and permissions

STAY's `stay adopt <pid>` uses Linux `ptrace` to move an existing process onto a
new PTY. On x86-64 Linux:

- The target must be owned by the same user.
- `ptrace` must be permitted.
- With Yama `kernel.yama.ptrace_scope=1` (common default), a process cannot
  trace a sibling without extra permission.
- The demo's `worker.c` calls
  `prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY)` at startup. This is the target
  opting in, as documented in STAY's README, so `stay adopt` works while
  `ptrace_scope` remains at `1`. No sysctl or kernel setting is changed.
- Adoption is Linux x86-64 only. STAY redirects descriptors `0`–`2`, and
  refuses targets that share their process group with another process.

## Accuracy and limitations

The demo shows verified STAY 0.1.0 behavior:

- Sessions survive terminal disconnect, **not a system reboot**.
- Output replay history is in memory (up to 1 MiB per session) and is **not**
  permanent storage; it disappears when the session ends.
- The detach key is fixed to `Ctrl-\`.
- Adoption works only on Linux x86-64 and is subject to the ptrace permission
  rules above.
- Only descriptors `0`–`2` are redirected during adoption; extra descriptors
  pointing at the old terminal are untouched.
- The demo's `status` / `ping` replies come from the real adopted `worker`
  process, not a mock of STAY output.
