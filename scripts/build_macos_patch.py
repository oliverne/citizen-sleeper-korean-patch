#!/usr/bin/env python3
"""Build patched macOS Citizen Sleeper Unity assets from original/macos and Windows v1.0 patch data."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import UnityPy

DEFAULT_ORIG = Path("original/macos")
DEFAULT_MANIFEST = Path("sources/win-patch-v1.0/data/manifest.json")
DEFAULT_OUT = Path("patched/macos")

MAC_TMP_UI_SCRIPT = (1, 3646)
MAC_FONT_SCRIPT = (1, 1781)
MAC_SHADER_PID = 219
ATLAS_DIM = 4096
ATLAS_BYTES = ATLAS_DIM * ATLAS_DIM


def getstr(data: bytes, offset: int) -> tuple[str, int]:
    """Read a length-prefixed, 4-byte-aligned UTF-8 Unity string."""
    if offset + 4 > len(data):
        raise ValueError("String length outside asset")
    length = struct.unpack_from("<I", data, offset)[0]
    if length > 32_000_000 or offset + 4 + length > len(data):
        raise ValueError(f"Invalid serialized string length: {length}")
    end = (offset + 4 + length + 3) & -4
    if end > len(data):
        raise ValueError("Invalid string alignment")
    return data[offset + 4 : offset + 4 + length].decode("utf-8"), end


def packstr(value: str) -> bytes:
    """Serialize a UTF-8 string with u32 length prefix and 4-byte zero padding."""
    raw = value.encode("utf-8")
    pad = (-len(raw)) & 3
    return struct.pack("<I", len(raw)) + raw + (b"\x00" * pad)


def replace_segments(raw: bytes, edits: list[tuple[int, int, bytes]]) -> bytes:
    """Replace non-overlapping byte ranges [start:end] in raw."""
    if not edits:
        return raw
    edits_sorted = sorted(edits, key=lambda e: e[0])
    out = bytearray()
    cursor = 0
    for start, end, replacement in edits_sorted:
        if start < cursor:
            raise ValueError("Overlapping byte edits")
        out.extend(raw[cursor:start])
        out.extend(replacement)
        cursor = end
    out.extend(raw[cursor:])
    return bytes(out)


def asset_name(obj) -> str:
    """Read object m_Name safely without full MonoBehaviour typetree deserialization."""
    if obj.type.name == "MonoBehaviour":
        raw = obj.get_raw_data()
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


def pathparts(value: str) -> list[str | int]:
    parts: list[str | int] = []
    for p in value.split("/"):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(p)
    return parts


def get_ink_object(doc, parts: list[str | int]):
    cur = doc
    for part in parts:
        cur = cur[part]
    return cur


def set_ink_object(doc, parts: list[str | int], value: str) -> None:
    cur = doc
    for part in parts[:-1]:
        cur = cur[part]
    cur[parts[-1]] = value


def parse_table(raw: bytes, expected_name: str) -> list[tuple[str, list[tuple[int, int, str]]]]:
    """Parse TextTable MonoBehaviour binary into (key, [(start, end, text), ...])."""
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

    if len(raw) - p != 8:
        raise ValueError(f"Unsupported TextTable tail ({len(raw) - p} bytes)")
    return entries


def parse_tmp(
    raw: bytes,
    expected_script_fid: int = MAC_TMP_UI_SCRIPT[0],
    expected_script_pid: int = MAC_TMP_UI_SCRIPT[1],
) -> tuple[str, int] | None:
    """Parse TextMeshProUGUI MonoBehaviour m_text at offset 88."""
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


def parse_mac_tmp_font(raw: bytes) -> dict:
    """Parse macOS Unity 2021.3.33f1 TMP_FontAsset MonoBehaviour binary."""
    p = 0
    go_pptr = struct.unpack_from("<iq", raw, p)
    p += 12
    enabled = struct.unpack_from("<I", raw, p)[0]
    p += 4
    script_pptr = struct.unpack_from("<iq", raw, p)
    p += 12
    name, p = getstr(raw, p)

    _hash_code = struct.unpack_from("<i", raw, p)[0]
    p += 4
    mat_pptr = struct.unpack_from("<iq", raw, p)
    p += 12
    _mat_hash = struct.unpack_from("<i", raw, p)[0]
    p += 4
    _ver, p = getstr(raw, p)
    _guid, p = getstr(raw, p)
    _src_file = struct.unpack_from("<iq", raw, p)
    p += 12
    atlas_pop_mode_offset = p
    atlas_pop_mode = struct.unpack_from("<i", raw, p)[0]
    p += 4
    prefix_end = p

    # FaceInfo (Unity 2021.3 / TMP 3.0.x: int32 pointSize)
    fidx = struct.unpack_from("<i", raw, p)[0]
    p += 4
    family, p = getstr(raw, p)
    style, p = getstr(raw, p)
    pt_size, scale, upem = struct.unpack_from("<ifi", raw, p)
    p += 12
    floats_15 = struct.unpack_from("<15f", raw, p)
    p += 60

    glyph_count = struct.unpack_from("<I", raw, p)[0]
    glyph_start = p
    p += 4 + glyph_count * 52

    char_count = struct.unpack_from("<I", raw, p)[0]
    char_start = p
    p += 4 + char_count * 16

    atlas_block_start = p
    atc = struct.unpack_from("<I", raw, p)[0]
    p += 4
    atlas_textures = [struct.unpack_from("<iq", raw, p + i * 12) for i in range(atc)]
    p += atc * 12
    _atlas_tex_idx = struct.unpack_from("<i", raw, p)[0]
    p += 4
    _flags8 = raw[p : p + 8]
    p += 8
    atlas_block_end = p

    used_count = struct.unpack_from("<I", raw, p)[0]
    p += 4 + used_count * 16
    free_count = struct.unpack_from("<I", raw, p)[0]
    p += 4 + free_count * 16

    tail_start = p
    atlas_w, atlas_h, atlas_pad, atlas_rmode = struct.unpack_from("<4I", raw, tail_start + 96)

    return {
        "go_pptr": go_pptr,
        "enabled": enabled,
        "script_pptr": script_pptr,
        "name": name,
        "mat_pptr": mat_pptr,
        "atlas_pop_mode": atlas_pop_mode,
        "atlas_pop_mode_offset": atlas_pop_mode_offset,
        "prefix": raw[:prefix_end],
        "face_info": {
            "face_index": fidx,
            "family": family,
            "style": style,
            "point_size": pt_size,
            "scale": scale,
            "upem": upem,
            "floats_15": floats_15,
        },
        "glyph_count": glyph_count,
        "glyph_bytes": raw[glyph_start : char_start],
        "char_count": char_count,
        "char_bytes": raw[char_start : atlas_block_start],
        "atlas_textures": atlas_textures,
        "atlas_block": raw[atlas_block_start:atlas_block_end],
        "used_count": used_count,
        "free_count": free_count,
        "tail_offset": tail_start,
        "tail": raw[tail_start:],
        "atlas_width": atlas_w,
        "atlas_height": atlas_h,
        "atlas_padding": atlas_pad,
        "atlas_render_mode": atlas_rmode,
    }


def parse_win_tmp_font(raw: bytes) -> dict:
    """Parse Windows TMP_FontAsset .bin payload (TMP 3.2+ layout)."""
    p = 0
    p += 12 + 4 + 12  # go, enabled, script
    name, p = getstr(raw, p)
    _ver, p = getstr(raw, p)

    fidx = struct.unpack_from("<i", raw, p)[0]
    p += 4
    family, p = getstr(raw, p)
    style, p = getstr(raw, p)
    pt_size_f, scale, upem = struct.unpack_from("<ffi", raw, p)
    p += 12
    floats_15 = struct.unpack_from("<15f", raw, p)
    p += 60

    # Skip material PPtr(12), guid(str), guid2(str), creation settings / metadata up to glyph table.
    p += 12  # material PPtr
    _guid1, p = getstr(raw, p)
    _guid2, p = getstr(raw, p)
    # m_SourceFontFile PPtr (12B) + creationSettings header (pointSize, padding, packingMode, atlasW, atlasH, charSetMode, charSeq str, refFont PPtr, ...):
    # Locate exact m_GlyphTable start by verifying structural consistency:
    # u32(glyph_count) + glyph_count*52 + u32(char_count) + char_count*16 + m_AtlasTextures + 16 + 4*u32(4096,4096,pad,rmode)
    glyph_pos = -1
    for cand in range(p, len(raw) - 64, 4):
        gc = struct.unpack_from("<I", raw, cand)[0]
        if not (100 <= gc <= 20_000):
            continue
        cpos = cand + 4 + gc * 52
        if cpos + 4 > len(raw):
            continue
        cc = struct.unpack_from("<I", raw, cpos)[0]
        if cc != gc:
            continue
        after_c = cpos + 4 + cc * 16
        if after_c + 4 > len(raw):
            continue
        atc = struct.unpack_from("<I", raw, after_c)[0]
        if not (1 <= atc <= 8):
            continue
        after_at = after_c + 4 + atc * 12
        if after_at + 32 > len(raw):
            continue
        aw, ah, pad, rmode = struct.unpack_from("<4I", raw, after_at + 16)
        if aw == ATLAS_DIM and ah == ATLAS_DIM and 0 <= pad <= 64:
            glyph_pos = cand
            break

    if glyph_pos == -1:
        raise ValueError(f"Could not locate m_GlyphTable in Windows font {name!r}")

    gc = struct.unpack_from("<I", raw, glyph_pos)[0]
    cpos = glyph_pos + 4 + gc * 52
    cc = struct.unpack_from("<I", raw, cpos)[0]
    after_c = cpos + 4 + cc * 16
    atc = struct.unpack_from("<I", raw, after_c)[0]
    after_at = after_c + 4 + atc * 12
    aw, ah, pad, rmode = struct.unpack_from("<4I", raw, after_at + 16)

    used_pos = after_at + 32
    uc = struct.unpack_from("<I", raw, used_pos)[0]
    free_pos = used_pos + 4 + uc * 16
    fc = struct.unpack_from("<I", raw, free_pos)[0]

    return {
        "name": name,
        "face_info": {
            "face_index": fidx,
            "family": family,
            "style": style,
            "point_size": int(round(pt_size_f)),
            "scale": scale,
            "upem": upem,
            "floats_15": floats_15,
        },
        "glyph_count": gc,
        "glyph_bytes": raw[glyph_pos:cpos],
        "char_count": cc,
        "char_bytes": raw[cpos:after_c],
        "used_count": uc,
        "used_bytes": raw[used_pos:free_pos],
        "free_count": fc,
        "free_bytes": raw[free_pos : free_pos + 4 + fc * 16],
        "atlas_width": aw,
        "atlas_height": ah,
        "atlas_padding": pad,
        "atlas_render_mode": rmode,
    }


def pack_mac_face_info(fi: dict) -> bytes:
    """Serialize FaceInfo for macOS Unity 2021.3.33f1 TMP_FontAsset."""
    return (
        struct.pack("<i", fi["face_index"])
        + packstr(fi["family"])
        + packstr(fi["style"])
        + struct.pack("<ifi", fi["point_size"], fi["scale"], fi["upem"])
        + struct.pack("<15f", *fi["floats_15"])
    )


def extract_win_texture_pixels(tex_bin: bytes) -> bytes:
    """Extract raw 4096x4096 Alpha8 pixel buffer from Windows Texture2D .bin."""
    if len(tex_bin) < ATLAS_BYTES + 20:
        raise ValueError(f"Texture2D bin too small: {len(tex_bin)}")
    if tex_bin[-16:] != b"\x00" * 16:
        raise ValueError("Unexpected Texture2D .bin trailing bytes (expected empty m_StreamData)")
    pixel_start = len(tex_bin) - 16 - ATLAS_BYTES
    size_prefix = struct.unpack_from("<I", tex_bin, pixel_start - 4)[0]
    if size_prefix != ATLAS_BYTES:
        raise ValueError(f"Unexpected Texture2D image data length prefix: {size_prefix}")
    return tex_bin[pixel_start : pixel_start + ATLAS_BYTES]


def patch_mac_font_tail(tail: bytes, new_pad: int) -> bytes:
    """Update m_AtlasWidth/Height/Padding and m_CreationSettings dimensions in macOS tail."""
    out = bytearray(tail)
    old_w, old_h, _old_pad, _rmode = struct.unpack_from("<4I", out, 96)
    if (old_w, old_h) != (1024, 1024):
        raise ValueError(f"Unexpected macOS tail atlas dimensions at +96: {(old_w, old_h)}")
    struct.pack_into("<3I", out, 96, ATLAS_DIM, ATLAS_DIM, new_pad)

    # Update m_CreationSettings.atlasWidth / atlasHeight (1024, 1024) -> (4096, 4096)
    # Locate the unique (1024, 1024) pair after +112 inside m_CreationSettings.
    needle = struct.pack("<2I", 1024, 1024)
    hits = []
    pos = 112
    while True:
        idx = out.find(needle, pos)
        if idx == -1:
            break
        hits.append(idx)
        pos = idx + 1
    if len(hits) != 1:
        raise ValueError(f"Expected 1 CreationSettings (1024,1024) pair in tail, found {hits}")
    struct.pack_into("<2I", out, hits[0], ATLAS_DIM, ATLAS_DIM)
    return bytes(out)


def patch_story(env, manifest: dict) -> int:
    """Patch default English CS-Main Ink TextAsset."""
    story_rows = manifest["story"]
    candidates = [
        o for o in env.objects
        if o.type.name == "TextAsset" and asset_name(o) == "CS-Main Ink"
    ]
    probe_parts = pathparts(story_rows[0]["path"])
    probe_en = story_rows[0]["en"]

    selected_obj = None
    selected_tree = None
    selected_doc = None
    has_bom = False
    for o in candidates:
        tree = o.read_typetree()
        raw_script = tree["m_Script"]
        bom = raw_script.startswith("\ufeff")
        text = raw_script[1:] if bom else raw_script
        try:
            doc = json.loads(text)
            val = get_ink_object(doc, probe_parts)
            en_val = val[1:] if isinstance(val, str) and val.startswith("^") else val
            if en_val == probe_en:
                selected_obj = o
                selected_tree = tree
                selected_doc = doc
                has_bom = bom
                break
        except Exception:
            continue

    if selected_obj is None:
        raise ValueError("Default English CS-Main Ink TextAsset not found")

    exact_en = 0
    minor_diff = 0
    for row in story_rows:
        parts = pathparts(row["path"])
        cur = get_ink_object(selected_doc, parts)
        if not isinstance(cur, str) or not cur.startswith("^"):
            raise ValueError(f"Unexpected Ink node at {row['path']}: {cur!r}")
        if cur[1:] == row["en"]:
            exact_en += 1
        else:
            minor_diff += 1
        set_ink_object(selected_doc, parts, "^" + row["ko"])

    if minor_diff > 5:
        raise ValueError(f"Too many Ink source mismatches: {minor_diff}")

    serialized = json.dumps(selected_doc, ensure_ascii=False, separators=(",", ":"))
    selected_tree["m_Script"] = ("\ufeff" if has_bom else "") + serialized
    selected_obj.save_typetree(selected_tree)
    print(
        f"[story] CS-Main Ink (path_id={selected_obj.path_id}): "
        f"patched={len(story_rows)} (exact_en={exact_en}, minor_diff={minor_diff})"
    )
    return selected_obj.path_id


def patch_tables(env, manifest: dict) -> list[int]:
    """Patch CS-TextTable UI and CS-TextTable MonoBehaviours."""
    patched_ids = []
    for table_name, rows in manifest["tables"].items():
        cands = [
            o for o in env.objects
            if o.type.name == "MonoBehaviour" and asset_name(o) == table_name
        ]
        if len(cands) != 1:
            raise ValueError(f"TextTable missing or ambiguous: {table_name} ({len(cands)})")
        obj = cands[0]
        raw = obj.get_raw_data()
        entries = parse_table(raw, table_name)
        by_key = {row["key"]: row for row in rows}

        edits: list[tuple[int, int, bytes]] = []
        applied = 0
        for key, vals in entries:
            if key in by_key:
                start, end, _cur = vals[0]
                edits.append((start, end, packstr(by_key[key]["ko"])))
                applied += 1

        if applied != len(rows):
            raise ValueError(f"{table_name}: applied {applied} != manifest {len(rows)}")

        obj.set_raw_data(replace_segments(raw, edits))
        patched_ids.append(obj.path_id)
        print(f"[table] {table_name} (path_id={obj.path_id}): patched={applied}/{len(entries)}")
    return patched_ids


def patch_fonts(env, manifest: dict, data_dir: Path) -> list[int]:
    """Patch 9 Materials, 9 Texture2Ds, and 9 TMP_FontAsset MonoBehaviours for macOS."""
    by_type_name: dict[tuple[str, str], list] = defaultdict(list)
    for o in env.objects:
        if o.type.name in ("Material", "Texture2D", "MonoBehaviour"):
            n = asset_name(o)
            if n:
                by_type_name[(o.type.name, n)].append(o)

    patched_ids = []
    counts = defaultdict(int)
    for item in manifest["fonts"]:
        key = (item["type"], item["name"])
        cands = by_type_name.get(key, [])
        if len(cands) != 1:
            raise ValueError(f"Font asset missing/ambiguous: {key} ({len(cands)})")
        obj = cands[0]

        win_bin = (data_dir / item["data_file"]).read_bytes()
        if hashlib.sha256(win_bin).hexdigest() != item["new_sha256"]:
            raise ValueError(f"SHA-256 mismatch on {item['data_file']}")

        if item["type"] == "Material":
            tree = obj.read_typetree()
            if tree["m_Shader"]["m_PathID"] != MAC_SHADER_PID:
                raise ValueError(f"Unexpected macOS shader on {item['name']}: {tree['m_Shader']}")
            updated_props = []
            found_props = set()
            for k, v in tree["m_SavedProperties"]["m_Floats"]:
                if k in ("_TextureWidth", "_TextureHeight"):
                    updated_props.append((k, float(ATLAS_DIM)))
                    found_props.add(k)
                else:
                    updated_props.append((k, v))
            if found_props != {"_TextureWidth", "_TextureHeight"}:
                raise ValueError(f"Missing _TextureWidth/_TextureHeight in {item['name']}")
            tree["m_SavedProperties"]["m_Floats"] = updated_props
            obj.save_typetree(tree)

        elif item["type"] == "Texture2D":
            pixels = extract_win_texture_pixels(win_bin)
            tree = obj.read_typetree()
            tree["m_Width"] = ATLAS_DIM
            tree["m_Height"] = ATLAS_DIM
            tree["m_CompleteImageSize"] = ATLAS_BYTES
            tree["m_TextureFormat"] = 1  # Alpha8
            tree["m_MipCount"] = 1
            tree["image data"] = pixels
            tree["m_StreamData"] = {"offset": 0, "size": 0, "path": ""}
            obj.save_typetree(tree)

        elif item["type"] == "MonoBehaviour":
            mac_raw = obj.get_raw_data()
            mac_info = parse_mac_tmp_font(mac_raw)
            if mac_info["script_pptr"] != MAC_FONT_SCRIPT:
                raise ValueError(
                    f"Unexpected macOS TMP_FontAsset script on {item['name']}: {mac_info['script_pptr']}"
                )
            win_info = parse_win_tmp_font(win_bin)

            prefix = bytearray(mac_info["prefix"])
            struct.pack_into("<i", prefix, mac_info["atlas_pop_mode_offset"], 0)  # Static mode
            tail = patch_mac_font_tail(mac_info["tail"], win_info["atlas_padding"])

            new_raw = (
                bytes(prefix)
                + pack_mac_face_info(win_info["face_info"])
                + win_info["glyph_bytes"]
                + win_info["char_bytes"]
                + mac_info["atlas_block"]
                + win_info["used_bytes"]
                + win_info["free_bytes"]
                + tail
            )
            obj.set_raw_data(new_raw)

        counts[item["type"]] += 1
        patched_ids.append(obj.path_id)

    print(
        f"[fonts] patched={len(patched_ids)} "
        f"(Material={counts['Material']}, Texture2D={counts['Texture2D']}, MonoBehaviour={counts['MonoBehaviour']})"
    )
    return patched_ids


def save_unity_env(env, expected_filename: str, out_path: Path) -> None:
    """Save modified Unity SerializedFile to out_path (separate from load path)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for name, sf in env.files.items():
        if Path(name).name == expected_filename:
            out_path.write_bytes(sf.save())
            return
    raise FileNotFoundError(f"SerializedFile {expected_filename!r} not found in UnityPy env")


