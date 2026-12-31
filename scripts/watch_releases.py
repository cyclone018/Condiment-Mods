#!/usr/bin/env python3
"""Follows other people's GitHub releases for mods listed in scripts/watch.json.

    python3 scripts/watch_releases.py check          JSON list of mods with a newer release than mods/<id>/mod.json
    python3 scripts/watch_releases.py apply <id>     puts that release's file in mods/<id>/ and raises its version
                                                     (the one it replaces goes to mods/<id>/versions/ first)

A watch entry:

    {"mod": "<folder under mods/>", "repo": "owner/name", "asset": "<release file name>",
     "prereleases": true, "mod.json": {"name": ..., "author": ..., "description": ...}}

The asset may be a .dll, .so or .zip (stored under the same name), or a Scotland2 .qmod with one native mod
file and nothing else: that .so is stored as is, since Condiment loads every .so in the game's mods/ folder.
A mod keeps its file name across versions (the patcher knows a mod by it), so a release that renames it stops
here for a person to look at. The mod.json text comes from watch.json, never from the release; "game" comes
from the qmod's packageVersion. Set GITHUB_TOKEN to avoid the API's rate limit.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
WATCH = ROOT / "scripts" / "watch.json"
MAX_SIZE = 95 * 1024 * 1024
PLAIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,127}\.(dll|so|zip)$", re.IGNORECASE)
API = "https://api.github.com"


def request(url, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": "condiment-mods-watch", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
        return r.read()


def version_key(v):
    """1.2.3-beta.4 -> comparable; None when it isn't such a version"""
    m = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-+](.*))?$", v.strip())
    if not m:
        return None
    nums = tuple(int(x or 0) for x in m.group(1, 2, 3))
    pre = m.group(4)
    # a release (no suffix) comes after its pre-releases
    return nums + ((1, "") if pre is None else (0, pre))


def newest(entry):
    """the newest published release that has the asset, or None"""
    releases = json.loads(request(f"{API}/repos/{entry['repo']}/releases?per_page=30"))
    for rel in sorted(releases, key=lambda r: r.get("published_at") or "", reverse=True):
        if rel.get("draft") or (rel.get("prerelease") and not entry.get("prereleases")):
            continue
        asset = next((a for a in rel.get("assets", []) if a.get("name") == entry["asset"]), None)
        if asset:
            return rel, asset
    return None


def current(mod):
    path = MODS / mod / "mod.json"
    return json.loads(path.read_text(encoding="utf-8")).get("version", "") if path.is_file() else None


def load_watch():
    return json.loads(WATCH.read_text(encoding="utf-8"))["watch"]


def check():
    updates = []
    for entry in load_watch():
        found = newest(entry)
        if not found:
            print(f"{entry['mod']}: no release of {entry['repo']} has {entry['asset']}", file=sys.stderr)
            continue
        rel, asset = found
        version = rel["tag_name"].lstrip("v")
        have = current(entry["mod"])
        if have is not None:
            a, b = version_key(version), version_key(have)
            if version == have or (a and b and a <= b):
                print(f"{entry['mod']}: {have} is current", file=sys.stderr)
                continue
        updates.append({"mod": entry["mod"], "from": have, "version": version, "release": rel["html_url"],
                        "repo": entry["repo"], "asset": asset["name"]})
    print(json.dumps(updates))


def native_from_qmod(data):
    """the one .so of a Scotland2 qmod, and its game version"""
    z = zipfile.ZipFile(io.BytesIO(data))
    manifest = json.loads(z.read("mod.json"))
    mods = list(manifest.get("modFiles") or []) + list(manifest.get("lateModFiles") or [])
    extra = [k for k in ("libraryFiles", "fileCopies", "dependencies") if manifest.get(k)]
    if extra:
        raise SystemExit(f"the qmod has {', '.join(extra)}: Condiment-Mods can't ship that as one file")
    if len(mods) != 1 or not mods[0].endswith(".so"):
        raise SystemExit(f"the qmod has {len(mods)} mod files; Condiment-Mods ships exactly one .so")
    return mods[0], z.read(mods[0]), manifest.get("packageVersion")


def apply(mod):
    entry = next((e for e in load_watch() if e["mod"] == mod), None)
    if not entry:
        raise SystemExit(f"{mod} is not in scripts/watch.json")
    rel, asset = newest(entry)
    data = request(asset["browser_download_url"], accept="application/octet-stream")
    digest = asset.get("digest")
    if digest and digest.startswith("sha256:") and digest[7:] != hashlib.sha256(data).hexdigest():
        raise SystemExit(f"{asset['name']}: the download doesn't match the release's SHA-256")

    game = None
    if asset["name"].lower().endswith(".qmod"):
        name, payload, game = native_from_qmod(data)
    else:
        name, payload = asset["name"], data
    if not PLAIN.match(name):
        raise SystemExit(f"{name}: not a plain .dll, .so or .zip file name")
    if len(payload) > MAX_SIZE:
        raise SystemExit(f"{name}: over 95 MB")

    folder = MODS / mod
    folder.mkdir(parents=True, exist_ok=True)
    old = [f for f in folder.iterdir() if f.is_file() and f.name not in ("mod.json", "icon.png", "icon.jpg") and not f.name.startswith(".")]
    if old and [f.name for f in old] != [name]:
        raise SystemExit(f"the release's file is {name}, the mod's is {', '.join(f.name for f in old)}: "
                         "a renamed file is a different mod to the patcher, so a person has to decide")
    if old and (folder / "mod.json").is_file():
        # the release being replaced stays installable from the patcher's version list
        subprocess.run([sys.executable, str(ROOT / "scripts" / "archive_version.py"), mod], check=True)
    (folder / name).write_bytes(payload)

    meta = dict(entry["mod.json"])
    meta["version"] = rel["tag_name"].lstrip("v")
    if game:
        meta["game"] = game
    (folder / "mod.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"mod": mod, "version": meta["version"], "file": name, "size": len(payload),
                      "sha256": hashlib.sha256(payload).hexdigest(), "game": game,
                      "release": rel["html_url"], "asset_sha256": hashlib.sha256(data).hexdigest()}))


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        check()
    elif sys.argv[1:2] == ["apply"] and len(sys.argv) == 3:
        apply(sys.argv[2])
    else:
        raise SystemExit(__doc__)
