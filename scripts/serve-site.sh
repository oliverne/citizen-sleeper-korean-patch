#!/bin/bash
# Citizen Sleeper 한글 패치 — site/ 로컬 개발 서버 실행 스크립트
#
# 사용법:
#   ./scripts/serve-site.sh [포트] [--host 호스트] [--open]
#   예: ./scripts/serve-site.sh
#       ./scripts/serve-site.sh 3000 --open

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
SITE_DIR="$PROJECT_DIR/site"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
OPEN_BROWSER=false

usage() {
    cat <<EOF
사용법: ./scripts/serve-site.sh [옵션] [포트]

옵션:
  -p, --port <포트>     수신 포트 지정 (기본값: 8000, 환경 변수 PORT 사용 가능)
      --host <호스트>   바인드 호스트 지정 (기본값: 127.0.0.1, 환경 변수 HOST 사용 가능)
      --open            서버 시작 후 기본 브라우저로 URL 열기
  -h, --help            이 도움말 출력
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        -p|--port)
            if [ $# -lt 2 ]; then
                echo "[오류] $1 옵션에 포트 번호가 필요합니다." >&2
                exit 1
            fi
            PORT="$2"
            shift 2
            ;;
        --host)
            if [ $# -lt 2 ]; then
                echo "[오류] --host 옵션에 호스트 값이 필요합니다." >&2
                exit 1
            fi
            HOST="$2"
            shift 2
            ;;
        --open)
            OPEN_BROWSER=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            echo "[오류] 알 수 없는 옵션입니다: $1" >&2
            usage >&2
            exit 1
            ;;
        *)
            PORT="$1"
            shift
            ;;
    esac
done

if [ ! -d "$SITE_DIR" ]; then
    echo "[오류] site 디렉터리를 찾을 수 없습니다: $SITE_DIR" >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "[오류] python3를 찾을 수 없습니다." >&2
    exit 1
fi

URL="http://${HOST}:${PORT}/"
echo "=== Citizen Sleeper KR 정적 사이트 개발 서버 ==="
echo "경로: $SITE_DIR"
echo "주소: $URL (종료: Ctrl+C)"

if [ "$OPEN_BROWSER" = true ] && command -v open >/dev/null 2>&1; then
    (sleep 0.5 && open "$URL") &
fi

exec python3 -m http.server "$PORT" --bind "$HOST" --directory "$SITE_DIR"