def patch_scene(orig_path: Path, out_path: Path, scene_name: str, manifest: dict) -> int:
    """Patch TextMeshProUGUI MonoBehaviours in level0/level1 by exact source-text match."""
    rows = manifest["scenes"][scene_name]
    en_to_ko: dict[str, str] = {}
    for row in rows:
        en = row["en"]
        ko = row["ko"]
        if en in en_to_ko and en_to_ko[en] != ko:
            raise ValueError(f"Ambiguous translation in {scene_name} for {en!r}")
        en_to_ko[en] = ko

    env = UnityPy.load(str(orig_path))
    applied = 0
    for obj in env.objects:
        if obj.type.name != "MonoBehaviour":
            continue
        raw = obj.get_raw_data()
        parsed = parse_tmp(raw, *MAC_TMP_UI_SCRIPT)
        if parsed is None:
            continue
        text, end = parsed
        if text in en_to_ko:
            obj.set_raw_data(raw[:88] + packstr(en_to_ko[text]) + raw[end:])
            applied += 1

    if applied != len(rows):
        raise ValueError(f"{scene_name}: applied {applied} != expected {len(rows)}")

    save_unity_env(env, scene_name, out_path)
    print(f"[scene] {scene_name}: patched={applied} -> {out_path}")
    return applied


