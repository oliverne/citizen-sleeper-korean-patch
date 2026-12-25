#!/bin/bash
# Citizen Sleeper 한글 패치 — macOS 배포 패키징 스크립트
#
# 용도: patched/macos/ + 설치·제거 스크립트 + 문서를 배포용 zip으로 패키징
#
# 사용법:
#   ./scripts/package-release.sh [버전]
#   예: ./scripts/package-release.sh v0.1.0
#       → dist/citizen-sleeper-kr-v0.1.0-macos.zip
#       → dist/SHA256SUMS

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VERSION="${1:-v0.1.0}"
OUT_DIR="$PROJECT_DIR/dist"
PKG_NAME="citizen-sleeper-kr-${VERSION}-macos"
ZIP_PATH="$OUT_DIR/${PKG_NAME}.zip"

cd "$PROJECT_DIR"

echo "=== Citizen Sleeper 한글 패치 macOS 패키징 ($VERSION) ==="

REQUIRED_FILES=(
    "patched/macos/sharedassets0.assets"
    "patched/macos/level0"
    "patched/macos/level1"
    "scripts/install.sh"
    "scripts/uninstall.sh"
    "README.md"
    "LICENSE"
)

for f in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$f" ]; then
        echo "[오류] 필수 파일이 없습니다: $f" >&2
        exit 1
    fi
done

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

PKG_ROOT="$WORK/$PKG_NAME"
mkdir -p "$PKG_ROOT/patched/macos" "$PKG_ROOT/scripts"

cp patched/macos/sharedassets0.assets patched/macos/level0 patched/macos/level1 "$PKG_ROOT/patched/macos/"
cp -p scripts/install.sh scripts/uninstall.sh "$PKG_ROOT/scripts/"
chmod 755 "$PKG_ROOT/scripts/install.sh" "$PKG_ROOT/scripts/uninstall.sh"
cp README.md "$PKG_ROOT/README.md"
cp LICENSE "$PKG_ROOT/LICENSE.txt"

(
    cd "$PKG_ROOT"
    find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 shasum -a 256 | sed 's| \./| |' > SHA256SUMS
)

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

python3 - "$PKG_ROOT" "$ZIP_PATH" <<'PY'
import os
import sys
import zipfile
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
root_name = src.name

with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for dirpath, _, filenames in os.walk(src):
        for fname in sorted(filenames):
            full = Path(dirpath) / fname
            arcname = f"{root_name}/{full.relative_to(src).as_posix()}"
            info = zipfile.ZipInfo.from_file(full, arcname)
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, full.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
PY

(
    cd "$OUT_DIR"
    shasum -a 256 "${PKG_NAME}.zip" > SHA256SUMS
)

echo "  ✅ 생성 완료: $ZIP_PATH ($(du -h "$ZIP_PATH" | awk '{print $1}'))"
echo "  ✅ 체크섬:    $OUT_DIR/SHA256SUMS"
echo ""
echo "GitHub Releases 업로드 예시:"
echo "  gh release create $VERSION \"$ZIP_PATH\" \"$OUT_DIR/SHA256SUMS\" --title \"Citizen Sleeper 한글 패치 (macOS) $VERSION\""
