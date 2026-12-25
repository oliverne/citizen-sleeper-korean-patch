#!/usr/bin/env python3
"""Read-only compatibility analysis of macOS original assets vs Windows v1.0 patch."""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import UnityPy

ORIG_DIR = Path("original/macos")
MANIFEST_PATH = Path("sources/win-patch-v1.0/data/manifest.json")
FONT_DIR = Path("sources/win-patch-v1.0/data")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def getstr(data: bytes, offset: int) -> tuple[str, int]:
    if offset + 4 > len(data):
        raise ValueError("String length outside asset")
    length = struct.unpack_from("<I", data, offset)[0]
    if length > 32_000_000 or offset + 4 + length > len(data):
        raise ValueError(f"Invalid serialized string length: {length}")
    end = (offset + 4 + length + 3) & -4
    if end > len(data):
        raise ValueError("Invalid string alignment")
    return data[offset + 4 : offset + 4 + length].decode("utf-8"), end


def asset_name(obj) -> str:
    raw = obj.get_raw_data()
    if obj.type.name == "MonoBehaviour":
        if len(raw) >= 32:
            try:
                name, _ = getstr(raw, 28)
                return name
            except Exception:
                pass
    try:
        data = obj.read()
        return getattr(data, "m_Name", "") or ""
    except Exception:
        return ""


def parse_table(raw: bytes, expected_name: str) -> list[tuple[str, list[tuple[int, int, str]]]]:
    name, p = getstr(raw, 28)
    if name != expected_name:
        raise ValueError(f"Table name mismatch: {name!r} != {expected_name!r}")

    def uint(pos: int) -> int:
        return struct.unpack_from("<I", raw, pos)[0]

    nlang = uint(p)
    p += 4
    if nlang < 1 or nlang > 24:
        raise ValueError(f"Unexpected language count: {nlang}")
    langs = []
    for _ in range(nlang):
        s, p = getstr(raw, p)
        langs.append(s)
    if langs[0] != "Default":
        raise ValueError(f"English/Default slot not found: {langs}")

    count = uint(p)
    p += 4
    if count > 100_000:
        raise ValueError(f"Invalid language index: {count}")
    p += count * 4

    indexcount = uint(p)
    p += 4
    if indexcount > 100_000:
        raise ValueError(f"Invalid table index: {indexcount}")
    p += indexcount * 4

    entrycount = uint(p)
    p += 4
    if entrycount != indexcount or entrycount > 100_000:
        raise ValueError(f"Invalid table entry count: {entrycount}")

    entries = []
    for _ in range(entrycount):
        key, p = getstr(raw, p)
        nids = uint(p)
        p += 4
        if nids > 24:
            raise ValueError(f"Invalid entry language ids: {nids}")
        p += 4 * nids
        nvals = uint(p)
        p += 4
        if nvals != nlang:
            raise ValueError(f"Entry language count mismatch: {nvals} != {nlang}")
        values = []
        for _ in range(nvals):
            start = p
            s, p = getstr(raw, p)
            values.append((start, p, s))
        entries.append((key, values))

    tail = len(raw) - p
    if tail != 8:
        raise ValueError(f"Unsupported TextTable tail ({tail} bytes)")
    return entries


def parse_tmp(raw: bytes, expected_script_fid: int = 1, expected_script_pid: int = 3646) -> tuple[str, int] | None:
    if len(raw) < 92:
        return None
    if struct.unpack_from("<Iq", raw, 16) != (expected_script_fid, expected_script_pid):
        return None
    n = struct.unpack_from("<I", raw, 88)[0]
    if n > len(raw) - 92 or n > 10_000_000:
        return None
    end = (92 + n + 3) & -4
    if end > len(raw):
        return None
    try:
        text = raw[92 : 92 + n].decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text, end


def get_ink_object(doc, parts: list[str | int]):
    cur = doc
    for part in parts:
        cur = cur[part]
    return cur


