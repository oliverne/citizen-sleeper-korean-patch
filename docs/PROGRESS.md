# Citizen Sleeper 한글 패치 — 진행 현황

- **현재 상태**: Phase 3 진행 중 (`install.sh` / `uninstall.sh` 왕복 검증 통과, **실게임 확인 대기**)
- **다음 작업**: Steam에서 `Citizen Sleeper` 실행 후 한글 렌더링 확인 → Phase 4(배포 패키징)

## Phase별 요약

| Phase | 상태 | 요약 | 문서 |
|---|---|---|---|
| Phase 0 | ✅ 완료 | 초기 세팅(`README.md`, `AGENTS.md`, `.gitignore`), `scripts/extract_win_patch.py` 추출·검증 (`27/27`), 초기 커밋(`b11473d`) | — |
| Phase 1 | ✅ 완료 | `original/macos/` 백업 및 SHA256SUMS 검증, Python 3.13 + `UnityPy==1.25.4` 구성, macOS 호환성 전수 실측 완료 (`c428c44`) | [phase-1-analysis.md](phases/phase-1-analysis.md) |
| Phase 2 | ✅ 완료 | `sharedassets0.assets` (Ink/TextTable/폰트 27개 재조립) + `level0`/`level1` macOS 패치 빌드 및 재파싱 전수 검증 통과 (`ec232a0`) | [phase-2-build-pipeline.md](phases/phase-2-build-pipeline.md) |
| Phase 3 | 🚧 진행 중 | `scripts/install.sh` / `scripts/uninstall.sh` 작성 및 설치→재설치→원복→재설치·`codesign` 검증 완료 (실게임 확인 대기) | [phase-3-install-verify.md](phases/phase-3-install-verify.md) |
| Phase 4 | ⏳ 예정 | 배포 zip 패키징 및 README/릴리스 문서 정비 | — |
