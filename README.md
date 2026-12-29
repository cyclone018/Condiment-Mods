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

## Updating a mod

Replace the file in its folder and raise `version` in `mod.json`. Keep the folder name and the file name the same:
they're how the patcher knows it's the same mod. Players who installed the mod from **Browse** get the new
version automatically the next time they open the patcher (marked with a ● badge), unless `game` names a
different game version than the one they have; then it shows as **Update** in Browse instead. The game gets it
with their next **Update game**. Git history keeps every earlier version.

When the change lands on `main`, a GitHub Action rebuilds `index.json` with each file's size and
SHA-256. The patcher checks the hash after downloading, so don't edit `index.json` by hand.
To check a change locally: `python3 scripts/build_index.py`.

## Mods that follow their own releases

A mod whose author publishes it as GitHub releases can be followed instead of updated by hand: add it to
`scripts/watch.json` (its folder, the release repo, the release file, whether pre-releases count, and the
`mod.json` text). Every 3 hours the **Watch mod releases** action checks those repos; a newer release goes
straight onto `main` (the file into `mods/<id>/`, its version into `mod.json`, and a new `index.json`), so the
patcher offers it like any other update. A release file can be a `.dll`, `.so` or `.zip`, or a Scotland2 `.qmod`
holding one native mod: its `.so` is shipped as is. A release that renames the file, or a `.qmod` with libraries
or file copies, is skipped with a warning for a person to look at. To check by hand:
`python3 scripts/watch_releases.py check`, or run the action from the Actions tab.

Followed now: **H3Lib** ([h3lib/h3lib](https://github.com/h3lib/h3lib), pre-releases included).

## License

Each mod keeps its own author's license; say which in the mod's description or in its package.
The index script is MIT.
