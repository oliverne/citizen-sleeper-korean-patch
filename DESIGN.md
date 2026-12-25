# Design System

## Visual Direction

- **Concept**: *Citizen Sleeper* 공식 메인 비주얼의 크림슨 핑크 전면 지면과 순흑 타이포그래피를 단일 정적 배포 페이지([site/index.html](site/index.html))에 적용한 극도로 절제된 모노그래프(`Asymmetric Crimson Monograph`).
- **Principles**: 장식·카드 그리드·마케팅 문구·내비게이션을 배제하고, 대형 디스플레이 타이포그래피, 1~6 주사위 눈 바, 직각 테두리 CTA, 3단계 모노스페이스 설치 스트립만으로 첫 화면에서 목적을 완결한다.

## Color Tokens

| Token | Value | Role |
|---|---|---|
| `--bg` | `#f72858` | 전체 지면 배경 (Saturated Crimson Pink) |
| `--ink` | `#090808` | 기본 텍스트, 구분선, 주사위 바, 버튼 테두리 및 채우기 |
| `--ink-muted` | `#2b0808` | 하단 메타데이터 텍스트 |
| `--hover-bg` | `#ffffff` | CTA·복사 버튼 호버/포커스 반전 배경 및 광채 |
| `--hover-border` | `#a5a5a5` | CTA 호버/포커스 테두리 |
| `--focus-ring` | `#ffffff` | 키보드 포커스 링 (`outline: 2px solid #ffffff; outline-offset: 3px`) |

## Typography

모든 영문/숫자 웹폰트는 `site/fonts/`에 로컬 셀프호스트(`.woff2`)하고, 한글은 macOS 시스템 폰트(`Apple SD Gothic Neo`, `Noto Sans KR`)로 폴백한다.

- **Display (`--font-display`)**: `"Unbounded"` (`900`, `line-height: 0.89`, `letter-spacing: -0.03em`, `text-transform: uppercase`) — `CITIZEN / SLEEPER` 2줄 타이틀.
- **UI Subtitle (`--font-ui`)**: `"Glory"` (`500`, `letter-spacing: 0.05em`, `text-transform: uppercase`) — `// MACOS 한국어 패치 · V1.4.14`.
- **Monospace (`--font-mono`)**: `"JetBrains Mono"` (`400`, `500`, `600`, `700`) — CTA 버튼, 3단계 설치 명령어(`tabular-nums` 번호), 복사 버튼, 하단 메타데이터.

## Components & Signatures

- **1–6 Dice Bar (`.dice-bar`)**: `#090808` 솔리드 바 우측에 `#f72858` 원형 도트로 1~6 주사위 눈을 CSS Grid(`3×3`)로 배치한 시그니처 요소 (`aria-hidden="true"`).
- **Primary CTA (`.cta-releases`)**: `2px solid #090808` 직각 테두리 박스 링크. 호버·포커스 시 `#090808` 배경 + `#f72858` 텍스트 검은색 반전 적용.
- **Copy Control (`.copy-btn` + `.copy-status`)**: `command="--copy"` / `commandfor="install-cmd"` 기반 원클릭 복사 버튼과 `role="status"` 라이브 리전.
- **Dividers**: 상단 설치 구분선 `3px solid #090808`, 하단 푸터 구분선 `1px solid #090808`.

## Background & Scrim

- **배경 아트워크 (`body::before`)**: `site/cs-bg.jpg` (`1920×1315`)를 `position: fixed; inset: 0; background-size: cover;`로 배치해 iOS Safari를 포함한 모바일 뷰포트에서도 고정 배경이 깨지지 않도록 구성한다.
- **크림슨 핑크 스크림 (`body::after`)**:
  - **데스크톱 (`> 960px`)**: 좌측 히어로 영역(`0%..42%`)과 하단 설치·푸터 영역(`76%..100%`)에 크림슨 핑크(`#f72858`) 반투명 그라데이션을 깔아 `#090808` 텍스트 대비를 보장하고, 우측 상·중단의 에를린의 눈 아트워크를 노출한다.
  - **모바일 (`<= 960px`)**: `background-position: 22% bottom`으로 좌하단 슬리퍼 인물을 살리고, 세로 방향 스크림(`0.72`~`0.96`)으로 전폭 텍스트 가독성을 유지한다.

## Responsive & Motion

- **Desktop (`> 960px`)**: `min-height: min(100dvh, 56.25vw)`로 16:9 첫 화면 안에 모든 요소를 수용하며, 설치 3단계는 `16.5% 68.32% 1fr` 3열 그리드로 배치한다.
- **Mobile (`<= 960px`)**: 단일 열 수직 스택으로 전환하고, CTA 버튼을 전체 너비(`width: 100%`)로 확장하며 `copy-btn`을 명령어 아래에 배치한다.
- **Motion**: `prefers-reduced-motion: reduce` 환경에서는 호버·상태 전환 애니메이션(`transition`)을 비활성화한다.
