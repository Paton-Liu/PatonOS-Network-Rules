#!/usr/bin/env bash
# Download the pinned public mihomo binary used only to compile domain/ipcidr MRS files.
# Classical rule sets are never converted. No repo secrets.
set -euo pipefail

if [[ "$(uname -s)" != "Linux" || "$(uname -m)" != "x86_64" ]]; then
  echo "install_mihomo.sh pins the linux/amd64 release (GitHub-hosted ubuntu runners)." >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="v1.19.34"
SHA256="223fab877e5795ce780ba39902e5f0b1113c1256ae244a7160f1165e017e9ccc"
URL="https://github.com/MetaCubeX/mihomo/releases/download/${VERSION}/mihomo-linux-amd64-${VERSION}.gz"
DEST="${ROOT}/bin/mihomo"
mkdir -p "${ROOT}/bin"

TMP="$(mktemp)"
trap 'rm -f "${TMP}"' EXIT
curl -fsSL --retry 4 --retry-delay 2 -A "PatonOS-Network-Rules/1.0" -o "${TMP}" "${URL}"
echo "${SHA256}  ${TMP}" | sha256sum -c -
gzip -dc "${TMP}" > "${DEST}"
chmod 0755 "${DEST}"
"${DEST}" -v
