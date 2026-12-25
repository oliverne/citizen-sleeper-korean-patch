# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

static HTML/CSS

## Users

- **주요 사용자**: macOS(Apple Silicon / Intel) 환경에서 Steam 버전 *Citizen Sleeper*를 한국어로 플레이하려는 게이머
- **상황 및 과업**: 공식 한국어 미지원 및 기존 Windows용 한글 패치의 macOS 미호환 상황에서, macOS용 비공식 한국어 패치를 안전하게 내려받아 설치하고 필요 시 원복하는 것

## Product Purpose

*Citizen Sleeper* macOS 비공식 한국어 패치(`citizen-sleeper-korean-patch`)의 배포·안내 웹 페이지입니다. 사용자가 지원 버전과 패치 범위를 빠르게 확인하고, 릴리스 아카이브를 다운로드해 게임 파일 손상이나 코드 서명 오류 없이 설치·제거를 완료할 수 있도록 돕습니다.

## Positioning

- 기존 커뮤니티 Windows용 한글 패치(`v1.0`, `base_build: 24320660`)를 macOS Unity `2021.3.33f1` 에셋 레이아웃에 맞게 재조립한 macOS 전용 배포처
- 멱등한 설치·제거 스크립트(`scripts/install.sh`, `scripts/uninstall.sh`)로 최초 실행 시 `.bak` 자동 백업, SHA-256 해시 검증, macOS 애드혹 재서명(`codesign --force --sign -`)을 일괄 처리해 안전성과 복구 가능성을 보장

## Operating Context

- **환경**: macOS (Apple Silicon / Intel), Steam 설치본 (`~/Library/Application Support/Steam/steamapps/common/Citizen Sleeper/Citizen Sleeper.app`, `libraryfolders.vdf` 자동 탐색 및 `--game-app` 수동 경로 지정 지원)
- **사용 흐름**: 웹 페이지에서 호환 버전 확인 → GitHub Releases에서 배포 zip(`citizen-sleeper-kr-<버전>-macos.zip`) 다운로드 및 압축 해제 → macOS 터미널에서 `./scripts/install.sh` 실행 → 필요 시 `./scripts/uninstall.sh` 또는 Steam 파일 무결성 확인으로 원복

## Capabilities and Constraints

- **지원 대상 빌드**: Steam App ID `1578650`, Steam Build ID `24320660`, 게임 버전 `1.4.14` (`Info.plist` 표기 `1.4.6`), Unity `2021.3.33f1` (MonoBleedingEdge)
- **패치 범위**:
  - Ink 스토리(`sharedassets0.assets`): `CS-Main Ink` 영어 기본 스토리 7,234건
  - 텍스트 테이블(`sharedassets0.assets`): `CS-TextTable UI` 338건, `CS-TextTable` 2,523건
  - 씬 텍스트(`level0`, `level1`): 하드코딩 UI 문자열 6,306건 (`level0` 73건, `level1` 6,233건)
  - TMP SDF 폰트(`sharedassets0.assets`): 9종 폰트 (Material 9 + 4096×4096 Alpha8 아틀라스 9 + `TMP_FontAsset` 9, 1,425 글리프)
- **제약 사항**:
  - 비공식 팬 패치이므로 원작 게임·번역 저작권 고지 및 면책 사항을 유지해야 함
  - macOS 앱 번들 수정 후 애드혹 코드 서명(`codesign --force --sign -`)이 필수
  - Steam 파일 무결성 확인 또는 게임 업데이트 시 원본으로 복원될 수 있음
  - 대형 게임 원본/패치 에셋 바이너리는 저장소에 포함하지 않고 GitHub Releases로 배포
- **미정 사항 (Open Decisions)**:
  - 최종 호스팅 URL/도메인 (예: GitHub Pages)
  - 페이지에 사용할 인게임 한국어 플레이 스크린샷 에셋 제공 여부

## Brand Commitments

- **프로젝트명**: 시티즌 슬리퍼 한국어 패치 (macOS) / `citizen-sleeper-korean-patch`
- **출처 표기**: 기존 커뮤니티 Windows용 `시티즌 슬리퍼(Citizen Sleeper) 한글패치 v1.0` 제작자에 대한 출처 및 감사 표기를 유지
- **어조**: 한국어, 사실적이고 차분한 기술 안내 어조 (비공식 패치임을 명확히 밝힘)

## Evidence on Hand

- `README.md`: 대상 버전, 설치/제거 명령어, 패치 범위 수치, 출처 및 라이선스 안내
- `LICENSE`: 스크립트·문서 MIT 라이선스 및 번역·폰트·원작 권리 면책 조항
- `docs/PROGRESS.md` 및 `docs/phases/phase-*.md`: Phase 0~4 빌드·검증 기록 (`v0.1.0` 배포 zip `95.7 MB`, macOS 실게임 초반 플레이 확인 완료)
- **부재 자료 (생성·조작 금지)**: 사용자 후기, 다운로드 수치, 인게임 스크린샷(사용자가 직접 제공하기 전까지 임의로 작성하지 않음)

## Product Principles

1. **안전 우선**: 백업(`.bak`), SHA-256 무결성 검증, 원복 절차를 항상 투명하게 안내한다.
2. **버전 투명성**: 지원하는 Steam Build ID(`24320660`), 게임 버전(`1.4.14`), macOS 요구 조건을 명확히 드러낸다.
3. **낮은 설치 마찰**: 터미널에 익숙하지 않은 게이머도 그대로 따라 할 수 있도록 설치·제거·트러블슈팅 흐름을 간결하게 유지한다.
4. **출처와 권리 존중**: 비공식 팬 패치의 성격과 원 Windows 한글 패치 제작자에 대한 출처·면책 사항을 분명히 표기한다.
