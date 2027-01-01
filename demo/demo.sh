#!/usr/bin/env bash
# Reproducible recording harness for the STAY asciinema demo.
#
# Usage:
#   ./demo/demo.sh              # auto: local shell, or isolated QEMU guest if AF_UNIX is blocked
#   ./demo/demo.sh --qemu       # force isolated QEMU guest recording
#   ./demo/demo.sh --local      # force local recording (requires working AF_UNIX sockets)
#
# Requirements:
#   asciinema, python3, cc (C compiler), bash, stay on PATH or ./stay in repo root.
#   --qemu / auto-fallback also requires qemu-system-x86_64 and a Linux x86-64 kernel image.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
MODE="auto"
case "${1:-}" in
  --qemu) MODE="qemu" ;;
  --local) MODE="local" ;;
  "") ;;
  -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "demo.sh: unknown argument: $1" >&2; exit 2 ;;
esac

die() { echo "demo.sh: $*" >&2; exit 1; }
info() { echo "==> $*"; }

# --- Dependency checks -----------------------------------------------------
command -v python3 >/dev/null || die "python3 is required"
command -v asciinema >/dev/null || die "asciinema is required (pip/apt/nix install asciinema)"
command -v bash >/dev/null || die "bash is required"

STAY_BIN="${STAY_BIN:-}"
if [ -z "$STAY_BIN" ]; then
  if [ -x "$REPO_ROOT/stay" ]; then
    STAY_BIN="$REPO_ROOT/stay"
  elif command -v stay >/dev/null 2>&1; then
    STAY_BIN="$(command -v stay)"
  else
    die "stay not found: install it or set STAY_BIN=/path/to/stay"
  fi
fi
[ -x "$STAY_BIN" ] || die "stay binary is not executable: $STAY_BIN"

compile_c() {
  local src="$1" out="$2"
  if cc -O2 -o "$out" "$src" 2>/dev/null; then
    return 0
  fi
  # Fallback for split Nix toolchains where gcc cannot see glibc/libgcc paths.
  local libc_path libc_dir libgcc_path libgcc_dir
  libc_path="$(ldd /bin/sh 2>/dev/null | awk '/libc\.so/ {print $3; exit}')" || true
  libc_dir="$(dirname "${libc_path:-/usr/lib}")"
  libgcc_path="$(find /nix/store -maxdepth 4 -name libgcc_s_asneeded.so 2>/dev/null | head -1)" || true
  libgcc_dir="$(dirname "${libgcc_path:-/nonexistent}")"
  if cc -O2 -B"$libc_dir" -L"$libgcc_dir" -o "$out" "$src" 2>/dev/null; then
    return 0
  fi
  cc -O2 -B"$libc_dir" -L"$libgcc_dir" -o "$out" "$src"
}

af_unix_works() {
  python3 - <<'PY' >/dev/null 2>&1
import socket
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.close()
PY
}

find_kernel() {
  if [ -n "${STAY_DEMO_KERNEL:-}" ]; then
    echo "$STAY_DEMO_KERNEL"; return
  fi
  if [ -r /run/current-system/kernel ]; then
    readlink -f /run/current-system/kernel; return
  fi
  local k
  k="$(ls /boot/kernels/*-bzImage 2>/dev/null | head -1 || true)"
  if [ -n "$k" ]; then echo "$k"; return; fi
  for k in /boot/vmlinuz*; do
    if [ -r "$k" ]; then echo "$k"; return; fi
  done
  return 1
}

if [ "$MODE" = "auto" ]; then
  if af_unix_works; then
    MODE="local"
  elif command -v qemu-system-x86_64 >/dev/null 2>&1 && find_kernel >/dev/null 2>&1; then
    info "host sandbox blocks AF_UNIX sockets; using isolated QEMU Linux guest"
    MODE="qemu"
  else
    die "AF_UNIX sockets are unavailable and QEMU fallback is not available; run on a normal Linux host"
  fi
