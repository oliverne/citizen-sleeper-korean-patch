#!/usr/bin/env python3
"""Extract Citizen Sleeper Windows Korean patch v1.0 PyInstaller archive."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
import zipfile
import zlib
from pathlib import Path

PYINSTALLER_COOKIE_MAGIC = b"MEI\x0c\x0b\x0a\x0b\x0e"
COOKIE_SIZE = 88  # PyInstaller 2.1+ CArchive cookie size
DEFAULT_EXE = Path("sources/시티즌 슬리퍼(Citizen Sleeper)한글패치v1.0.exe")
DEFAULT_OUT = Path("sources/win-patch-v1.0")


def parse_carchive(data: bytes) -> tuple[int, dict[str, tuple[str, int, int, int, int]]]:
    """Parse PyInstaller CArchive cookie and table of contents."""
    cookie_pos = data.rfind(PYINSTALLER_COOKIE_MAGIC)
    if cookie_pos == -1:
        raise ValueError("PyInstaller CArchive cookie not found in executable")

    pkg_len, toc_pos, toc_len, _pyver = struct.unpack_from("!iiii", data, cookie_pos + 8)
    overlay_pos = cookie_pos + COOKIE_SIZE - pkg_len

    pos = overlay_pos + toc_pos
    end = pos + toc_len
    entries: dict[str, tuple[str, int, int, int, int]] = {}
    while pos < end:
        entry_size, entry_pos, cmpr_len, uncmpr_len, cmpr_flag, type_flag = struct.unpack_from(
            "!IIIIBB", data, pos
        )
        name = data[pos + 18 : pos + entry_size].rstrip(b"\x00").decode("utf-8", errors="replace")
        entries[name] = (chr(type_flag), entry_pos, cmpr_len, uncmpr_len, cmpr_flag)
        pos += entry_size

    return overlay_pos, entries


def read_entry(
    data: bytes, overlay_pos: int, entries: dict[str, tuple[str, int, int, int, int]], name: str
) -> bytes:
    """Read and decompress a single CArchive TOC entry."""
    if name not in entries:
        raise KeyError(f"Missing CArchive entry: {name}")
    _tf, epos, clen, _ulen, cflag = entries[name]
    raw = data[overlay_pos + epos : overlay_pos + epos + clen]
    return zlib.decompress(raw) if cflag else raw


def verify_fonts(data_dir: Path, manifest: dict) -> int:
    """Verify size and SHA-256 of all extracted font binaries against manifest."""
    fonts = manifest.get("fonts", [])
    for entry in fonts:
        rel = entry["data_file"]
        target = data_dir / rel
        if not target.is_file():
            raise FileNotFoundError(f"Missing extracted font file: {target}")
        raw = target.read_bytes()
        expected_size = entry["new_size"]
        if len(raw) != expected_size:
            raise ValueError(
                f"Size mismatch for {rel}: got {len(raw)}, expected {expected_size}"
            )
        digest = hashlib.sha256(raw).hexdigest()
        expected_hash = entry["new_sha256"]
        if digest != expected_hash:
            raise ValueError(
                f"SHA-256 mismatch for {rel}: got {digest}, expected {expected_hash}"
            )
    return len(fonts)


def extract_patch(exe_path: Path, out_dir: Path) -> None:
    """Extract patch zip, installer .pyc, and verify font payloads."""
    if not exe_path.is_file():
        raise FileNotFoundError(f"Executable not found: {exe_path}")

    data = exe_path.read_bytes()
    overlay_pos, entries = parse_carchive(data)

    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. Extract citizen_sleeper_patch_data.zip and unpack to data/
    zip_bytes = read_entry(data, overlay_pos, entries, "citizen_sleeper_patch_data.zip")
    zip_out = out_dir / "citizen_sleeper_patch_data.zip"
    zip_out.write_bytes(zip_bytes)

    data_root = data_dir.resolve()
    with zipfile.ZipFile(zip_out, "r") as zf:
        for member in zf.infolist():
            dest = (data_root / member.filename).resolve()
            if not dest.is_relative_to(data_root):
                raise ValueError(f"Unsafe path in archive: {member.filename}")
        zf.extractall(data_dir)

    # 2. Extract Citizen_Sleeper_Installer_v1 as .pyc using PYZ.pyz magic header
    pyz_bytes = read_entry(data, overlay_pos, entries, "PYZ.pyz")
    if not pyz_bytes.startswith(b"PYZ\x00"):
        raise ValueError(f"Unexpected PYZ.pyz header: {pyz_bytes[:8]!r}")
    pyc_magic = pyz_bytes[4:8]
    installer_code = read_entry(data, overlay_pos, entries, "Citizen_Sleeper_Installer_v1")
    pyc_out = out_dir / "Citizen_Sleeper_Installer_v1.pyc"
    pyc_out.write_bytes(pyc_magic + b"\x00" * 12 + installer_code)

    # 3. Verify manifest & font binaries
    manifest_path = data_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified_count = verify_fonts(data_dir, manifest)

    print(f"Extracted to: {out_dir}")
    print(f"name: {manifest.get('name')}")
    print(f"patch_version: {manifest.get('patch_version')}")
    print(f"base_build: {manifest.get('base_build')}")
    print(f"expected: {json.dumps(manifest.get('expected'), ensure_ascii=False)}")
    print(f"fonts verified: {verified_count}/{len(manifest.get('fonts', []))} verified")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract Citizen Sleeper Windows v1.0 Korean patch PyInstaller archive."
    )
    parser.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="Path to patch .exe")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output directory")
    args = parser.parse_args()

    try:
        extract_patch(args.exe, args.out)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
