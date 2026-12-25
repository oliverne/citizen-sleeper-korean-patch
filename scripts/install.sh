#!/bin/bash
# Citizen Sleeper 한글 패치 — macOS 설치 스크립트
#
# 용도: patched/macos/ → Steam 게임 폴더로 파일 복사 + 해시 검증 + 코드사인
# 멱등성: .bak 파일이 없을 때만 원본 백업을 생성하므로 재실행해도 안전합니다.
#
# 사용법:
#   ./scripts/install.sh
#   ./scripts/install.sh --game-app "/path/to/Citizen Sleeper.app"

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
PATCHED_DIR="$PROJECT_DIR/patched/macos"
FILES=(sharedassets0.assets level0 level1)

GAME_APP=""
while [ $# -gt 0 ]; do
    case "$1" in
        --game-app)
            if [ $# -lt 2 ]; then
                echo -e "${RED}[오류] --game-app 옵션에 경로가 필요합니다.${NC}" >&2
                exit 1
            fi
            GAME_APP="$2"
            shift 2
            ;;
        -h|--help)
            echo "사용법: $0 [--game-app <Citizen Sleeper.app 경로>]"
            exit 0
            ;;
        *)
            echo -e "${RED}[오류] 알 수 없는 옵션: $1${NC}" >&2
            exit 1
            ;;
    esac
done

find_game_app() {
    local default_app="$HOME/Library/Application Support/Steam/steamapps/common/Citizen Sleeper/Citizen Sleeper.app"
    if [ -d "$default_app" ]; then
        printf '%s' "$default_app"
        return 0
    fi
    local vdf="$HOME/Library/Application Support/Steam/steamapps/libraryfolders.vdf"
    if [ -f "$vdf" ]; then
        while IFS= read -r line; do
            local lib_path
            lib_path=$(printf '%s' "$line" | sed -n 's/.*"path"[[:space:]]*"\([^"]*\)".*/\1/p' | sed 's/\\\\/\\/g')
            [ -n "$lib_path" ] || continue
            local cand="$lib_path/steamapps/common/Citizen Sleeper/Citizen Sleeper.app"
            if [ -d "$cand" ]; then
                printf '%s' "$cand"
                return 0
            fi
        done < "$vdf"
    fi
    return 1
}

if [ -z "$GAME_APP" ]; then
    GAME_APP="$(find_game_app || true)"
fi

if [ -z "$GAME_APP" ] || [ ! -d "$GAME_APP/Contents/Resources/Data" ]; then
    echo -e "${RED}[오류] Citizen Sleeper.app을 찾을 수 없습니다.${NC}" >&2
    echo "  Steam에 Citizen Sleeper가 설치되어 있는지 확인하거나 --game-app 옵션을 지정하세요." >&2
    exit 1
fi

GAME_DATA="$GAME_APP/Contents/Resources/Data"

echo -e "${YELLOW}=== Citizen Sleeper 한글 패치 설치 (macOS) ===${NC}"
echo "  대상 앱: $GAME_APP"
echo ""

# 게임 실행 여부 확인
if pgrep -x "Citizen Sleeper" >/dev/null 2>&1; then
    echo -e "${RED}[오류] Citizen Sleeper가 실행 중입니다. 게임을 종료한 뒤 다시 실행하세요.${NC}" >&2
    exit 1
fi

# 패치 파일 존재 확인
for asset in "${FILES[@]}"; do
    if [ ! -f "$PATCHED_DIR/$asset" ]; then
        echo -e "${RED}[오류] 패치 파일이 없습니다: $PATCHED_DIR/$asset${NC}" >&2
        echo "  먼저 .venv/bin/python scripts/build_macos_patch.py 를 실행하세요." >&2
        exit 1
    fi
done

# 1. 원본 백업 (최초 1회만)
for asset in "${FILES[@]}"; do
    if [ ! -f "$GAME_DATA/$asset" ]; then
        echo -e "${RED}[오류] 게임 원본 파일이 없습니다: $GAME_DATA/$asset${NC}" >&2
        exit 1
    fi
    if [ ! -f "$GAME_DATA/${asset}.bak" ]; then
        cp -p "$GAME_DATA/$asset" "$GAME_DATA/${asset}.bak"
        echo -e "${GREEN}[백업]${NC} $asset → ${asset}.bak"
    else
        echo "[유지] 기존 백업 보존: ${asset}.bak"
    fi
done

# 2. 패치 파일 복사 및 SHA-256 검증
echo ""
echo -e "${YELLOW}[설치] 패치 파일 복사 및 해시 검증 중...${NC}"
for asset in "${FILES[@]}"; do
    cp "$PATCHED_DIR/$asset" "$GAME_DATA/$asset"
    src_hash=$(shasum -a 256 "$PATCHED_DIR/$asset" | awk '{print $1}')
    dst_hash=$(shasum -a 256 "$GAME_DATA/$asset" | awk '{print $1}')
    if [ "$src_hash" != "$dst_hash" ]; then
        echo -e "${RED}[오류] SHA-256 해시 불일치: $asset${NC}" >&2
        exit 1
    fi
    echo -e "${GREEN}  ✅ $asset${NC} (${dst_hash:0:12}...)"
done

# 3. macOS 애드혹 재서명 및 검증
echo ""
echo -e "${YELLOW}[코드사인] macOS 애드혹 재서명 중...${NC}"
codesign --force --sign - "$GAME_APP"
codesign --verify "$GAME_APP"
echo -e "${GREEN}  ✅ 서명 및 검증 완료: $GAME_APP${NC}"

echo ""
echo -e "${GREEN}=== 설치 완료! ===${NC}"
echo "  Steam에서 Citizen Sleeper를 실행하세요."
echo "  ※ 원상 복구: ./scripts/uninstall.sh"
echo "  ※ Steam 파일 무결성 확인 또는 업데이트 후에는 다시 설치해야 합니다."
