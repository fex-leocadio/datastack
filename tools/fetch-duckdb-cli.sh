#!/usr/bin/env bash
# Fetch the official DuckDB CLI for the T1 tests, verified before use (A4).
#
# - versioned URL on github.com/duckdb/duckdb/releases, never "latest";
# - sha256 per platform recorded below, taken from the release assets' digest
#   field through the GitHub API on 2026-11-09 and reviewed by a person;
# - macOS: codesign verification of the extracted binary; Windows: Authenticode
#   status must be Valid; Linux: digest only (DuckDB ships no signature there);
# - lands in .cache/duckdb-cli/<version>/duckdb (ignored by git). Nothing is
#   installed system-wide and nothing is executed before the checks pass.
#
# Usage: tools/fetch-duckdb-cli.sh [--dest DIR]   (prints the binary path)

set -euo pipefail

VERSION="2.0.0"
# Apple Developer ID team of "Stichting DuckDB Foundation", read from the signed 2.0.0 binary.
APPLE_TEAM_ID="7NCTQWA3HA"
BASE_URL="https://github.com/duckdb/duckdb/releases/download/v${VERSION}"

# asset name -> sha256 (release v2.0.0, published 2026-10-21)
sha_for() {
  case "$1" in
    duckdb-cli-linux-amd64.tar.gz)   echo c6507206baf7793c6013dbd82368469a45f20dc0e17a6f92f204602f652ed2bc ;;
    duckdb-cli-linux-arm64.tar.gz)   echo 859e1875d2a9515fbb4bf8871061437a14af82320da68c753f094c4b776348fe ;;
    duckdb-cli-osx-arm64.tar.gz)     echo 188a36fe8883ef52e69165a0cbb6031ef679c8e6c448a1ce22951964149b7f96 ;;
    duckdb-cli-osx-amd64.tar.gz)     echo fbc7013ba09d117396dabf16783281c2add47fc01cdac4855464a03526dc96ee ;;
    duckdb-cli-osx-universal.tar.gz) echo 8a8f67e7c7f7d1392fa63ba3971948391392fe2a25fca63e7008e33c50beb4c2 ;;
    duckdb-cli-windows-amd64.tar.gz) echo 91663c2f36c2a334b0e5e639006d8c29c29e013af0c477d80bb931df68870312 ;;
    duckdb-cli-windows-arm64.tar.gz) echo 4b5d1e4611debf676a693a8a6896dc29b352a9c3b11b706e7421d1d6082e05fd ;;
    *) return 1 ;;
  esac
}

ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/.cache/duckdb-cli/$VERSION"
while [ $# -gt 0 ]; do
  case "$1" in
    --dest) shift; DEST="${1:?--dest needs a path}" ;;
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
  shift
done

OS="$(uname -s)"; ARCH="$(uname -m)"
case "$OS" in
  Darwin) PLAT=osx; BIN=duckdb ;;
  Linux) PLAT=linux; BIN=duckdb ;;
  MINGW*|MSYS*|CYGWIN*|Windows_NT) PLAT=windows; BIN=duckdb.exe ;;
  *) echo "unsupported OS $OS" >&2; exit 2 ;;
esac
case "$ARCH" in
  x86_64|amd64) A=amd64 ;;
  arm64|aarch64) A=arm64 ;;
  *) echo "unsupported architecture $ARCH" >&2; exit 2 ;;
esac
ASSET="duckdb-cli-$PLAT-$A.tar.gz"
EXPECTED="$(sha_for "$ASSET")" || { echo "no recorded digest for $ASSET" >&2; exit 2; }

mkdir -p "$DEST"
if [ -x "$DEST/$BIN" ] && [ -f "$DEST/.verified" ] && [ "$(cat "$DEST/.verified")" = "$EXPECTED" ]; then
  echo "$DEST/$BIN"
  exit 0
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$TMP/$ASSET" "$BASE_URL/$ASSET"

if command -v sha256sum >/dev/null 2>&1; then
  ACTUAL="$(sha256sum "$TMP/$ASSET" | awk '{print $1}')"
else
  ACTUAL="$(shasum -a 256 "$TMP/$ASSET" | awk '{print $1}')"
fi
if [ "$ACTUAL" != "$EXPECTED" ]; then
  echo "digest mismatch for $ASSET: expected $EXPECTED got $ACTUAL" >&2
  exit 1
fi

tar -xzf "$TMP/$ASSET" -C "$TMP"
[ -f "$TMP/$BIN" ] || { echo "archive did not contain $BIN" >&2; exit 1; }

case "$PLAT" in
  osx)
    codesign --verify --strict "$TMP/$BIN" >/dev/null 2>&1 || { echo "codesign verification failed for $BIN" >&2; exit 1; }
    # capture first: with pipefail, grep -q closing the pipe would fail the pipeline
    SIGNATURE="$(codesign -dvv "$TMP/$BIN" 2>&1 || true)"
    printf '%s\n' "$SIGNATURE" | grep -q "^TeamIdentifier=$APPLE_TEAM_ID\$" || { echo "codesign: $BIN is not signed by team $APPLE_TEAM_ID (Stichting DuckDB Foundation)" >&2; exit 1; }
    ;;
  windows)
    STATUS="$(powershell.exe -NoProfile -NonInteractive -Command "(Get-AuthenticodeSignature '$(cygpath -w "$TMP/$BIN" 2>/dev/null || echo "$TMP/$BIN")').Status" 2>/dev/null | tr -d '\r[:space:]')"
    [ "$STATUS" = "Valid" ] || { echo "Authenticode status for $BIN is '$STATUS', not Valid" >&2; exit 1; }
    ;;
  linux)
    : # digest only
    ;;
esac

mv "$TMP/$BIN" "$DEST/$BIN"
chmod +x "$DEST/$BIN"
printf '%s\n' "$EXPECTED" > "$DEST/.verified"
echo "$DEST/$BIN"
