# Citizen Sleeper 한글 패치 — 진행 현황

- **현재 상태**: Phase 4 완료 (macOS 배포 패키지 `v0.1.0` 빌드 및 검증 완료)
- **다음 작업**: 필요 시 GitHub Releases 업로드 (`gh release create v0.1.0 dist/citizen-sleeper-kr-v0.1.0-macos.zip dist/SHA256SUMS`)

## Phase별 요약

| Phase | 상태 | 요약 | 문서 |
|---|---|---|---|
| Phase 0 | ✅ 완료 | 초기 세팅(`README.md`, `AGENTS.md`, `.gitignore`), `scripts/extract_win_patch.py` 추출·검증 (`27/27`), 초기 커밋(`b11473d`) | — |
| Phase 1 | ✅ 완료 | `original/macos/` 백업 및 SHA256SUMS 검증, Python 3.13 + `UnityPy==1.25.4` 구성, macOS 호환성 전수 실측 완료 (`c428c44`) | [phase-1-analysis.md](phases/phase-1-analysis.md) |
| Phase 2 | ✅ 완료 | `sharedassets0.assets` (Ink/TextTable/폰트 27개 재조립) + `level0`/`level1` macOS 패치 빌드 및 재파싱 전수 검증 통과 (`ec232a0`) | [phase-2-build-pipeline.md](phases/phase-2-build-pipeline.md) |
| Phase 3 | ✅ 완료 | `scripts/install.sh` / `scripts/uninstall.sh` 작성, 왕복·`codesign` 검증 및 macOS 실게임 초반 플레이 확인 완료 | [phase-3-install-verify.md](phases/phase-3-install-verify.md) |
| Phase 4 | ✅ 완료 | `LICENSE`, `README.md` 정비 및 `scripts/package-release.sh` (`v0.1.0` zip `95.7 MB`, Deflate 81% 압축) 빌드·무결성 검증 완료 | [phase-4-packaging.md](phases/phase-4-packaging.md) |
