<div align="center">

# stay

### Persistent terminal sessions for Linux, written in Blood

Detach without losing your work. Re-attach from anywhere. Adopt processes that are already running.

[![CI](https://github.com/nikoshell/stay/actions/workflows/ci.yml/badge.svg)](https://github.com/nikoshell/stay/actions/workflows/ci.yml)
[![GitHub stars](https://img.shields.io/github/stars/nikoshell/stay?style=flat-square&logo=github)](https://github.com/nikoshell/stay/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/nikoshell/stay?style=flat-square)](https://github.com/nikoshell/stay/issues)
[![GitHub last commit](https://img.shields.io/github/last-commit/nikoshell/stay?style=flat-square)](https://github.com/nikoshell/stay/commits)
[![Built with Blood](https://img.shields.io/badge/built%20with-Blood-ff5c8a?style=flat-square)](https://blood-lang.org/)
[![Platform](https://img.shields.io/badge/platform-Linux%20x86--64-2496ed?style=flat-square&logo=linux&logoColor=white)](#requirements)
[![Version](https://img.shields.io/badge/version-0.1.0-2496ed?style=flat-square)](https://github.com/nikoshell/stay/releases/tag/0.1.0)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square)](#contributing)

[Features](#features) · [Quick start](#quick-start) · [Usage](#usage) · [How it works](#how-it-works) · [Adoption](#adopting-a-running-process) · [Troubleshooting](#troubleshooting) · [Development](#development)

<img src="demo.gif" alt="STAY demo — adopt a running process, detach, reattach, and replay output" width="820">

</div>

---

`stay` keeps terminal programs alive after you disconnect, lets you re-attach
from another terminal, and can move an already running process onto a new
pseudo-terminal and manage it like a session — all from one small CLI.

If you want a terminal session manager that is lightweight, scriptable, and
handles both **detach/reattach** and **process adoption**, `stay` is for you.

## Features

- **Sessions that survive disconnects** — close the terminal, log out, or walk away.
- **Attach and detach on demand** — leave a session with `Ctrl-\` and come back later.
- **Multiple clients per session** — attach from more than one terminal at once.
- **History replay on attach** — recent output (up to 1 MiB) is restored when you reconnect.
- **Running process adoption** — move an existing process under a `stay` session with `stay adopt`.
- **Normal shell job control** — commands run in an interactive session shell, so `Ctrl-Z`, `jobs`, and `fg` work as expected.
- **Terminal resize forwarding** — resizing your terminal resizes the session PTY.
- **Private by default** — session sockets live in a `0700` directory and only accept your local user.
- **Zero configuration** — no config file, no daemon service, no dependencies at runtime beyond libc.
- **Written in Blood** — a fast, memory-safe language with typed effects and a small footprint.

## Quick start

### Requirements

- Linux x86-64
- [Blood](https://blood-lang.org/) 0.0.30 toolchain
- Clang 16+ (used by Blood for native builds)

### Ubuntu / Debian (APT)

Add the signed APT repository, then install:

```sh
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
curl -fsSL https://nikoshell.github.io/stay/stay-archive-keyring.asc \
  | sudo gpg --dearmor -o /usr/share/keyrings/stay-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/stay-archive-keyring.gpg] https://nikoshell.github.io/stay stable main" \
  | sudo tee /etc/apt/sources.list.d/stay.list
sudo apt-get update
sudo apt-get install stay
```

Or install the `.deb` attached to a release directly:

```sh
curl -fLO https://github.com/nikoshell/stay/releases/download/0.1.0/stay_0.1.0_amd64.deb
sudo apt-get install ./stay_0.1.0_amd64.deb
```

The prebuilt package targets Ubuntu 24.04+ (`amd64`).

### NixOS

Run or enter the package directly from the flake:

```sh
nix run github:nikoshell/stay
nix shell github:nikoshell/stay
```

To make plain `nix-shell -p stay` work on a channel-based NixOS before the
package is merged into nixpkgs, add the overlay:

```nix
# ~/.config/nixpkgs/overlays/stay.nix
final: prev:
let
  src = builtins.fetchTarball "https://github.com/nikoshell/stay/archive/refs/tags/0.1.0.tar.gz";
in {
  stay = final.callPackage (src + "/nix/package.nix") { };
}
```

Then:

```sh
nix-shell -p stay
```

Once `stay` is in nixpkgs, `nix-shell -p stay` works without any overlay.

### Build from source

Install Blood:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
```

Build `stay`:

```sh
git clone https://github.com/nikoshell/stay.git
cd stay
blood build -o stay
```

Put the binary somewhere on your `PATH`:

```sh
install -Dm755 stay ~/.local/bin/stay
```

### First session

```sh
stay new work        # start a shell session named "work"
# press Ctrl-\ to detach
stay list            # see running sessions
stay attach work     # return to it
```

## Usage

```text
stay new [name] [command...]   create a session and attach (default name: default)
stay attach <session>          attach to a running session
stay detach [session]          detach all clients from a session
stay list                      list running sessions
stay adopt <pid> [name]        adopt a running process (default name: adopt-<pid>)
stay kill <session>            stop a session and its job processes
```

### Aliases

| Alias | Long form |
|---|---|
| `stay` | open or create the `default` session |
| `stay -a <pid>` | `stay adopt <pid>` |
| `stay -l` | `stay list` |
| `stay -d [session]` | `stay detach [session]` |

### Examples

**Open or create the default session**

```sh
stay
```

**Run a command in its own persistent session**

```sh
stay new nvim nvim
```

`stay` starts an interactive shell and runs the command there. Inside the
session, `Ctrl-Z` stops `nvim` and returns you to the shell prompt; run `fg` to
bring `nvim` back. Exiting the shell ends the session.

**Detach and come back**

```sh
# while attached
Ctrl-\

# later, from any terminal
stay attach work
```

**Detach from another shell or script**

```sh
stay detach work
```

Inside a session, `STAY_SESSION` is set to the session name, so `stay detach`
works without arguments.

**Adopt a running process**

```sh
stay adopt 12345
# or
stay -a 12345
```

**Stop a session**

```sh
stay kill work
```

### Detach key

Press **`Ctrl-\`** while attached to detach.

## How it works

```text
┌──────────────┐        Unix socket        ┌────────────────────┐
│ stay attach  │ ◄───────────────────────► │  session daemon    │
│ (raw tty)    │    framed messages        │  (owns the PTY)    │
└──────────────┘                           └─────────┬──────────┘
                                                     │ PTY master
                                                     ▼
                                           ┌────────────────────┐
                                           │ shell / child job  │
                                           │ (PTY slave)        │
                                           └────────────────────┘
```

- Each session is a small background daemon that owns the PTY master and
  listens on a Unix socket.
- Clients put the local terminal into raw mode, forward input, and receive
  output frames.
- Output is buffered in memory (up to 1 MiB) and replayed when a client
  attaches.
- Terminal capability queries are filtered from replay and from input while
  the shell is at its prompt, so late TUI replies cannot turn into shell
  garbage.
- Terminal resize events are forwarded to the PTY so full-screen programs
  reflow correctly.
- Sessions are independent: closing a client never stops its session.

## Adopting a running process

`stay adopt <pid>` takes an existing process and moves it under a new session:

1. Allocates a new PTY.
2. Stops the target and attaches with `ptrace` (Linux x86-64).
3. Opens the new PTY slave inside the target.
4. Makes the target a session leader with the new PTY as its controlling terminal.
5. Redirects descriptors `0`, `1`, and `2`.
6. Detaches, resumes the target, and starts the session daemon.

```sh
sleep 300 &
stay adopt $!
```

By default `stay` names the session `adopt-<pid>`; you can pass a custom name:

```sh
stay adopt 12345 myserver
```

### Permission requirements

The target must be owned by the same user, and `ptrace` must be permitted.

On Linux systems with Yama `ptrace_scope=1` (the common default), a process
cannot trace a sibling process without root. Either relax the sysctl:

```sh
sudo sysctl kernel.yama.ptrace_scope=0
# or temporarily
echo 0 | sudo tee /proc/sys/kernel/yama/ptrace_scope
```

or have the target opt in from its own process:

```c
prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY);
```

If you do not need to preserve the existing process, start it directly in a
session instead:

```sh
stay new myserver myserver
```

### Adoption limitations

- Linux x86-64 only.
- Only descriptors `0`–`2` are redirected; extra descriptors that point at the
  old terminal are left untouched.
- Targets that share a process group with another process are refused.

## Session storage

Sessions are Unix sockets stored in the first usable directory:

1. `$STAY_DIR` (if set)
2. `$XDG_CACHE_HOME/stay`
3. `~/.cache/stay`
4. `/tmp/stay-<uid>` (fallback when earlier locations are not writable)

The directory is created or corrected to mode `0700`. Unix socket permissions
plus the private directory are the access control boundary: any process running
as your user can access your sessions; other users cannot.

## Troubleshooting

### `stay: cannot create session directory`

The preferred cache location is not writable. `stay` automatically falls back
to `/tmp/stay-<uid>`. To force a location, set an explicit directory:

```sh
export STAY_DIR="$HOME/.local/state/stay"
```

### `ERR ptrace attach denied`

Yama `ptrace_scope` blocked the attach. See
[Permission requirements](#permission-requirements).

### `stay: no session '<name>'`

Check `stay list` for running sessions. Stale sockets from crashed daemons are
shown as `stale` and can be removed by starting/killing that session name.

### `stay: stdin is not a terminal`

`stay attach` needs an interactive terminal. Use `stay detach <session>` or
`stay kill <session>` from scripts instead.

### A session is stuck or a full-screen program looks wrong

Session history is a raw byte stream, not a full terminal emulator. Detaching
while a full-screen app is running and attaching later can leave stale terminal
modes or scrollback artifacts. For the cleanest experience, exit or suspend the
TUI before detaching, or start a fresh session.

## Project status

`stay` 0.1.0 is focused on Linux x86-64. The core session, attach/detach,
multi-client, resize, replay, and process-adoption paths are implemented and
covered by unit and end-to-end tests.

Current limitations:

- No Windows/macOS support.
- History is in-memory and does not survive session exit or reboot.
- Detach key is fixed to `Ctrl-\`.
- Adoption is Linux x86-64 only.
- No configuration file yet.

## Development

### Commands

```sh
blood check                 # type-check
blood test                  # unit tests
blood lint                  # lint
blood build -o stay         # build binary
python3 tests/e2e.py ./stay # end-to-end tests
```

### Packaging and releases

Pushing a version tag such as `0.1.0` runs the release workflow, which:

1. Runs `blood check`, `blood test`, `blood lint`, builds `stay`, and runs the e2e suite.
2. Builds `dist/stay_<version>_amd64.deb`.
3. Attaches the `.deb` to the GitHub release.
4. Publishes a signed APT repository to the `gh-pages` branch when GPG secrets are configured.

To enable the APT repository once:

1. Generate an archive signing key with `gpg --full-generate-key`.
2. Add repository secrets `APT_GPG_PRIVATE_KEY` (base64 of the ASCII-armored private key) and `APT_GPG_PASSPHRASE`.
3. In repository settings, enable **GitHub Pages** from the `gh-pages` branch.

### Project layout

| Path | Purpose |
|---|---|
| `main.blood` | CLI parsing and session commands |
| `daemon.blood` | Session daemon, PTY pump, history replay, cleanup |
| `client.blood` | Raw-mode attach client |
| `adopt.blood` | x86-64 `ptrace` adoption |
| `proto.blood` | Client/daemon frame protocol |
| `util.blood` | Paths, terminal modes, PTY setup, `/proc` parsing, replay filters |
| `ffi.blood` | libc bindings and syscall constants |
| `tests.blood` | Blood unit tests |
| `tests/e2e.py` | End-to-end integration tests |
| `flake.nix`, `nix/` | Nix flake, package derivation, and overlay |
| `scripts/build-deb.sh` | Build an `amd64` `.deb` package |
| `.github/workflows/release.yml` | CI tests, release assets, and APT repository publishing |

### Contributing

Issues and pull requests are welcome.

1. Fork the repository.
2. Create a focused branch.
3. Make the smallest change that solves the problem.
4. Run `blood check`, `blood test`, `blood lint`, and
   `python3 tests/e2e.py ./stay`.
5. Open a pull request with a clear description and verification output.

If `stay` is useful to you, a star on GitHub helps others find it.

## License

MIT © 2026 nikoshell. See [LICENSE](LICENSE).

---

<div align="center">

**[Report an issue](https://github.com/nikoshell/stay/issues/new)** ·
**[Star the repo](https://github.com/nikoshell/stay)** ·
**[Blood language](https://blood-lang.org/)**

</div>
