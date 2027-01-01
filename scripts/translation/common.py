#!/usr/bin/env python3
"""Common constants, UID builders, and validation helpers for translation workflow."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = REPO_ROOT / "sources/win-patch-v1.0/data/manifest.json"
TRANSLATIONS_DIR = REPO_ROOT / "translations"
DEFAULT_BATCHES_DIR = TRANSLATIONS_DIR / "batches"
DEFAULT_PROPOSALS_DIR = TRANSLATIONS_DIR / "proposals"
DEFAULT_DECISIONS_PATH = TRANSLATIONS_DIR / "decisions.json"
DEFAULT_BUILD_DIR = TRANSLATIONS_DIR / "build"
DEFAULT_MERGED_MANIFEST = DEFAULT_BUILD_DIR / "manifest.merged.json"
DEFAULT_FONT_DIR = REPO_ROOT / "sources/win-patch-v1.0/data"

VALID_CONFIDENCES = ("high", "medium", "low")
VALID_CATEGORIES = (
    "mistranslation",
    "awkward",
    "terminology",
    "style",
    "typo",
    "ui_length",
    "consistency",
)
VALID_DECISIONS = ("accept", "alt", "custom", "reject", "clear")
IGNORED_GLYPH_CHARS = {"\n", "\r", "\t"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json_atomic(path: Path, data: Any) -> None:
    """Write UTF-8 LF JSON atomically via temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(text)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    return load_json(path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def scene_uid(scene_name: str, en: str) -> str:
    digest = hashlib.sha1(en.encode("utf-8")).hexdigest()[:12]
    return f"scene:{scene_name}:{digest}"


def story_group(path: str) -> str:
    parts = path.split("/")
    return "/".join(parts[:3]) if len(parts) >= 3 else path


def find_unsupported_chars(text: str, charset: set[str]) -> list[str]:
    """Return unique characters in text not present in charset (ignoring whitespace controls)."""
    missing: list[str] = []
    seen: set[str] = set()
    for ch in text:
        if ch in IGNORED_GLYPH_CHARS or ch in charset or ch in seen:
            continue
        seen.add(ch)
        missing.append(ch)
    return missing


def build_manifest_index(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Build deterministic UID -> metadata mapping for every reviewable entry."""
    index: dict[str, dict[str, Any]] = {}

    # 1. TextTables
    for table_name, rows in manifest.get("tables", {}).items():
        key_counts = Counter(r["key"] for r in rows)
        key_seen: dict[str, int] = defaultdict(int)
        for idx, row in enumerate(rows):
            key = row["key"]
            if key_counts[key] > 1:
                occ = key_seen[key]
                key_seen[key] += 1
                uid = f"table:{table_name}:{key}:{occ}"
            else:
                uid = f"table:{table_name}:{key}"
            index[uid] = {
                "uid": uid,
                "section": "tables",
                "sub": table_name,
                "key": key,
                "row_index": idx,
                "group": table_name,
                "en": row["en"],
                "ko_orig": row["ko"],
            }

    # 2. Scenes (deduplicated by (scene_name, en))
    for scene_name, rows in manifest.get("scenes", {}).items():
        grouped: dict[str, dict[str, Any]] = {}
        for row in rows:
            en = row["en"]
            ko = row["ko"]
            if en not in grouped:
                uid = scene_uid(scene_name, en)
                grouped[en] = {
                    "uid": uid,
                    "section": "scenes",
                    "sub": scene_name,
                    "key": en,
                    "group": f"scenes/{scene_name}",
                    "en": en,
                    "ko_orig": ko,
                    "ids": [row["id"]],
                }
            else:
                if grouped[en]["ko_orig"] != ko:
                    raise ValueError(f"Ambiguous ko translation in {scene_name} for {en!r}")
                grouped[en]["ids"].append(row["id"])
        for item in grouped.values():
            if item["uid"] in index:
                raise ValueError(f"UID collision for scene entry: {item['uid']}")
            index[item["uid"]] = item

    # 3. Ink Story
    for row in manifest.get("story", []):
        path = row["path"]
        uid = f"story:{path}"
        if uid in index:
            raise ValueError(f"Duplicate story path UID: {uid}")
        index[uid] = {
            "uid": uid,
            "section": "story",
            "sub": "CS-Main",
            "key": path,
            "group": story_group(path),
            "en": row["en"],
            "ko_orig": row["ko"],
        }

    return index


def load_proposals(proposals_dir: Path = DEFAULT_PROPOSALS_DIR) -> list[dict[str, Any]]:
    """Load all proposal JSON files in sorted filename order."""
    if not proposals_dir.exists():
        return []
    proposals: list[dict[str, Any]] = []
    for path in sorted(proposals_dir.glob("*.json")):
        data = load_json(path)
        data["_file"] = str(path)
        proposals.append(data)
    return proposals


def load_decisions(decisions_path: Path = DEFAULT_DECISIONS_PATH) -> dict[str, Any]:
    if not decisions_path.exists():
        return {"version": 1, "decisions": {}}
    data = load_json(decisions_path)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid decisions file format: {decisions_path}")
    data.setdefault("version", 1)
    data.setdefault("decisions", {})
    return data