def pathparts(value: str) -> list[str | int]:
    parts: list[str | int] = []
    for p in value.split("/"):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(p)
    return parts


def analyze_story(env, manifest: dict) -> None:
    print("\n=== 1. Ink Story (CS-Main Ink) ===")
    candidates = [
        o for o in env.objects
        if o.type.name == "TextAsset" and asset_name(o) == "CS-Main Ink"
    ]
    print(f"CS-Main Ink candidates: {len(candidates)} (path_ids={[o.path_id for o in candidates]})")

    story_rows = manifest["story"]
    probe_parts = pathparts(story_rows[0]["path"])
    probe_en = story_rows[0]["en"]
    selected = None
    for o in candidates:
        t = o.read_typetree()
        s = t["m_Script"].lstrip("\ufeff")
        try:
            d = json.loads(s)
            v = get_ink_object(d, probe_parts)
            if isinstance(v, str) and v.startswith("^"):
                v = v[1:]
            if v == probe_en:
                selected = (o, d)
                break
        except Exception:
            continue
    if selected is None:
        print("ERROR: Default/English CS-Main Ink not found")
        return

    obj, doc = selected
    print(f"Selected English Ink: path_id={obj.path_id}, inkVersion={doc.get('inkVersion')}")

    story_rows = manifest["story"]
    path_ok = 0
    en_exact = 0
    missing_paths = 0
    mismatch_samples = []
    for row in story_rows:
        parts = pathparts(row["path"])
        try:
            val = get_ink_object(doc, parts)
            path_ok += 1
            if isinstance(val, str) and val.startswith("^"):
                en_val = val[1:]
            else:
                en_val = val
            if en_val == row["en"]:
                en_exact += 1
            elif len(mismatch_samples) < 3:
                mismatch_samples.append((row["path"], row["en"][:60], str(en_val)[:60]))
        except (KeyError, IndexError, TypeError):
            missing_paths += 1
    print(f"Story rows: total={len(story_rows)}, path_ok={path_ok}, en_exact={en_exact}, missing_paths={missing_paths}")
    for s in mismatch_samples:
        print("  mismatch sample:", s)


def analyze_tables(env, manifest: dict) -> None:
    print("\n=== 2. TextTables ===")
    for table_name, rows in manifest["tables"].items():
        cands = [
            o for o in env.objects
            if o.type.name == "MonoBehaviour" and asset_name(o) == table_name
        ]
        print(f"{table_name}: candidates={len(cands)} (path_ids={[o.path_id for o in cands]})")
        if len(cands) != 1:
            continue
        raw = cands[0].get_raw_data()
        entries = parse_table(raw, table_name)
        by_key = {k: vals[0][2] for k, vals in entries}
        key_ok = 0
        en_exact = 0
        for r in rows:
            if r["key"] in by_key:
                key_ok += 1
                if by_key[r["key"]] == r["en"]:
                    en_exact += 1
        print(f"  parsed entries={len(entries)}, manifest rows={len(rows)}, key_ok={key_ok}, en_exact={en_exact}")


def analyze_scenes(manifest: dict) -> None:
    print("\n=== 3. Scenes (level0, level1) ===")
    for scene_name, rows in manifest["scenes"].items():
        scene_path = ORIG_DIR / scene_name
        env = UnityPy.load(str(scene_path))
        by_id = {r["id"]: r for r in rows}
        unique_en = {}
        en_counts = defaultdict(int)
        for r in rows:
            en_counts[r["en"]] += 1
        for r in rows:
            if en_counts[r["en"]] == 1:
                unique_en[r["en"]] = r

        parsed_tmp = {}
        for o in env.objects:
            if o.type.name == "MonoBehaviour":
                res = parse_tmp(o.get_raw_data(), 1, 3646)
                if res is not None:
                    parsed_tmp[o.path_id] = res[0]

        id_hit = 0
        id_en_exact = 0
        relocated = 0
        for r in rows:
            pid = r["id"]
            if pid in parsed_tmp:
                id_hit += 1
                if parsed_tmp[pid] == r["en"]:
                    id_en_exact += 1
        for pid, text in parsed_tmp.items():
            if pid not in by_id and text in unique_en:
                relocated += 1

        print(
            f"{scene_name}: MonoBehaviour TMP(1,3646)={len(parsed_tmp)}, manifest={len(rows)}, "
            f"id_hit={id_hit}, id_en_exact={id_en_exact}, relocated_by_en={relocated}"
        )


