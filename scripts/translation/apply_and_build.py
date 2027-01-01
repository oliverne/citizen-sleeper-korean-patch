#!/usr/bin/env python3
"""Merge approved translation decisions into manifest.json and optionally build/verify macOS assets."""

from __future__ import annotations

import argparse
import copy
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DEFAULT_DECISIONS_PATH,
    DEFAULT_FONT_DIR,
    DEFAULT_MANIFEST,
    DEFAULT_MERGED_MANIFEST,
    REPO_ROOT,
    build_manifest_index,
    find_unsupported_chars,
    load_decisions,
    load_manifest,
    save_json_atomic,
)


def merge_decisions(
    manifest: dict[str, Any],
    decisions_doc: dict[str, Any],
    allow_missing_glyphs: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    merged = copy.deepcopy(manifest)
    index = build_manifest_index(manifest)
    charset = set(manifest.get("charset", ""))
    decisions = decisions_doc.get("decisions", {})

    # Pre-index story paths and table rows for O(1) lookup
    story_by_path = {row["path"]: row for row in merged.get("story", [])}

    applied = {"tables": 0, "scenes_unique": 0, "scenes_rows": 0, "story": 0}
    skipped_reject = 0
    glyph_errors: list[dict[str, Any]] = []

    for uid, entry in decisions.items():
        decision = entry.get("decision")
        if decision == "reject":
            skipped_reject += 1
            continue
        if decision not in ("accept", "alt", "custom"):
            continue
        if uid not in index:
            raise ValueError(f"Unknown UID in decisions.json: {uid}")

        new_text = entry.get("text")
        if not isinstance(new_text, str) or new_text == "":
            raise ValueError(f"Empty text for approved decision: {uid}")

        missing = find_unsupported_chars(new_text, charset)
        if missing:
            glyph_errors.append({"uid": uid, "missing_chars": missing})
            if not allow_missing_glyphs:
                continue

        ref = index[uid]
        section = ref["section"]
        if section == "tables":
            merged["tables"][ref["sub"]][ref["row_index"]]["ko"] = new_text
            applied["tables"] += 1
        elif section == "scenes":
            scene_rows = merged["scenes"][ref["sub"]]
            target_en = ref["en"]
            count = 0
            for row in scene_rows:
                if row["en"] == target_en:
                    row["ko"] = new_text
                    count += 1
            applied["scenes_unique"] += 1
            applied["scenes_rows"] += count
        elif section == "story":
            story_by_path[ref["key"]]["ko"] = new_text
            applied["story"] += 1

    if glyph_errors and not allow_missing_glyphs:
        details = ", ".join(f"{e['uid']}:{e['missing_chars']}" for e in glyph_errors[:10])
        raise ValueError(f"Unsupported font glyphs in approved decisions ({len(glyph_errors)}): {details}")

    stats = {
        "applied": applied,
        "applied_total_entries": applied["tables"] + applied["scenes_unique"] + applied["story"],
        "skipped_reject": skipped_reject,
        "glyph_errors": len(glyph_errors),
    }
    return merged, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply approved translations and optionally build/verify patch.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--decisions", type=Path, default=DEFAULT_DECISIONS_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_MERGED_MANIFEST)
    parser.add_argument("--font-dir", type=Path, default=DEFAULT_FONT_DIR)
    parser.add_argument("--dry-run", action="store_true", help="Validate and report stats without writing")
    parser.add_argument("--allow-missing-glyphs", action="store_true", help="Bypass font charset check")
    parser.add_argument("--build", action="store_true", help="Run build_macos_patch.py and verify_macos_patch.py")
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
    decisions_doc = load_decisions(args.decisions)
    merged, stats = merge_decisions(
        manifest,
        decisions_doc,
        allow_missing_glyphs=args.allow_missing_glyphs,
    )
    a = stats["applied"]
    print(
        f"[merge] applied={stats['applied_total_entries']} "
        f"(tables={a['tables']}, scenes_unique={a['scenes_unique']}/rows={a['scenes_rows']}, story={a['story']}) "
        f"rejected={stats['skipped_reject']} glyph_errors={stats['glyph_errors']}"
    )

    if args.dry_run:
        print("[dry-run] No files written.")
        return 0

    save_json_atomic(args.out, merged)
    print(f"[saved] {args.out}")

    if args.build:
        py = sys.executable
        build_cmd = [
            py,
            str(REPO_ROOT / "scripts/build_macos_patch.py"),
            "--manifest",
            str(args.out),
            "--font-dir",
            str(args.font_dir),
        ]
        verify_cmd = [
            py,
            str(REPO_ROOT / "scripts/verify_macos_patch.py"),
            "--manifest",
            str(args.out),
            "--font-dir",
            str(args.font_dir),
        ]
        print("[run]", " ".join(build_cmd))
        subprocess.run(build_cmd, check=True)
        print("[run]", " ".join(verify_cmd))
        subprocess.run(verify_cmd, check=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
