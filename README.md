# 시티즌 슬리퍼 한국어 패치 (macOS)

Steam 게임 **Citizen Sleeper**의 기존 Windows용 한글 패치(`v1.0`)를 **macOS**용으로 변환·이식한 비공식 한국어 패치입니다.
파이프라인 및 저장소 운영 구조는 [twilight-struggle-kr-patch](https://github.com/oliverne/twilight-struggle-kr-patch)를 참고했습니다.

## 대상 버전

| 항목 | 값 |
|---|---|
| Steam App ID | `1578650` |
| Steam Build ID | `24320660` |
| 게임 버전 | `1.4.14` (`Info.plist` 표기 `1.4.6`) |
| 엔진 / 런타임 | Unity `2021.3.33f1` (MonoBleedingEdge) |
| 지원 OS | macOS (Apple Silicon / Intel) |

## 설치 방법 (macOS)

1. Steam에 **Citizen Sleeper**가 설치되어 있는지 확인하고, 게임이 실행 중이면 완전히 종료합니다.
2. [Releases 페이지](https://github.com/oliverne/citizen-sleeper-kr/releases)에서 릴리스 zip 파일(`citizen-sleeper-kr-<버전>-macos.zip`)을 내려받아 압축을 풉니다.
3. 터미널에서 압축을 푼 폴더로 이동해 설치 스크립트를 실행합니다.

```bash
chmod +x scripts/install.sh scripts/uninstall.sh
./scripts/install.sh
```

- 기본 Steam 라이브러리 및 `libraryfolders.vdf`에 등록된 추가 라이브러리를 자동으로 찾습니다.
- 다른 경로에 설치되어 있다면 `--game-app` 옵션으로 직접 지정할 수 있습니다.

```bash
./scripts/install.sh --game-app "/path/to/Citizen Sleeper.app"
```

설치 스크립트는 최초 실행 시 원본 파일을 `.bak`으로 백업한 뒤 패치 파일을 복사하고, SHA-256 해시 검증과 macOS 애드혹 재서명(`codesign --force --sign -`)을 자동으로 수행합니다.

## 제거 및 원상 복구

```bash
./scripts/uninstall.sh
```

제거 스크립트는 `.bak` 백업 파일로 원본을 복원하고 SHA-256 검증 및 코드 서명을 다시 수행합니다. `.bak` 파일이 없거나 Steam 업데이트로 게임 버전이 바뀐 경우에는 Steam 라이브러리 → `Citizen Sleeper` 속성 → 설치된 파일 → **파일 무결성 확인**을 실행하세요.

## 패치 범위

| 영역 | 대상 파일 | 내용 |
|---|---|---|
| Ink 스토리 | `sharedassets0.assets` | `CS-Main Ink` 영어 기본 스토리 7,234건 |
| 텍스트 테이블 | `sharedassets0.assets` | `CS-TextTable UI` 338건, `CS-TextTable` 2,523건 |
| 씬 텍스트 | `level0`, `level1` | 하드코딩 UI 문자열 6,306건 (`level0` 73건, `level1` 6,233건) |
| TMP SDF 폰트 | `sharedassets0.assets` | 9종 폰트 (Material 9 + 4096×4096 Alpha8 아틀라스 9 + `TMP_FontAsset` 9, 1,425 글리프) |

## 개발자용: 패치 재생성 및 배포 패키징

일반 사용자는 이 절을 건너뛰어도 됩니다. 작업 시 Steam 설치 폴더를 직접 수정하지 말고 `original/macos/`와 `patched/macos/`에서 작업합니다.

```bash
# 1. Windows v1.0 패치 exe 추출 및 무결성 검증
python3 scripts/extract_win_patch.py

# 2. Python 3.13 가상환경 및 의존성 구성
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 3. Steam 원본을 original/macos/로 백업 후 호환성 분석 (선택)
.venv/bin/python scripts/analyze_macos_compat.py

# 4. macOS 패치 에셋 빌드 및 전수 검증
.venv/bin/python scripts/build_macos_patch.py
.venv/bin/python scripts/verify_macos_patch.py

# 5. 배포 zip 패키징 (dist/citizen-sleeper-kr-<버전>-macos.zip)
./scripts/package-release.sh v0.1.0
```

## 저장소 구조

```text
scripts/   # 추출, 호환성 분석, 빌드, 검증, 설치/제거, 배포 패키징 스크립트
sources/   # 원본 패치 exe, 추출물(win-patch-v1.0/), 1.3.6 참고 에셋 (git 제외)
original/  # macOS 원본 게임 에셋 백업 (git 제외)
patched/   # macOS 패치 산출물 (대형 에셋 git 제외)
dist/      # 배포 zip 및 SHA256SUMS 산출물 (git 제외)
docs/      # PLAN.md, PROGRESS.md, phases/
```

## 출처 및 감사의 말

- 본 패치의 한국어 번역과 SDF 폰트 아틀라스 데이터는 기존 커뮤니티 Windows용 `시티즌 슬리퍼(Citizen Sleeper) 한글패치 v1.0` (`base_build: 24320660`)을 기반으로 macOS Unity `2021.3.33f1` 환경에 맞게 변환·재조립했습니다. 원패치 제작자분께 감사드립니다.

## 라이선스

- 이 저장소에서 직접 작성한 스크립트와 문서: MIT License ([`LICENSE`](LICENSE))
- 번역문·폰트 아틀라스·게임 원작 권리 및 면책 사항: [`LICENSE`](LICENSE) 참고