fi

BASE_TMP="${TMPDIR:-/tmp}"
[ -d "$BASE_TMP" ] && [ -w "$BASE_TMP" ] || BASE_TMP="/tmp"
TMPDIR_DEMO="$(mktemp -d "$BASE_TMP/stay-demo.XXXXXX")"
QEMU_PID=""
CLEANUP_WORKDIR=""
cleanup() {
  set +e
  if [ -n "$QEMU_PID" ] && kill -0 "$QEMU_PID" 2>/dev/null; then
    kill "$QEMU_PID" 2>/dev/null
    wait "$QEMU_PID" 2>/dev/null
  fi
  if [ -n "$CLEANUP_WORKDIR" ]; then
    STAY_DIR="$CLEANUP_WORKDIR/stay" "$STAY_BIN" kill worker >/dev/null 2>&1
    python3 - "$CLEANUP_WORKDIR" <<'PY' >/dev/null 2>&1
import os, sys, signal
workdir = os.path.realpath(sys.argv[1])
for pid in os.listdir('/proc'):
    if not pid.isdigit() or int(pid) == os.getpid():
        continue
    try:
        cwd = os.path.realpath(f'/proc/{pid}/cwd')
        comm = open(f'/proc/{pid}/comm').read().strip()
    except OSError:
        continue
    if cwd == workdir and comm == 'worker':
        try: os.kill(int(pid), signal.SIGTERM)
        except OSError: pass
PY
  fi
  rm -rf "$TMPDIR_DEMO"
}
trap cleanup EXIT INT TERM

CAST_PATH="$SCRIPT_DIR/demo.cast"

# --- Local recording mode --------------------------------------------------
if [ "$MODE" = "local" ]; then
  WORKDIR="$TMPDIR_DEMO/work"
  mkdir -p "$WORKDIR" "$WORKDIR/stay"
  CLEANUP_WORKDIR="$WORKDIR"
  info "compiling demo worker"
  compile_c "$SCRIPT_DIR/worker.c" "$WORKDIR/worker"
  chmod +x "$WORKDIR/worker"
  info "recording locally (STAY_DIR=$WORKDIR/stay)"
  # Put a stable "stay" name on PATH for the commands typed in the recording.
  STAY_BIN="$(readlink -f "$STAY_BIN")"
  mkdir -p "$TMPDIR_DEMO/bin"
  ln -sf "$STAY_BIN" "$TMPDIR_DEMO/bin/stay"
  PATH="$TMPDIR_DEMO/bin:$PATH" \
    python3 "$SCRIPT_DIR/record_demo.py" \
      --mode local --workdir "$WORKDIR" --stay-dir "$WORKDIR/stay" \
      --cast "$CAST_PATH"
  exit 0
fi

# --- Isolated QEMU guest mode ---------------------------------------------
command -v qemu-system-x86_64 >/dev/null 2>&1 || die "qemu-system-x86_64 is required for --qemu"
KERNEL="$(find_kernel)" || die "no readable Linux kernel image found (set STAY_DEMO_KERNEL=/path/to/bzImage)"

ROOTFS="$TMPDIR_DEMO/rootfs"
mkdir -p "$ROOTFS"/{bin,usr/bin,demo,proc,sys,dev,tmp,root,lib,lib64,lib/x86_64-linux-gnu,etc}

info "building isolated guest initramfs"
compile_c "$SCRIPT_DIR/worker.c" "$ROOTFS/demo/worker"
compile_c "$SCRIPT_DIR/guest-init.c" "$ROOTFS/init"
chmod 755 "$ROOTFS/init" "$ROOTFS/demo/worker"
cp "$SCRIPT_DIR/shellrc" "$ROOTFS/root/.bashrc"
cp "$(command -v bash)" "$ROOTFS/bin/bash"
cp "$STAY_BIN" "$ROOTFS/usr/bin/stay"

