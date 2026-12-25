# Phase 4: macOS 배포 패키징 및 문서·라이선스 정비

- **상태**: ✅ 완료
- **대상**: `LICENSE`, `README.md`, `scripts/package-release.sh`, `dist/citizen-sleeper-kr-v0.1.0-macos.zip`

## 체크리스트

- [x] `LICENSE` 작성 (MIT 코드 라이선스 + 원패치/경기천년제목/원저작권자 권리 및 면책 안내)
- [x] `README.md` 최종 정비 (설치/제거 방법, 패치 범위, 개발자 재현 절차, 출처 및 라이선스)
- [x] `scripts/package-release.sh` 작성 (`ZIP_DEFLATED`, POSIX 실행 권한 보존, 내부·외부 `SHA256SUMS` 생성)
- [x] `v0.1.0` 패키징 빌드 및 압축 해제 무결성·실행 비트 검증

## 검증 결과

| 항목 | 결과 | 비고 |
|---|---|---|
| `./scripts/package-release.sh v0.1.0` | ✅ 통과 | `dist/citizen-sleeper-kr-v0.1.0-macos.zip` (`95.7 MB` / `du -h` `107M`, Deflate 81% 압축) + `dist/SHA256SUMS` 생성 |
| `dist/SHA256SUMS` 검증 | ✅ 통과 | `citizen-sleeper-kr-v0.1.0-macos.zip: OK` |
| 압축 해제 내부 `SHA256SUMS` 검증 | ✅ 통과 | `LICENSE.txt`, `README.md`, `patched/macos/{level0,level1,sharedassets0.assets}`, `scripts/{install.sh,uninstall.sh}` 전 항목 `OK` |
| 스크립트 실행 권한 보존 | ✅ 통과 | `install.sh`, `uninstall.sh` 모두 `-rwxr-xr-x` (`0755`) 유지 |

## 산출물

- [LICENSE](../../LICENSE)
- [README.md](../../README.md)
- [scripts/package-release.sh](../../scripts/package-release.sh)
- `dist/citizen-sleeper-kr-v0.1.0-macos.zip`, `dist/SHA256SUMS` (git 제외)
