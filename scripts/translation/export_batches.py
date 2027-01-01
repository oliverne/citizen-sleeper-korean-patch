#!/usr/bin/env python3
"""Export manifest.json into reviewable batch JSON files under translations/batches/."""

from __future__ import annotations

import argparse
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    DEFAULT_BATCHES_DIR,
    DEFAULT_MANIFEST,
    build_manifest_index,
    load_manifest,
    save_json_atomic,
    sha256_file,
)


def chunk_by_group(items: list[dict[str, Any]], target_size: int) -> list[list[dict[str, Any]]]:
    """Group items preserving order and pack whole groups into batches near target_size."""
    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    for item in items:
        groups.setdefault(item["group"], []).append(item)

    batches: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for group_items in groups.values():
        if current and len(current) + len(group_items) > target_size:
            batches.append(current)
            current = []
        current.extend(group_items)
    if current:
        batches.append(current)
    return batches


def chunk_flat(items: list[dict[str, Any]], batch_size: int) -> list[list[dict[str, Any]]]:
    return [items[i : i + batch_size] for i in range(0, len(items), batch_size)]


def export_batches(
    manifest_path: Path,
    out_dir: Path,
    story_batch_size: int = 60,
    table_batch_size: int = 80,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    index = build_manifest_index(manifest)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Clear old batch JSONs to avoid stale files on re-export
    for old_file in out_dir.glob("*.json"):
        old_file.unlink()

    ui_items = [v for v in index.values() if v["section"] == "tables" and v["sub"] == "CS-TextTable UI"]
    table_items = [v for v in index.values() if v["section"] == "tables" and v["sub"] == "CS-TextTable"]
    level0_items = [v for v in index.values() if v["section"] == "scenes" and v["sub"] == "level0"]
    level1_items = [v for v in index.values() if v["section"] == "scenes" and v["sub"] == "level1"]
    story_items = [v for v in index.values() if v["section"] == "story"]

    written: list[dict[str, Any]] = []

    def write_batch(batch_id: str, section: str, items: list[dict[str, Any]]) -> None:
        filename = f"{batch_id}.json"
        payload = {
            "batch_id": batch_id,
            "section": section,
            "count": len(items),
            "items": items,
        }
        save_json_atomic(out_dir / filename, payload)
        written.append(
            {
                "batch_id": batch_id,
                "file": filename,
                "section": section,
                "count": len(items),
            }
        )

    # 1. UI (single batch)
    write_batch("ui", "tables/CS-TextTable UI", ui_items)

    # 2. Scenes (unique EN per scene)
    write_batch("scenes-level0", "scenes/level0", level0_items)
    write_batch("scenes-level1", "scenes/level1", level1_items)

    # 3. TextTable (flat chunks)
    for i, chunk in enumerate(chunk_flat(table_items, table_batch_size), start=1):
        write_batch(f"tables-{i:03d}", "tables/CS-TextTable", chunk)

    # 4. Story (preserve root/2/<SceneName> group boundaries)
    for i, chunk in enumerate(chunk_by_group(story_items, story_batch_size), start=1):
        write_batch(f"story-{i:03d}", "story/CS-Main", chunk)

    scene_raw_counts = {
        sname: len(rows) for sname, rows in manifest.get("scenes", {}).items()
    }
    summary = {
        "source_manifest": str(manifest_path),
        "source_sha256": sha256_file(manifest_path),
        "charset_size": len(set(manifest.get("charset", ""))),
        "counts": {
            "ui": len(ui_items),
            "scenes_unique": len(level0_items) + len(level1_items),
            "scenes_unique_level0": len(level0_items),
            "scenes_unique_level1": len(level1_items),
            "scenes_raw_level0": scene_raw_counts.get("level0", 0),
            "scenes_raw_level1": scene_raw_counts.get("level1", 0),
            "scenes_raw_total": sum(scene_raw_counts.values()),
            "tables": len(table_items),
            "story": len(story_items),
            "reviewable_total": len(index),
        },
        "batch_count": len(written),
        "batches": written,
    }
    save_json_atomic(out_dir / "index.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Export manifest.json into review batches.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=DEFAULT_BATCHES_DIR)
    parser.add_argument("--story-batch-size", type=int, default=60)
    parser.add_argument("--table-batch-size", type=int, default=80)
    args = parser.parse_args()

    summary = export_batches(
        args.manifest,
        args.out,
        story_batch_size=args.story_batch_size,
        table_batch_size=args.table_batch_size,
    )
    c = summary["counts"]
    print(
        f"[exported] {summary['batch_count']} batches -> {args.out}\n"
        f"  ui={c['ui']}, scenes_unique={c['scenes_unique']} "
        f"(raw={c['scenes_raw_total']}: level0={c['scenes_raw_level0']}, level1={c['scenes_raw_level1']}), "
        f"tables={c['tables']}, story={c['story']}, total={c['reviewable_total']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