copy_deps() {
  local bin="$1" lib
  while IFS= read -r lib; do
    [ -n "$lib" ] || continue
    mkdir -p "$ROOTFS$(dirname "$lib")"
    if [ ! -e "$ROOTFS$lib" ]; then
      cp -L "$lib" "$ROOTFS$lib"
    fi
  done < <(ldd "$bin" 2>/dev/null | awk '/=> \// {if ($1 ~ /^\// && $1 !~ /^\/lib/) print $1; print $3}' | sort -u)
}

# Copy bash and its dependencies at their absolute interpreter/library paths.
copy_deps "$(command -v bash)"
# Copy transitive dependencies of Nix-style libraries (readline/ncurses).
find "$ROOTFS" -type f -executable 2>/dev/null | while read -r f; do
  ldd "$f" 2>/dev/null | awk '/=> \// {if ($1 ~ /^\// && $1 !~ /^\/lib/) print $1; print $3}'
done | sort -u | while read -r lib; do
  [ -n "$lib" ] || continue
  if [ -e "$lib" ] && [ ! -e "$ROOTFS$lib" ]; then
    mkdir -p "$ROOTFS$(dirname "$lib")"
    cp -L "$lib" "$ROOTFS$lib"
  fi
done

# stay's own runtime: ELF interpreter /lib64/ld-linux-x86-64.so.2 + libc.
STAY_LOADER="$(ldd "$STAY_BIN" 2>/dev/null | awk '/ld-linux/ {print $3; exit}')"
STAY_LIBC="$(ldd "$STAY_BIN" 2>/dev/null | awk '/libc\.so/ {print $3; exit}')"
if [ -n "$STAY_LOADER" ] && [ -r "$STAY_LOADER" ]; then
  cp -L "$STAY_LOADER" "$ROOTFS/lib64/ld-linux-x86-64.so.2"
fi
if [ -n "$STAY_LIBC" ] && [ -r "$STAY_LIBC" ]; then
  cp -L "$STAY_LIBC" "$ROOTFS/lib/x86_64-linux-gnu/libc.so.6"
fi
# stay executable is dynamic; make sure its deps are present at standard paths too.
copy_deps "$STAY_BIN"

(cd "$ROOTFS" && find . -print0 | cpio --null -ov --format=newc 2>/dev/null | gzip -1 > "$TMPDIR_DEMO/initramfs.cpio.gz") \
  || die "failed to build initramfs (is cpio installed?)"

QEMU_OUT="$TMPDIR_DEMO/qemu.out"
info "booting isolated guest"
qemu-system-x86_64 \
  -machine accel=tcg \
  -cpu max \
  -display none \
  -no-reboot \
  -m 256M \
  -kernel "$KERNEL" \
  -initrd "$TMPDIR_DEMO/initramfs.cpio.gz" \
  -append "console=ttyS0 rdinit=/init quiet panic=-1" \
  -serial pty \
  -monitor none \
  >"$QEMU_OUT" 2>"$TMPDIR_DEMO/qemu.err" &
QEMU_PID=$!

SERIAL_PTY=""
for _ in $(seq 1 100); do
  SERIAL_PTY="$(grep -oE '/dev/pts/[0-9]+' "$QEMU_OUT" 2>/dev/null | head -1 || true)"
  [ -n "$SERIAL_PTY" ] && break
  if ! kill -0 "$QEMU_PID" 2>/dev/null; then
    cat "$TMPDIR_DEMO/qemu.err" >&2
    die "QEMU exited before creating serial PTY"
  fi
  sleep 0.05
done
[ -n "$SERIAL_PTY" ] || die "timed out waiting for QEMU serial PTY"

info "recording demo in isolated guest ($SERIAL_PTY)"
python3 "$SCRIPT_DIR/record_demo.py" \
  --mode serial --serial "$SERIAL_PTY" --cast "$CAST_PATH"

info "recording complete: $CAST_PATH"
