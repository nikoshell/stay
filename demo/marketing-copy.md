# STAY marketing copy

## SEO title

**STAY — Persistent Terminal Sessions for Linux | Detach, Reattach, Adopt**

Alternate title (≤60 chars): **STAY: Persistent Linux Terminal Sessions**

## Meta description

STAY keeps Linux terminal sessions alive after disconnect. Detach with Ctrl-\,
reattach from another terminal, replay recent output, and adopt an already
running process. Lightweight, scriptable, Linux x86-64.

## GitHub repository description

Persistent terminal sessions for Linux — detach, reconnect, replay recent
output, and adopt already-running processes from one small CLI.

## README introduction

`stay` is a lightweight terminal session manager for Linux. Start work in a
shell, close the terminal or lose SSH, and reattach later without losing the
process. Unlike a typical multiplexer, `stay` can also **adopt an already
running process**: move an existing PID onto a new PTY and manage it like any
other session.

- **Detach and reattach** with `Ctrl-\`
- **History replay** of recent output (up to 1 MiB, in memory)
- **Process adoption** with `stay adopt <pid>`
- **Multiple clients** attached to one session
- **Zero configuration**, small CLI, written in Blood, Linux x86-64

Primarily useful for Linux developers, backend engineers, DevOps/SRE teams,
SSH users, and anyone running long-lived terminal processes.

> **Accurate scope:** sessions survive terminal disconnection, not system
> reboot; history is in-memory, not permanent storage; adoption requires
> matching user ownership and ptrace permission (Yama `ptrace_scope=1` needs
> target opt-in or an allowed ptrace policy).

## Social media launch post

**Your terminal disconnected. Your process didn't.**

Meet **stay** — persistent terminal sessions for Linux.

- Detach with `Ctrl-\`, reattach from anywhere
- Replay recent terminal output when you reconnect
- Adopt a process that is *already running* with `stay adopt <pid>`
- Multiple clients, terminal resize, normal job control
- Tiny Linux x86-64 CLI, zero config

Sessions survive terminal disconnect (not reboot). History is in-memory.
Adoption is Linux x86-64 and subject to ptrace permissions.

Detach. Reattach. Adopt.

Install on Ubuntu/Debian:

```sh
curl -fLO https://github.com/nikoshell/stay/releases/download/0.1.0/stay_0.1.0_amd64.deb
sudo apt-get install ./stay_0.1.0_amd64.deb
```

Or with Nix:

```sh
nix run github:nikoshell/stay
```

GitHub: https://github.com/nikoshell/stay

## Short product tagline

**Detach. Reattach. Adopt.**  
Your terminal disconnected. Your process didn't.

## Call to action

**Try STAY now:** install the Ubuntu/Debian `.deb` or run
`nix run github:nikoshell/stay`, then start a session with `stay new work` or
adopt a running process with `stay adopt <pid>`.  
Star and follow on GitHub: https://github.com/nikoshell/stay

## Search keywords

Primary intent:

- persistent terminal sessions Linux
- Linux terminal session manager
- terminal session persistence
- detach and reattach Linux terminal
- Linux process adoption
- lightweight terminal session manager
- terminal multiplexer alternative

Supporting terms:

- keep terminal process alive after disconnect
- reattach terminal session SSH
- Linux adopt running process PTY
- replay terminal output on reconnect
- small Linux CLI terminal session tool
- Blood language terminal tool
