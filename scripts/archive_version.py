#!/usr/bin/env python3
"""Files a mod's current release under mods/<id>/versions/<version>/ so it stays installable after a newer one
replaces it (the patcher's version list):

    python3 scripts/archive_version.py <id>             copies mod.json and the mod file there
    python3 scripts/archive_version.py --backfill <id>  also every earlier version in git history that isn't there

Run it before putting a new release into mods/<id>/. The copy's mod.json keeps only what can differ per version
(version, game, needs, conflicts, changes) plus the date; name, author and description come from the current one.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
KEEP = ("version", "game", "needs", "conflicts", "changes", "date")
ICONS = ("icon.png", "icon.jpg")


def mod_file(folder):
    files = [f for f in folder.iterdir() if f.is_file() and f.name not in ("mod.json",) + ICONS and not f.name.startswith(".")]
    if len(files) != 1:
        raise SystemExit(f"{folder}: needs exactly one mod file, found {len(files)}")
    return files[0]


def store(mod, meta, name, data, date=None):
    version = str(meta.get("version", "")).strip()
    if not version or "/" in version or version.startswith("."):
        raise SystemExit(f"{mod}: no usable version in mod.json")
    dest = MODS / mod / "versions" / version
    if dest.exists():
        return False
    # the same file under another version name (a renamed release) is left out
    digest = hashlib.sha256(data).hexdigest()
    for other in [MODS / mod / name] + list((MODS / mod / "versions").glob(f"*/{name}")):
        if other.is_file() and hashlib.sha256(other.read_bytes()).hexdigest() == digest:
            print(f"{mod} {version}: the same file as {other.relative_to(MODS)}, left out")
            return False
    dest.mkdir(parents=True)
    (dest / name).write_bytes(data)
    kept = {k: meta[k] for k in KEEP if k in meta}
    if date and "date" not in kept:
        kept["date"] = date
    (dest / "mod.json").write_text(json.dumps(kept, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"mods/{mod}/versions/{version}/{name}")
    return True


def archive(mod):
    folder = MODS / mod
    meta = json.loads((folder / "mod.json").read_text(encoding="utf-8"))
    f = mod_file(folder)
    date = git("log", "-1", "--format=%cs", "--", str(f.relative_to(ROOT))).strip() or None
    store(mod, meta, f.name, f.read_bytes(), date)


def git(*args, binary=False):
    out = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True)
    return out.stdout if binary else out.stdout.decode("utf-8", "replace")


def backfill(mod):
    """each version the mod had in git history, from the last commit that had it"""
    folder = MODS / mod
    current = json.loads((folder / "mod.json").read_text(encoding="utf-8"))
    name = mod_file(folder).name
    seen = {current.get("version")}
    for line in git("log", "--format=%H %cs", "--", f"mods/{mod}/mod.json").splitlines():
        commit, date = line.split()
        try:
            meta = json.loads(git("show", f"{commit}:mods/{mod}/mod.json"))
            data = git("show", f"{commit}:mods/{mod}/{name}", binary=True)
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            continue
        v = meta.get("version")
        if v in seen:
            continue
        seen.add(v)
        store(mod, meta, name, data, date)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "--backfill":
        for m in args[1:] or sorted(p.name for p in MODS.iterdir() if p.is_dir()):
            backfill(m)
    else:
        for m in args:
            archive(m)
