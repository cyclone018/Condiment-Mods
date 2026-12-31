# Condiment Mods

Mods for **Condiment Standalone**, the Quest modloader for Hotdogs, Horseshoes and Hand Grenades 2.
The Condiment Standalone Patcher lists everything here under **Mods > Browse**: tap **Install**, then
**Update mods** to put it in the game.

## Adding a mod

Each mod is one folder under `mods/`, holding a `mod.json` and exactly one mod file:

```
mods/my-mod/
  mod.json
  MyMod.dll          (or a native mod .so, or a mod package .zip)
```

`mod.json`:

```json
{
  "name": "My Mod",
  "author": "your name",
  "version": "1.0.0",
  "description": "One or two sentences on what it does.",
  "game": "20261221A"
}
```

- The folder name is the mod's id: letters, digits, `.`, `_` or `-`.
- `game` is optional: the game version the mod was made for. The patcher points out a mismatch.
- The mod file goes into the game the same way as one added with **Add mods...** in the patcher:
  a `.dll` to `BepInEx/plugins/`, a `.so` to `mods/`, and a `.zip` by its `BepInEx/plugins/`,
  `BepInEx/config/` and `mods/` folders.
- File names must be unique across all mods, and each file must be under 95 MB.
- Optional, for patcher 0.2.0 and newer:
  - `needs`: ids of mods it needs, e.g. `["tubekit"]`; the patcher installs them with it. Use `"<list>:<id>"`
    for a mod in another list.
  - `conflicts`: ids of mods it doesn't work with; the patcher warns before installing or updating the game.
  - `changes`: what's new in this version, shown before an update and on the mod's page.
  - `tags` (e.g. `["gameplay"]`), `home` (an https page) and `license`, shown on the mod's page.
  - An `icon.png` (or `icon.jpg`, at most 512 KB) next to `mod.json` is the mod's icon.

### Your own list

The patcher's **Browse > Repositories...** adds any GitHub repository laid out like this one (an `index.json` at its
top, built by `scripts/build_index.py`). Its mods show as not reviewed, and the patcher warns before installing them.

## Updating a mod

First file the current release away with `python3 scripts/archive_version.py my-mod`, so players can still go
back to it (see Past versions). Then replace the file in its folder and raise `version` in `mod.json`. Keep the folder name and the file name the same:
they're how the patcher knows it's the same mod. Players who installed the mod from **Browse** get the new
version automatically the next time they open the patcher (marked with a ● badge), unless `game` names a
different game version than the one they have; then it shows as **Update** in Browse instead. The game gets it
with their next **Update game**. A player who picked a version by hand stays on it until they pick another.

When the change lands on `main`, a GitHub Action rebuilds `index.json` with each file's size and
SHA-256. The patcher checks the hash after downloading, so don't edit `index.json` by hand.
To check a change locally: `python3 scripts/build_index.py`.

## Past versions

Players can pick an older version of a mod on its page in the patcher (patcher 0.3.0 and newer), for example when
a new release breaks something for them. Past releases live next to the current one:

```
mods/my-mod/
  mod.json             the current release
  MyMod.dll
  versions/
    1.0.0/
      mod.json         {"version": "1.0.0", "changes": "...", "date": "2026-12-30"}
      MyMod.dll        same file name as the current one
```

- Before replacing a mod with a new release, file the current one away:
  `python3 scripts/archive_version.py my-mod`. Releases pulled in by the release watcher are filed away
  automatically.
- A past version's `mod.json` needs only `version` (the folder's name). `game`, `needs`, `conflicts`,
  `changes` and `date` are its own; name, author and description come from the current `mod.json`.
- To drop a past version, delete its folder.

## Mods that follow their own releases

A mod whose author publishes it as GitHub releases can be followed instead of updated by hand: add it to
`scripts/watch.json` (its folder, the release repo, the release file, whether pre-releases count, and the
`mod.json` text). Every 3 hours the **Watch mod releases** action checks those repos; a newer release goes
straight onto `main` (the file into `mods/<id>/`, its version into `mod.json`, and a new `index.json`), so the
patcher offers it like any other update. A release file can be a `.dll`, `.so` or `.zip`, or a Scotland2 `.qmod`
holding one native mod: its `.so` is shipped as is. A release that renames the file, or a `.qmod` with libraries
or file copies, is skipped with a warning for a person to look at. To check by hand:
`python3 scripts/watch_releases.py check`, or run the action from the Actions tab.

Followed now: **H3Lib** ([h3lib/h3lib](https://github.com/h3lib/h3lib)) and **TUNR** ([tomTTFB/tunr](https://github.com/tomTTFB/tunr)), pre-releases
included.

## Quest ratings

`quest-ratings.json` says how each mod did when it was tried on a Quest, like Valve's Steam Deck ratings. The patcher
(0.2.1 and later) shows it as a badge on every mod, in Browse, RETUBED and Installed, and the mod's page says why.

| Badge | Means |
| --- | --- |
| **Functional** | Tried on Quest: it starts, everything it hooks into is in place (through the compat layer's stand-ins where the Quest build differs), and a Facility run went through with no errors from it. The reason says what was seen working and what wasn't tried. |
| **Borked** | Tried on Quest and it doesn't work there. The reason says why, and whether a fix is coming. |
| **Not Tested** | Nobody has tried it on Quest yet, or only an older version was tried. |

A rating belongs to the version that was tested. When a mod gets a newer version, it shows Not Tested until someone
tries the new one; the page still says how the old version did.

```json
{"format": 1, "mods": {
  "retubed:retubed.mods.nointros": {"rating": "functional", "version": "1.2.5", "game": "20261221A",
    "tested": "2026-12-29", "why": "What works and what doesn't, and why."}}}
```

Keys are `<list>:<mod id>`: `condiment:` for this list, `retubed:` for RETUBED-Mods.

## License

Each mod keeps its own author's license; say which in the mod's description or in its package.
The index script is MIT.
