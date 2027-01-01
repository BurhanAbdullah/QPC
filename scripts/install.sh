#!/bin/sh
# QPC installer for Linux and macOS.
#
#   curl -fsSL https://burhanabdullah.github.io/QPC/install.sh | sh
#   sh install.sh --version 0.2.0
#   sh install.sh --wheel ./qpc-0.2.0-py3-none-any.whl
#   sh install.sh --uninstall
#
# It makes a private virtual environment, installs the QPC wheel into it and links
# the `qpc` command into a folder on your PATH. It never uses sudo.
set -eu

REPO="BurhanAbdullah/QPC"
BASE_URL="${QPC_BASE_URL:-https://github.com/$REPO/releases}"
QPC_HOME="${QPC_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/qpc}"
BIN_DIR="${QPC_BIN_DIR:-$HOME/.local/bin}"
VERSION=""
WHEEL=""
UNINSTALL=0

say() { printf '%s\n' "$*"; }
die() { printf 'qpc-install: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<USAGE
Usage: install.sh [--version X.Y.Z] [--wheel FILE] [--uninstall]

  --version X.Y.Z  install a specific release (default: latest)
  --wheel FILE     install a local wheel file and skip the download
  --uninstall      remove QPC from this user account
Environment: QPC_HOME, QPC_BIN_DIR, QPC_BASE_URL
USAGE
}

while [ $# -gt 0 ]; do
  case "$1" in
    --version) [ $# -ge 2 ] || die "--version needs a value"; VERSION="$2"; shift 2 ;;
    --wheel) [ $# -ge 2 ] || die "--wheel needs a value"; WHEEL="$2"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; die "unknown option: $1" ;;
  esac
done

if [ "$UNINSTALL" -eq 1 ]; then
  rm -rf "$QPC_HOME"
  if [ -L "$BIN_DIR/qpc" ]; then rm -f "$BIN_DIR/qpc"; fi
  say "QPC removed."
  exit 0
fi

# Refuse plain HTTP, except for a local test server.
case "$BASE_URL" in
  https://*|http://127.0.0.1[:/]*|http://localhost[:/]*) ;;
  *) die "QPC_BASE_URL must use https" ;;
esac

case "$VERSION" in
  ""|[0-9]*.[0-9]*.[0-9]*) ;;
  *) die "version must look like 1.2.3" ;;
esac
case "$VERSION" in *[!0-9A-Za-z.+-]*) die "version contains invalid characters" ;; esac

find_python() {
  for candidate in python3.13 python3.12 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

PYTHON="$(find_python)" || die "Python 3.11 or newer is required. Get it from https://www.python.org/downloads/"

fetch() { # fetch URL DEST
  if command -v curl >/dev/null 2>&1; then
    curl --proto '=https,http' --tlsv1.2 -fsSL "$1" -o "$2"
  elif command -v wget >/dev/null 2>&1; then
    wget -q -O "$2" "$1"
  else
    die "curl or wget is required to download QPC"
  fi
}

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d ' ' -f 1
  elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d ' ' -f 1
  else die "sha256sum or shasum is required to verify the download"; fi
}

TMP="$(mktemp -d "${TMPDIR:-/tmp}/qpc-install.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT INT TERM

if [ -z "$WHEEL" ]; then
  if [ -n "$VERSION" ]; then RELEASE="$BASE_URL/download/v$VERSION"; else RELEASE="$BASE_URL/latest/download"; fi
  say "Downloading checksums..."
  fetch "$RELEASE/SHA256SUMS" "$TMP/SHA256SUMS" || die "could not download SHA256SUMS from $RELEASE"
  LINE="$(grep -E '^[0-9a-f]{64}  qpc-[0-9A-Za-z.+]+-py3-none-any\.whl$' "$TMP/SHA256SUMS" | head -n 1 || true)"
  [ -n "$LINE" ] || die "no QPC wheel is listed in SHA256SUMS"
  EXPECTED="${LINE%%  *}"
  NAME="${LINE#*  }"
  say "Downloading $NAME..."
  fetch "$RELEASE/$NAME" "$TMP/$NAME" || die "could not download $NAME"
  ACTUAL="$(sha256_of "$TMP/$NAME")"
  [ "$ACTUAL" = "$EXPECTED" ] || die "checksum mismatch. Expected $EXPECTED but got $ACTUAL. Nothing was installed"
  say "Checksum verified."
  WHEEL="$TMP/$NAME"
else
  [ -f "$WHEEL" ] || die "wheel not found: $WHEEL"
  case "$WHEEL" in *.whl) ;; *) die "--wheel must point to a .whl file" ;; esac
fi

say "Installing into $QPC_HOME ..."
mkdir -p "$(dirname "$QPC_HOME")"
# Keep the old install until the new one works, so a failure never leaves you without QPC.
rm -rf "$QPC_HOME.old"
if [ -d "$QPC_HOME" ]; then mv "$QPC_HOME" "$QPC_HOME.old"; fi
restore() {
  rm -rf "$QPC_HOME"
  if [ -d "$QPC_HOME.old" ]; then mv "$QPC_HOME.old" "$QPC_HOME"; fi
}
if ! "$PYTHON" -m venv "$QPC_HOME"; then restore; die "could not create a virtual environment"; fi
if ! "$QPC_HOME/bin/python" -m pip install --quiet --disable-pip-version-check \
     --only-binary=:all: "$WHEEL"; then
  restore; die "pip could not install the wheel"
fi
rm -rf "$QPC_HOME.old"

mkdir -p "$BIN_DIR"
ln -sf "$QPC_HOME/bin/qpc" "$BIN_DIR/qpc"

"$BIN_DIR/qpc" --version || die "the installed qpc did not start"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) say "Add this line to your shell profile so 'qpc' is found:"; say "  export PATH=\"$BIN_DIR:\$PATH\"" ;;
esac
say "Done. Try: qpc doctor"
