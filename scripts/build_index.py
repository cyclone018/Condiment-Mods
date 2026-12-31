#!/usr/bin/env python3
"""Builds index.json, the list the Condiment Standalone Patcher shows under Mods > Browse.

Each mod is a folder mods/<id>/ holding a mod.json and exactly one mod file (.dll, .so or .zip):

    mods/my-mod/mod.json      {"name": "My Mod", "author": "me", "version": "1.0.0",
                               "description": "What it does.", "game": "20261221A"}
    mods/my-mod/MyMod.dll

Optional in mod.json:
    "game"       the game version the mod was made for
    "needs"      ids of mods it needs (installed with it): ["tubekit"], or "<list>:<id>" for another list
    "conflicts"  ids of mods it doesn't work with (the patcher warns)
    "changes"    what's new in this version (shown before an update and on the mod's page)
    "tags"       ["gameplay", ...];  "home" an https page;  "license"
An icon.png (or icon.jpg, at most 512 KB) next to mod.json is the mod's icon in the patcher.

Past versions: mods/<id>/versions/<version>/ holds an older release, a mod.json (at least "version"; the rest
is taken from the current mod.json when left out) and its one mod file, under the same file name as the current
one. They go into the entry's "older_versions", newest first, so the patcher can offer them (patcher 0.3.0 and newer;
older ones ignore the key). scripts/archive_version.py <id> files the current release there before a new one
replaces it.
The size and SHA-256 of the file are filled in here, and the patcher checks the hash after downloading.
Exits non-zero on a bad entry.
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
ICONS = ("icon.png", "icon.jpg")
REF = re.compile(r"^([a-z0-9]+:)?[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def version_key(v):
    """1.2.3-beta.4 -> comparable (a release after its pre-releases); unknown forms sort first"""
    m = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-+](.*))?$", v.strip())
    if not m:
        return (-1, -1, -1, 0, v)
    pre = m.group(4)
    return tuple(int(x or 0) for x in m.group(1, 2, 3)) + ((1, "") if pre is None else (0, pre))


def mod_file(folder: Path):
    files = [f for f in folder.iterdir() if f.is_file() and f.name not in ("mod.json",) + ICONS and not f.name.startswith(".")]
    if len(files) != 1:
        raise ValueError(f"needs exactly one mod file next to mod.json, found {len(files)}")
    f = files[0]
    if not FILE.match(f.name):
        raise ValueError(f"{f.name}: must be a .dll, .so or .zip with a plain file name")
    data = f.read_bytes()
    if len(data) > MAX_SIZE:
        raise ValueError(f"{f.name}: over 95 MB")
    return f, data


def refs(meta, out):
    for key in ("needs", "conflicts", "tags"):
        v = meta.get(key)
        if v is None:
            continue
        if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
            raise ValueError(f"\"{key}\" must be a list of texts")
        if key != "tags":
            for x in v:
                if not REF.match(x):
                    raise ValueError(f"\"{key}\": {x!r} isn't a mod id")
        out[key] = [x.strip() for x in v]


def past_versions(folder: Path, current: dict, current_meta: dict):
    """mods/<id>/versions/<version>/: the older releases, newest first"""
    root = folder / "versions"
    if not root.is_dir():
        return []
    out = []
    for vf in sorted(p for p in root.iterdir() if p.is_dir()):
        where = f"versions/{vf.name}"
        meta_path = vf / "mod.json"
        if not meta_path.is_file():
            raise ValueError(f"{where}: no mod.json")
        meta = {**{k: v for k, v in current_meta.items() if k not in ("changes", "needs", "conflicts", "game")},
                **json.loads(meta_path.read_text(encoding="utf-8"))}
        version = str(meta.get("version", "")).strip()
        if version != vf.name:
            raise ValueError(f"{where}: its mod.json says version {version!r}; the folder must be named after it")
        if version == current["version"]:
            raise ValueError(f"{where}: is the current version too")
        f, data = mod_file(vf)
        if f.name != current["file"]:
            raise ValueError(f"{where}: its file is {f.name}, the current one {current['file']}: "
                             "the patcher knows a mod by its file name")
        v = {"version": version, "path": f"mods/{folder.name}/versions/{vf.name}/{f.name}",
             "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if isinstance(meta.get("game"), str) and meta["game"].strip():
            v["game"] = meta["game"].strip()
        refs({k: meta[k] for k in ("needs", "conflicts") if k in meta}, v)
        if isinstance(meta.get("changes"), str) and meta["changes"].strip():
            v["changes"] = meta["changes"].strip()
        if isinstance(meta.get("date"), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", meta["date"]):
            v["date"] = meta["date"]
        out.append(v)
    out.sort(key=lambda v: version_key(v["version"]), reverse=True)
    return out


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
    f, data = mod_file(folder)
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
    refs(meta, out)
    for key in ("changes", "license"):
        if isinstance(meta.get(key), str) and meta[key].strip():
            out[key] = meta[key].strip()
    if isinstance(meta.get("home"), str) and meta["home"].startswith("https://"):
        out["home"] = meta["home"].strip()
    for icon in ICONS:
        if (folder / icon).is_file():
            if (folder / icon).stat().st_size > 512 * 1024:
                raise ValueError(f"{icon}: over 512 KB")
            out["icon"] = f"mods/{folder.name}/{icon}"
            break
    if isinstance(meta.get("date"), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", meta["date"]):
        out["date"] = meta["date"]
    versions = past_versions(folder, out, meta)
    if versions:
        out["older_versions"] = versions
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
    ids = {m["id"] for m in mods}
    for m in mods:   # a needed or conflicting mod of this list must be in it
        for key in ("needs", "conflicts"):
            for x in m.get(key, []):
                if ":" not in x and x not in ids:
                    bad.append(f"mods/{m['id']}: \"{key}\" names {x}, which isn't in the list")
    if bad:
        print("\n".join(bad), file=sys.stderr)
        sys.exit(1)
    (ROOT / "index.json").write_text(json.dumps({"format": 1, "mods": mods}, indent=2) + "\n", encoding="utf-8")
    print(f"index.json: {len(mods)} mod(s)")


if __name__ == "__main__":
    main()
