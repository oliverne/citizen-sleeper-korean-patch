#!/usr/bin/env python3
"""Validate translation proposals and human decisions against manifest.json and font charset."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DEFAULT_DECISIONS_PATH,
    DEFAULT_MANIFEST,
    DEFAULT_PROPOSALS_DIR,
    VALID_CATEGORIES,
    VALID_CONFIDENCES,
    VALID_DECISIONS,
    build_manifest_index,
    find_unsupported_chars,
    load_decisions,
    load_manifest,
    load_proposals,
)


def lint_all(
    manifest_path: Path,
    proposals_dir: Path,
    decisions_path: Path,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    index = build_manifest_index(manifest)
    charset = set(manifest.get("charset", ""))
    proposals = load_proposals(proposals_dir)
    decisions_doc = load_decisions(decisions_path)
    decisions = decisions_doc.get("decisions", {})

    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    glyph_issues: list[dict[str, Any]] = []

    seen_uids: dict[str, str] = {}
    proposal_count = 0
    confidence_counts = {"high": 0, "medium": 0, "low": 0}

    for batch in proposals:
        batch_file = batch.get("_file", "?")
        batch_id = batch.get("batch_id")
        if not batch_id or not isinstance(batch_id, str):
            errors.append({"scope": "proposal_batch", "file": batch_file, "msg": "Missing or invalid batch_id"})
            continue

        items = batch.get("items")
        if not isinstance(items, list):
            errors.append({"scope": "proposal_batch", "file": batch_file, "msg": "Missing or invalid items list"})
            continue

        for idx, item in enumerate(items):
            proposal_count += 1
            loc = f"{batch_id}[{idx}]"
            if not isinstance(item, dict):
                errors.append({"scope": "proposal", "loc": loc, "msg": "Item is not an object"})
                continue

            uid = item.get("uid")
            if not uid or not isinstance(uid, str):
                errors.append({"scope": "proposal", "loc": loc, "msg": "Missing or invalid uid"})
                continue

            if uid in seen_uids:
                errors.append(
                    {"scope": "proposal", "uid": uid, "msg": f"Duplicate uid (already in {seen_uids[uid]})"}
                )
            else:
                seen_uids[uid] = loc

            ref = index.get(uid)
            if ref is None:
                errors.append({"scope": "proposal", "uid": uid, "msg": "UID not found in manifest.json"})
                continue

            if item.get("en") != ref["en"]:
                errors.append({"scope": "proposal", "uid": uid, "msg": "en text mismatch with manifest.json"})
            if item.get("ko_orig") != ref["ko_orig"]:
                errors.append({"scope": "proposal", "uid": uid, "msg": "ko_orig mismatch with manifest.json"})

            proposed = item.get("proposed")
            if not isinstance(proposed, str) or proposed == "":
                errors.append({"scope": "proposal", "uid": uid, "msg": "proposed must be a non-empty string"})
            else:
                missing = find_unsupported_chars(proposed, charset)
                if missing:
                    glyph_issues.append(
                        {"scope": "proposal", "field": "proposed", "uid": uid, "missing_chars": missing}
                    )
                if proposed.count("\n") != ref["en"].count("\n"):
                    warnings.append(
                        {
                            "scope": "proposal",
                            "uid": uid,
                            "msg": f"Newline count differs from en ({proposed.count(chr(10))} vs {ref['en'].count(chr(10))})",
                        }
                    )

            alternatives = item.get("alternatives", [])
            if not isinstance(alternatives, list):
                errors.append({"scope": "proposal", "uid": uid, "msg": "alternatives must be a list"})
            else:
                for alt_idx, alt in enumerate(alternatives):
                    if not isinstance(alt, str) or alt == "":
                        errors.append(
                            {"scope": "proposal", "uid": uid, "msg": f"alternatives[{alt_idx}] must be non-empty string"}
                        )
                        continue
                    missing = find_unsupported_chars(alt, charset)
                    if missing:
                        glyph_issues.append(
                            {
                                "scope": "proposal",
                                "field": f"alternatives[{alt_idx}]",
                                "uid": uid,
                                "missing_chars": missing,
                            }
                        )

            conf = item.get("confidence")
            if conf not in VALID_CONFIDENCES:
                errors.append({"scope": "proposal", "uid": uid, "msg": f"Invalid confidence: {conf!r}"})
            else:
                confidence_counts[conf] += 1

            cats = item.get("categories", [])
            if not isinstance(cats, list):
                errors.append({"scope": "proposal", "uid": uid, "msg": "categories must be a list"})
            else:
                bad_cats = [c for c in cats if c not in VALID_CATEGORIES]
                if bad_cats:
                    warnings.append({"scope": "proposal", "uid": uid, "msg": f"Unknown categories: {bad_cats}"})

            if not isinstance(item.get("reason", ""), str) or not item.get("reason", "").strip():
                warnings.append({"scope": "proposal", "uid": uid, "msg": "Missing reason text"})

    # Check decisions
    decision_counts: dict[str, int] = {}
    for uid, entry in decisions.items():
        if uid not in index:
            errors.append({"scope": "decision", "uid": uid, "msg": "Decision UID not found in manifest.json"})
            continue
        if not isinstance(entry, dict):
            errors.append({"scope": "decision", "uid": uid, "msg": "Decision entry is not an object"})
            continue
        d = entry.get("decision")
        if d not in VALID_DECISIONS or d == "clear":
            errors.append({"scope": "decision", "uid": uid, "msg": f"Invalid decision value: {d!r}"})
            continue
        decision_counts[d] = decision_counts.get(d, 0) + 1
        if d in ("accept", "alt", "custom"):
            text = entry.get("text")
            if not isinstance(text, str) or text == "":
                errors.append({"scope": "decision", "uid": uid, "msg": f"Decision {d!r} requires non-empty text"})
                continue
            missing = find_unsupported_chars(text, charset)
            if missing:
                glyph_issues.append(
                    {"scope": "decision", "field": "text", "uid": uid, "missing_chars": missing}
                )
            if text.count("\n") != index[uid]["en"].count("\n"):
                warnings.append(
                    {
                        "scope": "decision",
                        "uid": uid,
                        "msg": f"Decision newline count differs from en ({text.count(chr(10))} vs {index[uid]['en'].count(chr(10))})",
                    }
                )

    return {
        "ok": len(errors) == 0 and len(glyph_issues) == 0,
        "summary": {
            "proposal_files": len(proposals),
            "proposals": proposal_count,
            "confidence": confidence_counts,
            "decisions": decision_counts,
            "errors": len(errors),
            "glyph_issues": len(glyph_issues),
            "warnings": len(warnings),
        },
        "errors": errors,
        "glyph_issues": glyph_issues,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint translation proposals and decisions.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--proposals", type=Path, default=DEFAULT_PROPOSALS_DIR)
    parser.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS_PATH)
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on errors or glyph issues")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    report = lint_all(args.manifest, args.proposals, args.decisions)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        s = report["summary"]
        print(
            f"[lint] files={s['proposal_files']} proposals={s['proposals']} "
            f"(high={s['confidence']['high']}, med={s['confidence']['medium']}, low={s['confidence']['low']}) "
            f"errors={s['errors']} glyph_issues={s['glyph_issues']} warnings={s['warnings']}"
        )
        for err in report["errors"]:
            print(f"  [ERROR] {err}")
        for gi in report["glyph_issues"]:
            print(f"  [GLYPH] {gi['uid']} ({gi['field']}): missing {gi['missing_chars']}")
        for warn in report["warnings"]:
            print(f"  [WARN]  {warn}")

    if args.strict and not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
