# Phase 2: macOS 패치 빌드 및 검증 파이프라인

- **상태**: ✅ 완료
- **대상**: `original/macos/` → `patched/macos/` (`sharedassets0.assets`, `level0`, `level1`)

## 체크리스트

- [x] `scripts/build_macos_patch.py` 작성 (Ink / TextTable / Font 27종 / 씬 패치)
- [x] `scripts/verify_macos_patch.py` 작성 (디스크 재로드 무결성·내용 전수 검증)
- [x] `patched/macos/{sharedassets0.assets, level0, level1}` 빌드 실행
- [x] `verify_macos_patch.py` 전 항목 PASS 확인

## 결정 사항 (플랫폼 차이 해결)

1. **Ink (`CS-Main Ink`, `path_id=237`)**: 영어 기본 Ink를 선택해 `^<ko>` 치환 (`7,233`건 원문 일치, `1`건 오타 차이 `wll`→`will` 포함 `7,234`건 전량 적용).
2. **TextTable (`CS-TextTable UI` `540`, `CS-TextTable` `541`)**: 키 매칭으로 `Default` 슬롯(0열)에 `338` + `2,523`건 전량 적용.
3. **씬 (`level0`, `level1`)**: macOS `TextMeshProUGUI` `m_Script=(1, 3646)` 대상으로 `(en → ko)` 모호성 0건 확인 후 원문 매칭 적용 (`73`건, `6,233`건).
4. **폰트 27개 트랜스코딩**:
   - `Material` 9개: macOS `m_Shader=(0, 219)` 및 `_MainTex`를 유지한 채 `_TextureWidth`/`_TextureHeight`만 `4096.0`으로 갱신.
   - `Texture2D` 9개: Windows `font/*.bin` 끝에서 `4096×4096 Alpha8` 픽셀(`16,777,216`B)을 추출해 인라인 `image data`로 주입하고 `m_StreamData` 초기화(`sharedassets0.assets.resS` 무수정).
   - `TMP_FontAsset` (`MonoBehaviour`) 9개: macOS 원본(`m_Script=(1, 1781)`, `int32 pointSize`, `m_AtlasTextures` PPtr, `tail`) 골격을 유지한 채 `m_AtlasPopulationMode=0`(Static), Windows `FaceInfo`/`m_GlyphTable`(1,425)/`m_CharacterTable`(1,425)/`m_UsedGlyphRects`(1,425)/`m_FreeGlyphRects`(0), `4096×4096` 아틀라스 크기를 재조립.

## 검증 결과

| 항목 | 결과 | 비고 |
|---|---|---|
| `sharedassets0.assets` 무결성 | ✅ `832`개 중 정확히 `30`개만 변경 | 크기 `210M` (`original` `69M`) |
| `CS-Main Ink` (`237`) | ✅ `7,234 / 7,234` 검증 통과 | `inkVersion == 19` |
| `CS-TextTable UI` / `CS-TextTable` | ✅ `338 / 338`, `2,523 / 2,523` 통과 | `parse_table` 재파싱 |
| 폰트 27개 | ✅ `Material` 9 + `Texture2D` 9 + `MonoBehaviour` 9 통과 | 1,425 글리프/폰트, 픽셀 SHA-256 일치 |
| `level0` / `level1` | ✅ `73 / 73` (총 1,135), `6,233 / 6,233` (총 231,750) | 크기 `397K`, `264M` |

## 산출물

- [scripts/build_macos_patch.py](../../scripts/build_macos_patch.py)
- [scripts/verify_macos_patch.py](../../scripts/verify_macos_patch.py)
- `patched/macos/{sharedassets0.assets, level0, level1}` (git 제외)

## 다음 Phase로 핸드오프

- Phase 3에서는 `scripts/install.sh`와 `scripts/uninstall.sh`를 작성한다.
- Steam `libraryfolders.vdf` 탐색, `original` `.bak` 백업, `patched/macos/` 복사, SHA-256 검증, `codesign --force --sign -` 재서명을 구현한 뒤 실게임 실행으로 한글 렌더링과 크래시 여부를 확인한다.
