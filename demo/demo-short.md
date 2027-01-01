# STAY — 30-second social/README cut

**Tagline:** Your terminal disconnected. Your process didn't.  
**CTA:** Detach. Reattach. Adopt. — https://github.com/nikoshell/stay

This is a condensed 30-second edit of the 63.5-second demo in `demo.cast`. It
uses the same verified commands and real output; no feature is simulated. The
goal is a fast loop for GitHub README embeds, Mastodon/X, Bluesky, and short
developer-community posts.

## 30-second storyboard

| Time | On-screen | Exact command / action | Expected result |
|---|---|---|---|
| 0:00–0:03 | Title: `STAY` / `Your terminal disconnected. Your process didn't.` | Clear screen and show title | Clean dark screen |
| 0:03–0:07 | A process is already running | `./worker </dev/null &` then `WORKER=$!` | `[worker:<pid>] started`, `adoption enabled...` |
| 0:07–0:10 | Meet STAY | `stay --help` | Real help output (command list + `Ctrl-\` detach key) |
| 0:10–0:17 | Adopt it | `stay adopt $WORKER worker` → `status` → `ping` | Worker replies `running...` and `pong from pid <pid>` |
| 0:17–0:20 | Detach | `Ctrl-\` → `stay list` | `[detached from worker]`; `worker pid=<pid> attached=0` |
| 0:20–0:24 | Reconnect + replay | `stay attach worker` | Prior `status`/`ping` output replays from memory |
| 0:24–0:26 | Still alive | `Ctrl-\` → `kill -0 $WORKER && echo "same PID $WORKER is still alive"` | `same PID <pid> is still alive` |
| 0:26–0:30 | Closing card | `outro` | `Detach. Reattach. Adopt.` + install + GitHub |

## Fast recording recipe

For a re-recordable short cut, shorten the settles in `record_demo.py` or copy
the storyboard into a variant driver: keep the same commands and prompt, use a
shorter ~5 s hold on the closing card, and omit the second full attach cycle.
Do not alter command output or invent new flags.

## Suggested player settings

- Embed `demo.cast` with `asciinema-player` (asar).
- Dark terminal background, green accent, monospace font.
- Autoplay on README is optional; keep controls visible and link the full
  `demo.cast` for viewers who want the complete story.

## Social caption

> Your terminal disconnected. Your process didn't.  
> stay is a small Linux CLI that detaches/re-attaches terminal sessions and can
> even adopt a process that is already running.  
> Detach. Reattach. Adopt.  
> https://github.com/nikoshell/stay