def analyze_fonts(env, manifest: dict) -> None:
    print("\n=== 4. Fonts (27 objects) ===")
    by_type_name: dict[tuple[str, str], list] = defaultdict(list)
    for o in env.objects:
        t = o.type.name
        if t in ("Material", "Texture2D", "MonoBehaviour"):
            n = asset_name(o)
            if n:
                by_type_name[(t, n)].append(o)

    missing = 0
    ambiguous = 0
    exact_orig = 0
    diff_orig = []

    for item in manifest["fonts"]:
        key = (item["type"], item["name"])
        cands = by_type_name.get(key, [])
        if len(cands) == 0:
            missing += 1
            print(f"  MISSING: {key}")
            continue
        if len(cands) > 1:
            ambiguous += 1
            print(f"  AMBIGUOUS: {key} -> {[c.path_id for c in cands]}")
            continue
        obj = cands[0]
        raw = obj.get_raw_data()
        h = sha256_bytes(raw)
        same_id = obj.path_id == item["id"]
        same_size = len(raw) == item["orig_size"]
        same_hash = h == item["orig_sha256"]
        if same_id and same_size and same_hash:
            exact_orig += 1
        else:
            diff_orig.append((item, obj, raw, same_id, same_size, same_hash))

    print(
        f"Fonts summary: total={len(manifest['fonts'])}, missing={missing}, "
        f"ambiguous={ambiguous}, exact_orig_match={exact_orig}, diff_orig={len(diff_orig)}"
    )

    for item, obj, mac_raw, same_id, same_size, same_hash in diff_orig:
        win_bin = (FONT_DIR / item["data_file"]).read_bytes()
        print(
            f"\n  [DIFF] {item['type']:13s} {item['name']}\n"
            f"    win_id={item['id']} mac_id={obj.path_id} (same_id={same_id})\n"
            f"    win_orig_size={item['orig_size']} mac_orig_size={len(mac_raw)} win_new_size={len(win_bin)} (same_size={same_size}, same_hash={same_hash})"
        )
        try:
            tree = obj.read_typetree()
            if item["type"] == "Texture2D":
                print(
                    f"    mac Texture2D: {tree.get('m_Width')}x{tree.get('m_Height')} "
                    f"fmt={tree.get('m_TextureFormat')} mip={tree.get('m_MipCount')} "
                    f"image_data_len={len(tree.get('image data', b''))} "
                    f"stream={tree.get('m_StreamData')}"
                )
            elif item["type"] == "Material":
                print(f"    mac Material: m_Shader={tree.get('m_Shader')} keywords={tree.get('m_ValidKeywords') or tree.get('m_ShaderKeywords')}")
            elif item["type"] == "MonoBehaviour":
                print(
                    f"    mac MonoBehaviour: m_Script={tree.get('m_Script')} "
                    f"material={tree.get('material')} atlas={tree.get('atlas')}"
                )
        except Exception as e:
            print(f"    typetree read err: {e}")


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    print(f"Loaded manifest: {manifest['name']} v{manifest['patch_version']} (base_build={manifest['base_build']})")

    env_main = UnityPy.load(str(ORIG_DIR / "sharedassets0.assets"))
    print(f"Loaded original/macos/sharedassets0.assets: {len(env_main.objects)} objects")

    analyze_story(env_main, manifest)
    analyze_tables(env_main, manifest)
    analyze_scenes(manifest)
    analyze_fonts(env_main, manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
