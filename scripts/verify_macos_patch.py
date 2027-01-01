#!/usr/bin/env python3
"""Verify patched macOS Citizen Sleeper assets by reloading from disk and checking every object."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import UnityPy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_macos_patch import (  # noqa: E402
    ATLAS_BYTES,
    ATLAS_DIM,
    MAC_FONT_SCRIPT,
    MAC_SHADER_PID,
    MAC_TMP_UI_SCRIPT,
    asset_name,
    extract_win_texture_pixels,
    get_ink_object,
    parse_mac_tmp_font,
    parse_table,
    parse_tmp,
    pathparts,
)

DEFAULT_ORIG = Path("original/macos")
DEFAULT_PATCHED = Path("patched/macos")
DEFAULT_MANIFEST = Path("sources/win-patch-v1.0/data/manifest.json")


def verify_sharedassets0(
    orig_dir: Path,
    patched_dir: Path,
    manifest: dict,
    font_dir: Path | None = None,
) -> None:
    orig_env = UnityPy.load(str(orig_dir / "sharedassets0.assets"))
    pat_env = UnityPy.load(str(patched_dir / "sharedassets0.assets"))

    orig_map = {o.path_id: o for o in orig_env.objects}
    pat_map = {o.path_id: o for o in pat_env.objects}

    assert len(orig_map) == len(pat_map), f"Object count changed: {len(orig_map)} -> {len(pat_map)}"
    assert set(orig_map) == set(pat_map), "Object path_id set changed"

    # Identify allowed 30 objects (1 Ink + 2 TextTables + 27 Font objects)
    by_type_name: dict[tuple[str, str], list] = defaultdict(list)
    for o in pat_env.objects:
        if o.type.name in ("Material", "Texture2D", "MonoBehaviour"):
            n = asset_name(o)
            if n:
                by_type_name[(o.type.name, n)].append(o)

    ink_pid = 237
    table_pids = {
        "CS-TextTable UI": by_type_name[("MonoBehaviour", "CS-TextTable UI")][0].path_id,
        "CS-TextTable": by_type_name[("MonoBehaviour", "CS-TextTable")][0].path_id,
    }
    font_pids = set()
    for item in manifest["fonts"]:
        cands = by_type_name[(item["type"], item["name"])]
        assert len(cands) == 1, f"Font object missing/ambiguous: {item['type']} {item['name']}"
        font_pids.add(cands[0].path_id)

    allowed_pids = {ink_pid} | set(table_pids.values()) | font_pids
    assert len(allowed_pids) == 30, f"Expected 30 allowed pids, got {len(allowed_pids)}"

    changed_pids = {
        pid for pid in orig_map if orig_map[pid].get_raw_data() != pat_map[pid].get_raw_data()
    }
    unexpected = changed_pids - allowed_pids
    assert not unexpected, f"Unexpected objects modified in sharedassets0.assets: {sorted(unexpected)}"
    assert changed_pids == allowed_pids, f"Missing modifications: {sorted(allowed_pids - changed_pids)}"
    print(f"[PASS] sharedassets0.assets object integrity: {len(pat_map)} objects, exactly {len(changed_pids)} modified")

    # 1. Verify Ink
    ink_tree = pat_map[ink_pid].read_typetree()
    ink_doc = json.loads(ink_tree["m_Script"].lstrip("\ufeff"))
    assert ink_doc.get("inkVersion") == 19, f"Unexpected inkVersion: {ink_doc.get('inkVersion')}"
    for row in manifest["story"]:
        val = get_ink_object(ink_doc, pathparts(row["path"]))
        assert val == "^" + row["ko"], f"Ink mismatch at {row['path']}"
    print(f"[PASS] CS-Main Ink (path_id={ink_pid}): {len(manifest['story'])}/{len(manifest['story'])} verified")

    # 2. Verify TextTables
    for tname, pid in table_pids.items():
        entries = parse_table(pat_map[pid].get_raw_data(), tname)
        by_key = {k: vals[0][2] for k, vals in entries}
        rows = manifest["tables"][tname]
        for row in rows:
            assert by_key[row["key"]] == row["ko"], f"{tname} mismatch at {row['key']}"
        print(f"[PASS] {tname} (path_id={pid}): {len(rows)}/{len(rows)} verified")

    # 3. Verify 27 Font objects
    data_dir = font_dir if font_dir is not None else DEFAULT_MANIFEST.parent
    expected_charset = {ord(ch) for ch in manifest["charset"]}
    assert len(expected_charset) == manifest["expected"]["glyphs_per_font"]

    for item in manifest["fonts"]:
        obj = by_type_name[(item["type"], item["name"])][0]
        orig_obj = orig_map[obj.path_id]
        win_bin = (data_dir / item["data_file"]).read_bytes()

        if item["type"] == "Material":
            orig_tree = orig_obj.read_typetree()
            pat_tree = obj.read_typetree()
            assert pat_tree["m_Shader"]["m_PathID"] == MAC_SHADER_PID
            floats = dict(pat_tree["m_SavedProperties"]["m_Floats"])
            assert floats["_TextureWidth"] == float(ATLAS_DIM)
            assert floats["_TextureHeight"] == float(ATLAS_DIM)
            orig_tex = dict(orig_tree["m_SavedProperties"]["m_TexEnvs"])["_MainTex"]["m_Texture"]
            pat_tex = dict(pat_tree["m_SavedProperties"]["m_TexEnvs"])["_MainTex"]["m_Texture"]
            assert orig_tex == pat_tex, f"_MainTex PPtr changed on {item['name']}"

        elif item["type"] == "Texture2D":
            pat_tree = obj.read_typetree()
            assert pat_tree["m_Width"] == ATLAS_DIM
            assert pat_tree["m_Height"] == ATLAS_DIM
            assert pat_tree["m_TextureFormat"] == 1
            assert pat_tree["m_CompleteImageSize"] == ATLAS_BYTES
            assert pat_tree["m_StreamData"] == {"offset": 0, "size": 0, "path": ""}
            img = pat_tree["image data"]
            assert len(img) == ATLAS_BYTES
            expected_pixels = extract_win_texture_pixels(win_bin)
            assert hashlib.sha256(img).hexdigest() == hashlib.sha256(expected_pixels).hexdigest()

        elif item["type"] == "MonoBehaviour":
            orig_info = parse_mac_tmp_font(orig_obj.get_raw_data())
            pat_info = parse_mac_tmp_font(obj.get_raw_data())
            assert pat_info["script_pptr"] == MAC_FONT_SCRIPT
            assert pat_info["mat_pptr"] == orig_info["mat_pptr"]
            assert pat_info["atlas_textures"] == orig_info["atlas_textures"]
            assert pat_info["atlas_pop_mode"] == 0
            assert pat_info["glyph_count"] == len(expected_charset)
            assert pat_info["char_count"] == len(expected_charset)
            assert pat_info["atlas_width"] == ATLAS_DIM
            assert pat_info["atlas_height"] == ATLAS_DIM
            # Check every character unicode from manifest["charset"] is present
            import struct
            unicodes = {
                struct.unpack_from("<I", pat_info["char_bytes"], 4 + i * 16 + 4)[0]
                for i in range(pat_info["char_count"])
            }
            assert unicodes == expected_charset, f"Charset mismatch in {item['name']}"

    print(f"[PASS] Fonts (27 objects, {len(expected_charset)} glyphs/font): all verified")


def verify_scene(orig_dir: Path, patched_dir: Path, scene_name: str, manifest: dict) -> None:
    orig_env = UnityPy.load(str(orig_dir / scene_name))
    pat_env = UnityPy.load(str(patched_dir / scene_name))

    orig_map = {o.path_id: o for o in orig_env.objects}
    pat_map = {o.path_id: o for o in pat_env.objects}
    assert len(orig_map) == len(pat_map)
    assert set(orig_map) == set(pat_map)

    rows = manifest["scenes"][scene_name]
    en_to_ko = {r["en"]: r["ko"] for r in rows}
    changed_pids = [
        pid for pid in orig_map if orig_map[pid].get_raw_data() != pat_map[pid].get_raw_data()
    ]
    assert len(changed_pids) == len(rows), (
        f"{scene_name}: changed {len(changed_pids)} != expected {len(rows)}"
    )

    for pid in changed_pids:
        orig_parsed = parse_tmp(orig_map[pid].get_raw_data(), *MAC_TMP_UI_SCRIPT)
        pat_parsed = parse_tmp(pat_map[pid].get_raw_data(), *MAC_TMP_UI_SCRIPT)
        assert orig_parsed is not None and pat_parsed is not None
        assert pat_parsed[0] == en_to_ko[orig_parsed[0]]

    print(f"[PASS] {scene_name}: {len(pat_map)} objects, {len(changed_pids)}/{len(rows)} verified")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify patched macOS Citizen Sleeper assets.")
    parser.add_argument("--orig", type=Path, default=DEFAULT_ORIG)
    parser.add_argument("--patched", type=Path, default=DEFAULT_PATCHED)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument(
        "--font-dir",
        type=Path,
        default=None,
        help="Directory containing font/*.bin (defaults to default manifest parent directory)",
    )
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    verify_sharedassets0(args.orig, args.patched, manifest, font_dir=args.font_dir)
    for scene_name in ("level0", "level1"):
        verify_scene(args.orig, args.patched, scene_name, manifest)
    print("\nALL VERIFICATIONS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
