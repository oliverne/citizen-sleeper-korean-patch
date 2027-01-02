# 시티즌 슬리퍼 한국어 패치 (macOS)

Steam 게임 **Citizen Sleeper**의 기존 Windows용 한글 패치(`v1.0`)를 **macOS**에 맞게 이식하고, **전체 10,618건 전수 번역 검수·윤문(`v0.2.1`, 2,453건 반영)**을 적용한 비공식 한국어 패치입니다.
파이프라인과 저장소 운영 구조는 [twilight-struggle-kr-patch](https://github.com/oliverne/twilight-struggle-kr-patch)를 참고했습니다.

- **안내 페이지**: https://oliverne.github.io/citizen-sleeper-korean-patch/

## 대상 버전

| 항목 | 값 |
|---|---|
| Steam App ID | `1578650` |
| Steam Build ID | `24320660` |
| 게임 버전 | `1.4.14` (`Info.plist` 표기 `1.4.6`) |
| 엔진 / 런타임 | Unity `2021.3.33f1` (MonoBleedingEdge) |
| 지원 OS | macOS (Apple Silicon / Intel) |

## 설치 방법 (macOS)

1. Steam에 **Citizen Sleeper**가 설치되었는지 확인하고, 게임이 실행 중이면 완전히 종료합니다.
2. [Releases 페이지](https://github.com/oliverne/citizen-sleeper-korean-patch/releases)에서 릴리스 zip 파일(`citizen-sleeper-kr-<버전>-macos.zip`)을 내려받아 압축을 풉니다.
3. 터미널에서 압축을 푼 폴더로 이동해(필요하면 `shasum -a 256 -c SHA256SUMS`로 파일 무결성을 확인한 뒤) 설치 스크립트를 실행합니다.

```bash
chmod +x scripts/install.sh scripts/uninstall.sh
./scripts/install.sh
```

- 기본 Steam 라이브러리와 `libraryfolders.vdf`에 등록된 추가 라이브러리를 자동으로 찾습니다.
- 다른 경로에 설치했다면 `--game-app` 옵션으로 앱 경로를 직접 지정할 수 있습니다.

```bash
./scripts/install.sh --game-app "/path/to/Citizen Sleeper.app"
```

설치 스크립트는 처음 실행할 때 원본 파일을 `.bak`으로 백업한 뒤 패치 파일을 복사하고, SHA-256 해시 검증과 macOS 애드혹 재서명(`codesign --force --sign -`)을 자동으로 처리합니다.

> **주의**: 설치 스크립트는 게임 Build ID(`24320660`)를 자동 검사하지 않습니다. Steam 업데이트로 게임 버전이 바뀌었다면 패치 호환 여부를 먼저 확인하세요.

## 제거 및 원상 복구

```bash
./scripts/uninstall.sh
```

다른 경로에 설치한 경우에는 설치 때와 마찬가지로 `--game-app` 옵션을 지정합니다.

```bash
./scripts/uninstall.sh --game-app "/path/to/Citizen Sleeper.app"
```

제거 스크립트는 `.bak` 백업 파일로 원본을 복원하고 SHA-256 검증과 코드 서명을 다시 진행합니다. `.bak` 파일이 없거나 Steam 업데이트로 게임 버전이 바뀌었을 때는 Steam 라이브러리 → `Citizen Sleeper` 속성 → 설치된 파일 → **파일 무결성 확인**을 실행하세요.

## 패치 범위

| 영역 | 대상 파일 | 내용 |
|---|---|---|
| Ink 스토리 | `sharedassets0.assets` | `CS-Main Ink` 영어 기본 스토리 7,234건 |
| 텍스트 테이블 | `sharedassets0.assets` | `CS-TextTable UI` 338건, `CS-TextTable` 2,523건 |
| 씬 텍스트 | `level0`, `level1` | 하드코딩 UI 문자열 6,306건 (`level0` 73건, `level1` 6,233건) |
| TMP SDF 폰트 | `sharedassets0.assets` | 9종 폰트 (Material 9, 4096×4096 Alpha8 아틀라스 9, `TMP_FontAsset` 9, 1,425 글리프) |

## 개발자용: 패치 재생성 및 배포 패키징

일반 사용자는 이 부분을 건너뛰어도 됩니다.

- **사전 준비**: `uv`를 설치하고, 기존 Windows 패치 파일(`시티즌 슬리퍼(Citizen Sleeper)한글패치v1.0.exe`)을 `sources/` 폴더에 둡니다.
- Steam 설치 폴더를 직접 수정하지 말고 `original/macos/`와 `patched/macos/`에서 작업하세요.

```bash
# 1. Windows v1.0 패치 exe 추출 및 무결성 검증
python3 scripts/extract_win_patch.py

# 2. Python 3.13 가상환경 및 의존성 구성
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 3. Steam macOS 원본 에셋 백업 (필수)
GAME_DATA="$HOME/Library/Application Support/Steam/steamapps/common/Citizen Sleeper/Citizen Sleeper.app/Contents/Resources/Data"
mkdir -p original/macos
cp -p "$GAME_DATA/sharedassets0.assets" "$GAME_DATA/sharedassets0.assets.resS" \
  "$GAME_DATA/level0" "$GAME_DATA/level1" original/macos/

# 4. macOS 원본 호환성 분석 (선택)
.venv/bin/python scripts/analyze_macos_compat.py

# 5. macOS 패치 에셋 빌드 및 전수 검증
# (원본 v1.0 그대로 빌드)
.venv/bin/python scripts/build_macos_patch.py
.venv/bin/python scripts/verify_macos_patch.py
# (번역 검수·윤문 결정본 translations/decisions.json 반영 빌드)
.venv/bin/python scripts/translation/apply_and_build.py --build

# 6. 배포 zip 패키징 (dist/citizen-sleeper-kr-<버전>-macos.zip)
./scripts/package-release.sh v0.2.1
```

## 저장소 구조

```text
scripts/      # 추출, 호환성 분석, 빌드, 검증, 번역 검수, 설치·제거, 배포 패키징 스크립트
translations/ # 용어집(glossary.md), AI 수정 제안(proposals/), 최종 승인 결정(decisions.json)
site/         # GitHub Pages 안내 페이지 (HTML/CSS/JS)
sources/      # 원본 패치 exe, 추출물(win-patch-v1.0/), 1.3.6 참고 에셋 (git 제외)
original/     # macOS 원본 게임 에셋 백업 (git 제외)
patched/      # macOS 패치 산출물 (대형 에셋 git 제외)
dist/         # 배포 zip 및 SHA256SUMS 산출물 (git 제외)
docs/         # PLAN.md, PROGRESS.md, TRANSLATION_WORKFLOW.md, phases/
```

## 출처 및 감사의 말

- 이 패치의 한국어 번역과 SDF 폰트 아틀라스 데이터는 기존 커뮤니티 Windows용 `시티즌 슬리퍼(Citizen Sleeper) 한글패치 v1.0`(`base_build: 24320660`)을 바탕으로 macOS Unity `2021.3.33f1` 환경에 맞게 변환했으며, `v0.2.0`에서 전수 검수(오역·누락 교정, 용어 통일, 한국어 윤문)를 추가로 반영했습니다. 원패치 제작자분께 감사드립니다.

## 라이선스

- 이 저장소에서 직접 작성한 스크립트와 문서: MIT License ([`LICENSE`](LICENSE), 배포 zip에서는 `LICENSE.txt`)
- 번역문, 폰트 아틀라스, 게임 원작 권리 및 면책 사항: [`LICENSE`](LICENSE)(배포 zip에서는 `LICENSE.txt`) 참고
