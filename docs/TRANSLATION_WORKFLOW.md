# Citizen Sleeper 한글 번역 검수·윤문 자동화 워크플로우

AI가 전체 번역 데이터를 배치 단위로 자동 검수·수정 제안하고, **신뢰도가 애매한 항목(`medium`/`low`)만 인간이 웹 UI에서 빠르게 검토·승인**한 뒤, 검증·빌드까지 자동으로 이어지는 워크플로우입니다.

## 전체 흐름

1. **배치 추출**: `manifest.json` → `translations/batches/` (씬 그룹 경계 유지, 씬 중복 원문 제거 → 실질 검수 대상 10,618건)
2. **AI 배치 검수**: `translations/glossary.md` 기준으로 배치별 수정 제안 JSON을 `translations/proposals/<batch_id>.json`에 생성
3. **자동 린트**: 스키마, 원문 일치, `charset`(1,425자) 호환성, 줄바꿈 개수 검증
4. **인간 최종 검토·승인 UI**: `review_server.py`로 로컬 웹 UI를 열어 `High` 일괄 승인 후 `Medium`/`Low` 애매한 항목만 선택·수정
5. **병합·빌드·검증**: `decisions.json`을 병합해 `translations/build/manifest.merged.json`을 만들고 macOS 패치 빌드 및 재파싱 검증 수행

## 디렉터리 구조

- `translations/glossary.md`: 용어집·문체 기준 (git 추적)
- `translations/proposals/*.json`: AI 수정 제안 (git 추적)
- `translations/decisions.json`: 인간의 최종 결정 저장소 (git 추적)
- `translations/batches/`: 재추출 가능한 검수 배치 (`.gitignore`)
- `translations/build/`: 병합된 빌드용 매니페스트 (`.gitignore`)

## 단계별 실행 명령어

### 1단계: 전체 번역 배치 추출

```bash
.venv/bin/python scripts/translation/export_batches.py
```

- `ui.json` (338건)
- `scenes-level0.json` (50건), `scenes-level1.json` (473건) — 중복 제거된 고유 원문 기준
- `tables-001.json` ~ (`CS-TextTable` 2,523건, 기본 80건 단위)
- `story-001.json` ~ (`CS-Main` 7,234건, `root/2/<SceneName>` 씬 그룹 경계 보존, 기본 60건 근사치)

### 2단계: AI 수정 제안 생성 (`translations/proposals/<batch_id>.json`)

```json
{
  "batch_id": "ui",
  "model": "agent",
  "generated_at": "2027-01-01T00:00:00Z",
  "items": [
    {
      "uid": "table:CS-TextTable UI:CSUI_MAIN",
      "en": "MAIN /",
      "ko_orig": "메인 메뉴 /",
      "proposed": "메인 /",
      "alternatives": ["메인 메뉴 /", "홈 /"],
      "confidence": "high",
      "categories": ["style", "ui_length"],
      "reason": "상단 경로 표시 UI로 간결한 표현이 자연스러움"
    }
  ]
}
```

- 변경이 불필요한 항목은 `items`에 넣지 않습니다.
- `confidence`: `"high"` | `"medium"` | `"low"`
- `categories`: `mistranslation`, `awkward`, `terminology`, `style`, `typo`, `ui_length`, `consistency`

### 3단계: 제안 및 결정 자동 린트 검증

```bash
.venv/bin/python scripts/translation/lint_proposals.py --strict
```

- `--strict`는 스키마 오류 또는 폰트 `charset`(1,425자) 미수록 문자가 발견되면 종료 코드 `1`을 반환합니다.

### 4단계: 로컬 웹 UI에서 최종 검토·승인

```bash
.venv/bin/python scripts/translation/review_server.py --open
```

- 접속 주소: `http://127.0.0.1:8765/`
- 상단 **"High 미결정 일괄 승인"** 버튼으로 글리프 경고가 없는 `high` 항목을 한 번에 승인할 수 있습니다.
- 기본 탭(`애매함 (Medium/Low)`)에서 애매한 항목만 집중 검토합니다.
- 단축키: `j`/`k`(이동), `a`(추천안 승인), `r`(기존 유지/거절), `1`~`3`(대안 선택)

### 5단계: 병합 → macOS 패치 빌드 → 검증

```bash
# 드라이 런(건수·글리프 검증만)
.venv/bin/python scripts/translation/apply_and_build.py --dry-run

# 병합 + macOS 에셋 빌드 + 재파싱 검증
.venv/bin/python scripts/translation/apply_and_build.py --build
```

빌드 및 검증을 통과하면 기존과 동일하게 `./scripts/install.sh`로 macOS 게임에 적용해 실게임 테스트를 진행합니다.
