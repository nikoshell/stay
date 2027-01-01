#!/bin/sh
set -eu

BIN="${1:-./stay}"
VERSION="${VERSION:-0.1.0}"
ARCH="${ARCH:-amd64}"

if [ ! -x "$BIN" ]; then
  echo "usage: $0 [path-to-stay-binary]" >&2
  exit 1
fi

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
STAGE="$(mktemp -d)"
chmod 755 "$STAGE"
trap 'rm -rf "$STAGE"' EXIT

install -Dm755 "$BIN" "$STAGE/usr/bin/stay"
install -Dm644 "$ROOT/README.md" "$STAGE/usr/share/doc/stay/README.md"
install -Dm644 "$ROOT/LICENSE" "$STAGE/usr/share/doc/stay/copyright"

mkdir -p "$STAGE/DEBIAN"
SIZE="$(du -sk "$STAGE" | cut -f1)"

cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: stay
Version: ${VERSION}
Architecture: ${ARCH}
Maintainer: nikoshell <nikoshell@users.noreply.github.com>
Installed-Size: ${SIZE}
Depends: libc6 (>= 2.39)
Section: utils
Priority: optional
Homepage: https://github.com/nikoshell/stay
Description: persistent terminal sessions with attach/detach and process adoption
 stay keeps terminal programs alive after disconnect, supports attaching from
 multiple terminals, replays recent output, forwards terminal resizes, and can
 move a running Linux process under a session using ptrace.
CONTROL

OUT="${OUTDIR:-$ROOT/dist}"
mkdir -p "$OUT"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT/stay_${VERSION}_${ARCH}.deb"
echo "$OUT/stay_${VERSION}_${ARCH}.deb"
