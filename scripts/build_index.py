#!/usr/bin/env python3
"""Builds index.json, the list the Condiment Standalone Patcher shows under Mods > Browse.

Each mod is a folder mods/<id>/ holding a mod.json and exactly one mod file (.dll, .so or .zip):

    mods/my-mod/mod.json      {"name": "My Mod", "author": "me", "version": "1.0.0",
                               "description": "What it does.", "game": "20261221A"}
    mods/my-mod/MyMod.dll

"game" is optional: the game version the mod was made for. The size and SHA-256 of the file are
filled in here, and the patcher checks the hash after downloading. Exits non-zero on a bad entry.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,127}\.(dll|so|zip)$", re.IGNORECASE)
MAX_SIZE = 95 * 1024 * 1024  # GitHub refuses files over 100 MB
REQUIRED = ("name", "author", "version", "description")


def entry(folder: Path):
    if not ID.match(folder.name):
        raise ValueError("folder name must be letters, digits, '.', '_' or '-'")
    meta_path = folder / "mod.json"
    if not meta_path.is_file():
        raise ValueError("no mod.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    for key in REQUIRED:
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"mod.json needs a text \"{key}\"")
    files = [f for f in folder.iterdir() if f.is_file() and f.name != "mod.json" and not f.name.startswith(".")]
    if len(files) != 1:
        raise ValueError(f"needs exactly one mod file next to mod.json, found {len(files)}")
    f = files[0]
    if not FILE.match(f.name):
        raise ValueError(f"{f.name}: must be a .dll, .so or .zip with a plain file name")
    data = f.read_bytes()
    if len(data) > MAX_SIZE:
        raise ValueError(f"{f.name}: over 95 MB")
    out = {
        "id": folder.name,
        "name": meta["name"].strip(),
        "author": meta["author"].strip(),
        "version": meta["version"].strip(),
        "description": meta["description"].strip(),
        "file": f.name,
        "path": f"mods/{folder.name}/{f.name}",
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    if isinstance(meta.get("game"), str) and meta["game"].strip():
        out["game"] = meta["game"].strip()
    return out


def main():
    mods, bad, names = [], [], {}
    for folder in sorted(p for p in MODS.iterdir() if p.is_dir()) if MODS.is_dir() else []:
        try:
            e = entry(folder)
        except Exception as ex:  # noqa: BLE001 - report every bad folder, then fail
            bad.append(f"mods/{folder.name}: {ex}")
            continue
        key = e["file"].lower()
        if key in names:
            bad.append(f"mods/{folder.name}: file name {e['file']} is already used by mods/{names[key]}")
            continue
        names[key] = folder.name
        mods.append(e)
    if bad:
        print("\n".join(bad), file=sys.stderr)
        sys.exit(1)
    (ROOT / "index.json").write_text(json.dumps({"format": 1, "mods": mods}, indent=2) + "\n", encoding="utf-8")
    print(f"index.json: {len(mods)} mod(s)")


if __name__ == "__main__":
    main()
