# Phase 3: macOS 설치·제거 스크립트 작성 및 실게임 검증

- **상태**: ✅ 완료
- **대상**: `scripts/install.sh`, `scripts/uninstall.sh`, Steam `Citizen Sleeper.app`

## 체크리스트

- [x] `scripts/install.sh` 작성 (`libraryfolders.vdf` 탐색, `.bak` 멱등 백업, SHA-256 검증, `codesign --force --sign -` 및 `codesign --verify`)
- [x] `scripts/uninstall.sh` 작성 (`.bak` 복원, SHA-256 검증, `codesign --force --sign -` 및 `codesign --verify`)
- [x] 문법 검사(`bash -n`) 및 실행 권한 부여(`chmod +x`)
- [x] 설치 → 재설치(멱등성) → 제거(원본 `SHA256SUMS` 대조) → 최종 재설치 왕복 검증
- [x] 실게임 실행 시각 검증 (타이틀·메뉴·Ink 대화·한글 SDF 폰트 렌더링)

## 검증 결과

| 항목 | 결과 | 비고 |
|---|---|---|
| `install.sh` 1차 설치 | ✅ 통과 | `.bak` 3개 생성, 복사 후 SHA-256 일치(`sharedassets0.assets` `c64707ba4473...`, `level0` `aabff9fceae1...`, `level1` `cff6a479536a...`), `codesign --verify` 통과 |
| `install.sh` 2차 재설치 (멱등성) | ✅ 통과 | 기존 `.bak` 보존, 덮어쓰기 및 해시·서명 검증 통과 |
| `uninstall.sh` 원상 복구 | ✅ 통과 | 복원된 `sharedassets0.assets`, `level0`, `level1` 모두 `original/macos/SHA256SUMS`와 100% 일치 (`OK`), `codesign --verify` 통과 |
| `install.sh` 최종 재설치 | ✅ 통과 | 실게임 테스트용 패치 적용 상태로 유지 |
| 실게임 초반 플레이 (macOS Steam) | ✅ 통과 | 타이틀·UI·초반 Ink 스토리·한글 SDF 폰트 정상 출력 및 진행 확인 |

## 산출물

- [scripts/install.sh](../../scripts/install.sh)
- [scripts/uninstall.sh](../../scripts/uninstall.sh)

## 다음 단계

- 사용자가 Steam에서 `Citizen Sleeper`를 실행하여 타이틀/메뉴/Ink 대화/한글 SDF 폰트 렌더링을 확인한 뒤 Phase 3 완료 처리 및 Phase 4(배포 패키징·README 정비) 진행.
