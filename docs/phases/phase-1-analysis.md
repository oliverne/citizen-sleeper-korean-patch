# Phase 1: 로컬 분석 환경 구성 및 macOS 원본 에셋 호환성 실측

- **상태**: ✅ 완료
- **대상**: macOS Steam `Citizen Sleeper` (Build ID `24320660`, Unity `2021.3.33f1` MonoBleedingEdge) vs `sources/win-patch-v1.0/data/manifest.json`

## 체크리스트

- [x] 초기 세팅 커밋 (`b11473d`)
- [x] `original/macos/` 원본 백업 및 `SHA256SUMS` 검증
- [x] `.venv` (Python 3.13.15 + `UnityPy==1.25.4`) 및 `requirements.txt` 구성
- [x] `scripts/analyze_macos_compat.py` 작성 및 4개 영역 호환성 실측

## 검증 결과

| 영역 | 실측 결과 | 판정 | 비고 |
|---|---|---|---|
| Ink 스토리 (`CS-Main Ink`) | 후보 4개(`237` EN, `238` FR, `239` ZH, `240` JA) 중 `237` 일치: `7,234 / 7,234` 경로 일치, 원문 `7,233 / 7,234` 일치(1건 오타 `wll`↔`will` 차이) | ✅ 호환 | `select_default_ink`와 동일 방식으로 `path_id=237` 특정 가능 |
| `CS-TextTable` | `path_id=541`, 2,836개 중 매니페스트 `2,523 / 2,523` 키·원문 100% 일치 | ✅ 호환 | `parse_table` 바이너리 레이아웃 동일 |
| `CS-TextTable UI` | `path_id=540`, 357개 중 키 `338 / 338`, 원문 `335 / 338` 일치 | ⚠️ 3건 차이 | 3건은 플랫폼별 UI 문자열 차이로 추정, Phase 2에서 확인 |
| 씬 `level0` | `manifest=73`, `m_Script=(1, 3646)` 97개 중 원문 집합 매칭 73건 (`id_hit=72`, `id_en_exact=1`) | ⚠️ ID/스크립트 차이 | Windows `m_Script=(0, 4040)` → macOS `(1, 3646)`, `PathID` 시프트로 원문 기반 매칭 필요 |
| 씬 `level1` | `manifest=6,233`, `m_Script=(1, 3646)` 10,102개 중 원문 집합 매칭 6,233건 (`id_hit=6,209`, `id_en_exact=1,910`) | ⚠️ ID/스크립트 차이 | Windows `m_Script=(0, 4040)` → macOS `(1, 3646)`, `(1, 2381)`/`(1, 2313)` 25건 포함 확인 필요 |
| 폰트 27개 (`Material` 9 + `Texture2D` 9 + `MonoBehaviour` 9) | 이름·타입 27/27 모두 유일 존재, 그러나 `orig_size`/`orig_sha256` 0/27 일치 | ❌ 직접 덮어쓰기 불가 | 플랫폼별 직렬화·`m_Shader`/`m_Script` PPtr·`PathID`·`resS` 차이 |

## 발견된 플랫폼 차이점 (핵심)

1. **Material (9개)**: macOS 원본 `m_Shader=(0, 219)` (Windows `222`), 크기 `-20`바이트 차이.
2. **Texture2D (9개)**: macOS 원본은 `1024x1024 Alpha8`, 8개는 `sharedassets0.assets.resS` 스트리밍, 1개(`Rigid Square Light SDF Atlas`)는 인라인. Windows 패치 `font/*.bin`은 `4096x4096 Alpha8` 인라인 `16,777,216`바이트(파일 끝 `16,777,216`바이트가 순수 픽셀 데이터).
3. **MonoBehaviour (`TMP_FontAsset`, 9개)**: macOS 원본 `m_Script=(1, 1781)` (Windows `(1, 1931)`), `path_id`도 `528..536` (Windows `547..555`), 원본 직렬화 크기 `-32`바이트(1종 `-44`바이트) 차이 및 `version` 문자열 앞부분 레이아웃 상이.

## 다음 Phase로 핸드오프

- **결정 사항**:
  - `font/*.bin`을 `set_raw_data()`로 직접 덮어쓰는 Windows 방식은 macOS에서 100% 크래시를 유발하므로 사용하지 않는다.
  - Phase 2에서는:
    1. `Texture2D`: `font/*.bin` 마지막 `16,777,216`바이트를 추출해 `read_typetree()`/`save_typetree()`로 `m_Width=4096`, `m_Height=4096`, `m_StreamData` 초기화 형태로 주입한다.
    2. `Material`: macOS 원본 `Material`의 `m_Shader=(0, 219)`를 유지한 채 `_TextureWidth`/`_TextureHeight` 등 필요한 프로퍼티만 갱신한다.
    3. `TMP_FontAsset` (`MonoBehaviour`): `Managed/Unity.TextMeshPro.dll` (또는 `TypeTreeGeneratorAPI` / `Mono` 어셈블리)로 TypeTree를 생성해 `m_Script=(1, 1781)` 및 macOS `path_id`를 보존한 채 글리프·문자·아틀라스 메타데이터를 주입한다.
    4. `level0`/`level1`: `(1, 3646)` 및 `(1, 2381)`/`(1, 2313)` 25건의 문자열 오프셋을 확인해 패치한다.
- **산출물**: `original/macos/`, `requirements.txt`, `scripts/analyze_macos_compat.py`, `docs/PLAN.md`, `docs/PROGRESS.md`
