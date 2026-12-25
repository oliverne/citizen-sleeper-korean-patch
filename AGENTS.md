# Citizen Sleeper 한글 패치 — 에이전트 지침

> 참고 프로젝트: [twilight-struggle-kr-patch](../twilight-struggle-kr-patch). 상세 계획은 `docs/PLAN.md` 및 `docs/PROGRESS.md`에서 관리한다.

## 커밋 규칙

- **Conventional Commits** 형식 사용: `type(scope): 설명`
- 메시지는 **한국어**로 작성
- Phase 완료 또는 검증된 논리적 작업 단위마다 별도 확인을 묻지 않고 적절한 시점에 자율적으로 커밋한다.
- 예: `feat(scripts): Windows v1.0 패치 추출 스크립트 추가`, `docs: 초기 README 및 AGENTS 지침 작성`

## Phase 반복 프로세스

Phase 단위로 작업할 때는 아래 역할을 분리한다.

- `docs/PROGRESS.md`: 현재 상태, Phase별 한 줄 요약, 다음 작업, 핸드오프 링크 인덱스
- `docs/phases/phase-*.md`: 체크리스트, 검증 기준·결과, 결정 사항, 산출물, 미해결 이슈, 핸드오프 원본
- **게이트 규칙**: 검증 실패나 미해결 이슈가 있으면 다음 Phase로 넘어가지 않는다(핸드오프에 명시하고 보류 처리한 경우 제외).

## 프로젝트 개요 및 확인된 기술 사실

- **대상 게임**: Steam `Citizen Sleeper` (App ID `1578650`, Build ID `24320660`)
- **버전 / 엔진**: 게임 버전 `1.4.14` (`Info.plist` 표기 `1.4.6`), Unity `2021.3.33f1`, **MonoBleedingEdge** (`Managed/Assembly-CSharp.dll`, `Ink-Libraries.dll` — IL2CPP 아님)
- **패치 대상 에셋**:
  - `sharedassets0.assets`: Ink 스토리(`CS-Main` 7,234건), 텍스트 테이블(`CS-TextTable UI` 338건, `CS-TextTable` 2,523건), TMP SDF 폰트 9종(Material/Texture2D/MonoBehaviour 총 27개 오브젝트, 1,425 글리프)
  - `level0` (73건), `level1` (6,233건): 씬 하드코딩 문자열
- **패치 소스**:
  - **1차 소스 (`sources/win-patch-v1.0/`)**: `시티즌 슬리퍼(Citizen Sleeper)한글패치v1.0.exe` 추출본 (`base_build: 24320660`, 현재 1.4.14 빌드와 일치)
  - **구버전 참고 소스 (`sources/Citizen Sleeper_Data/`)**: 게임 버전 `1.3.6` (Unity `2020.3.42f1`) Windows 한글 패치 에셋

## 불변 원칙

1. **Steam 설치 폴더에서 직접 작업하지 않는다.** 원본 백업은 `original/`에, 패치 산출물은 `patched/`에 둔다.
2. 적용 및 원복은 **멱등한 설치·제거 스크립트**(`scripts/install.sh`, `scripts/uninstall.sh`)로만 수행한다 (백업 → 복사 → 해시 검증 → 재서명).
3. macOS 앱 번들을 수정한 뒤에는 반드시 애드혹 재서명한다: `codesign --force --sign -`
4. 번역·폰트 주입은 수작업이 아닌 반복 실행 가능한 스크립트로만 수행한다.
5. **UnityPy 저장 시 로드 경로와 저장 경로를 분리한다.** 동일 경로 덮어쓰기는 지연 스트리밍을 깨뜨릴 수 있다.
6. 텍스트·JSON 파일은 UTF-8, LF(`newline='\n'`)로 저장한다. Ink 문법과 TMP 리치텍스트 태그(`<color>`, `<font>` 등)를 보존한다.
7. Windows 패치의 바이너리 폰트(`font/*.bin`)나 씬 패치를 macOS에 적용하기 전에 플랫폼 간 차이(`sharedassets0.assets.resS`, 텍스처/셰이더 포맷, PathID, 오브젝트 레이아웃)를 반드시 먼저 검증한다.
8. `sources/`, `original/`, 대형 게임 에셋 바이너리는 git에 커밋하지 않는다.

## 게임 경로

- macOS: `~/Library/Application Support/Steam/steamapps/common/Citizen Sleeper/Citizen Sleeper.app/Contents/Resources/Data/`

## 저장소 구조

```text
scripts/   # 추출, 분석, 패치 주입, 설치/제거 스크립트
sources/   # 원본 패치 exe, 추출물(win-patch-v1.0/), 1.3.6 참고 에셋 (git 제외)
original/  # 원본 에셋 백업 (git 제외)
patched/   # 플랫폼별 패치 산출물 (대형 에셋 git 제외)
docs/      # PLAN.md, PROGRESS.md, phases/
```

## 주요 리스크 체크리스트

- Windows ↔ macOS 간 `sharedassets0.assets` / `sharedassets0.assets.resS` 및 텍스처/셰이더 레이아웃 차이로 바이너리 폰트 직접 덮어쓰기 실패 가능성
- `level0` / `level1` 씬 파일의 플랫폼별 직렬화 차이
- macOS Gatekeeper / 코드 서명 무효화로 인한 실행 차단 (`codesign --force --sign -` 필수)
- Steam 파일 무결성 확인 또는 업데이트 시 원본 파일 복원 가능성
