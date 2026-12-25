# Citizen Sleeper 한글 패치 — 마스터 실행 계획

Steam `Citizen Sleeper` (App ID `1578650`, Build ID `24320660`, 게임 버전 `1.4.14`, Unity `2021.3.33f1`, MonoBleedingEdge)의 Windows v1.0 한글 패치를 macOS용으로 변환·이식하기 위한 단계별 계획입니다.

## Phase 개요

| Phase | 목표 | 상태 |
|---|---|---|
| Phase 0 | 프로젝트 초기 세팅, Windows v1.0 패치 추출 및 검증 | ✅ 완료 |
| Phase 1 | 로컬 분석 환경 구성 및 macOS 원본 에셋 호환성 실측 | ✅ 완료 |
| Phase 2 | macOS 패치 빌드 파이프라인 구현 (`sharedassets0.assets`, `level0`, `level1`) | ✅ 완료 |
| Phase 3 | macOS 설치/제거 스크립트 작성 및 실게임 검증 (`codesign` 포함) | 🚧 실게임 확인 대기 |
| Phase 4 | 배포 패키징 및 문서 최종 정비 | ⏳ 예정 |

## Phase 2 핵심 설계 방향 (Phase 1 실측 기반)

- **Ink 스토리 (`CS-Main Ink`)**: `path_id=237` (영어 기본 Ink) 타겟팅, 7,234/7,234 경로·원문 100% 일치 확인.
- **TextTable (`CS-TextTable`, `CS-TextTable UI`)**: `parse_table` 바이너리 레이아웃 100% 호환 (차이 3건 원인 확인 후 키/원문 매칭 주입).
- **씬 (`level0`, `level1`)**: macOS `TextMeshProUGUI` `m_Script=(1, 3646)` (Windows `4040`) 및 기타 텍스트 컴포넌트 `(1, 2381)`/`(1, 2313)` 25건 레이아웃 확인 후 패치.
- **TMP SDF 폰트 9종 (27개 오브젝트)**: 플랫폼 간 `Material`/`Texture2D`/`MonoBehaviour` 직렬화 및 `PathID`/`resS` 차이로 인해 Windows `.bin` 직접 덮어쓰기 불가 → `Texture2D`는 `read_typetree()`/`save_typetree()`로 4096×4096 Alpha8 인라인 주입, `Material`과 `TMP_FontAsset` `MonoBehaviour`는 macOS 원본 레이아웃/TypeTree 기반으로 글리프·아틀라스 참조를 재조립해 주입.
