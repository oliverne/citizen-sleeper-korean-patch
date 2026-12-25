#!/bin/bash
# Citizen Sleeper 한글 패치 — macOS 제거 스크립트
#
# 용도: .bak 원본 파일 복원 + 해시 검증 + macOS 코드사인 재수행
#
# 사용법:
#   ./scripts/uninstall.sh
#   ./scripts/uninstall.sh --game-app "/path/to/Citizen Sleeper.app"

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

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
    exit 1
fi

GAME_DATA="$GAME_APP/Contents/Resources/Data"

echo -e "${YELLOW}=== Citizen Sleeper 한글 패치 제거 (macOS) ===${NC}"
echo "  대상 앱: $GAME_APP"
echo ""

if pgrep -x "Citizen Sleeper" >/dev/null 2>&1; then
    echo -e "${RED}[오류] Citizen Sleeper가 실행 중입니다. 게임을 종료한 뒤 다시 실행하세요.${NC}" >&2
    exit 1
fi

# 1. 원본(.bak) 복원 및 해시 검증
RESTORED=0
MISSING=0
for asset in "${FILES[@]}"; do
    if [ -f "$GAME_DATA/${asset}.bak" ]; then
        cp -p "$GAME_DATA/${asset}.bak" "$GAME_DATA/$asset"
        bak_hash=$(shasum -a 256 "$GAME_DATA/${asset}.bak" | awk '{print $1}')
        dst_hash=$(shasum -a 256 "$GAME_DATA/$asset" | awk '{print $1}')
        if [ "$bak_hash" != "$dst_hash" ]; then
            echo -e "${RED}[오류] 복원 해시 불일치: $asset${NC}" >&2
            exit 1
        fi
        echo -e "${GREEN}[복원]${NC} $asset ← ${asset}.bak (${dst_hash:0:12}...)"
        RESTORED=$((RESTORED + 1))
    else
        echo -e "${YELLOW}[경고] 백업 파일이 없습니다: ${asset}.bak${NC}"
        MISSING=$((MISSING + 1))
    fi
done

if [ $MISSING -gt 0 ]; then
    echo ""
    echo -e "${YELLOW}  ⚠️  백업이 없는 파일이 있습니다. Steam → Citizen Sleeper 속성 → 설치된 파일 → \"파일 무결성 확인\"을 권장합니다.${NC}"
fi

# 2. macOS 애드혹 재서명 및 검증
echo ""
echo -e "${YELLOW}[코드사인] macOS 애드혹 재서명 중...${NC}"
codesign --force --sign - "$GAME_APP"
codesign --verify "$GAME_APP"
echo -e "${GREEN}  ✅ 서명 및 검증 완료: $GAME_APP${NC}"

echo ""
echo -e "${GREEN}=== 제거 완료! ===${NC}"
echo "  Steam에서 Citizen Sleeper를 실행하면 원래 상태로 실행됩니다."
echo "  ※ 재설치: ./scripts/install.sh"
