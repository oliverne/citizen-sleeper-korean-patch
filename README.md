# 시티즌 슬리퍼 한국어 패치

Steam 게임 **Citizen Sleeper**의 기존 Windows용 한글 패치를 macOS용으로 변환·이식하는 프로젝트입니다.
파이프라인 및 저장소 운영 구조는 [twilight-struggle-kr-patch](../twilight-struggle-kr-patch)를 참고합니다.

## 대상 환경 및 버전

| 항목 | 값 |
|---|---|
| Steam App ID | `1578650` |
| Steam Build ID | `24320660` |
| 게임 버전 | `1.4.14` (`Info.plist` 표기 `1.4.6`) |
| 엔진 / 런타임 | Unity `2021.3.33f1` (MonoBleedingEdge) |
| 대상 OS | macOS (향후 설치/제거 스크립트 제공 예정) |

## 확보된 패치 소스 현황

- **1차 소스 (`sources/win-patch-v1.0/`)**: `sources/시티즌 슬리퍼(Citizen Sleeper)한글패치v1.0.exe` 추출본
  - `base_build: 24320660` — 현재 macOS Steam 설치본의 Build ID(`24320660`, 게임 버전 `1.4.14`)와 일치
  - 포함 데이터: Ink 스토리(`CS-Main`) 7,234건, TextTable(`CS-TextTable UI` 338건, `CS-TextTable` 2,523건), 씬(`level0` 73건, `level1` 6,233건), TMP SDF 폰트 9종(27개 오브젝트, 1,425 글리프)
- **참고 소스 (`sources/Citizen Sleeper_Data/`)**: 구버전 `1.3.6` (Unity `2020.3.42f1`) Windows 한글 패치 에셋 (`globalgamemanagers.assets`, `level0`, `level1`, `sharedassets0.assets`, `sharedassets1.assets`)

## 소스 추출 방법

Windows v1.0 패치 실행 파일에서 `manifest.json`, 폰트 바이너리(`font/*.bin`), 인스톨러 바이트코드를 추출하고 SHA-256 무결성을 검증합니다.

```bash
python3 scripts/extract_win_patch.py
```

기본 입력은 `sources/시티즌 슬리퍼(Citizen Sleeper)한글패치v1.0.exe`, 출력 경로는 `sources/win-patch-v1.0/`입니다(`--exe`, `--out` 옵션 지원).

## 저장소 구조

```text
scripts/   # 패치 추출, 에셋 분석/주입, 설치/제거 스크립트
sources/   # 원본 패치 exe, 추출물(win-patch-v1.0/), 1.3.6 참고 에셋 (git 제외)
original/  # macOS/Windows 원본 게임 에셋 백업 (git 제외)
patched/   # 플랫폼별 패치 완료 산출물 (대형 에셋 git 제외)
docs/      # 작업 계획(PLAN.md), 진행 현황(PROGRESS.md), Phase 문서
```

## 현재 진행 상태

- [x] 프로젝트 초기 세팅 (`README.md`, `AGENTS.md`, `.gitignore`, Windows v1.0 패치 추출 스크립트)
- [ ] macOS 원본 에셋 구조 비교 및 Windows v1.0 패치 이식 파이프라인 검증