def build_all(
    orig_dir: Path,
    manifest_path: Path,
    out_dir: Path,
    font_dir: Path | None = None,
) -> None:
    if orig_dir.resolve() == out_dir.resolve():
        raise ValueError("Input and output directories must be distinct")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    data_dir = font_dir if font_dir is not None else manifest_path.parent

    env_main = UnityPy.load(str(orig_dir / "sharedassets0.assets"))
    patch_story(env_main, manifest)
    patch_tables(env_main, manifest)
    patch_fonts(env_main, manifest, data_dir)
    save_unity_env(env_main, "sharedassets0.assets", out_dir / "sharedassets0.assets")
    print(f"[saved] {out_dir / 'sharedassets0.assets'}")

    for scene_name in ("level0", "level1"):
        patch_scene(orig_dir / scene_name, out_dir / scene_name, scene_name, manifest)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build patched macOS Citizen Sleeper assets.")
    parser.add_argument("--orig", type=Path, default=DEFAULT_ORIG, help="Original macOS assets directory")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to manifest.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output patched assets directory")
    parser.add_argument(
        "--font-dir",
        type=Path,
        default=None,
        help="Directory containing font/*.bin (defaults to manifest parent directory)",
    )
    args = parser.parse_args()

    build_all(args.orig, args.manifest, args.out, font_dir=args.font_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
