# Contributing to Techspeed Tarumã

How the track is made, for anyone changing it. Playing it? See the [README](README.md).

The track is made from its sources in [source/](source), its layouts in [source/track](source/track); its
[README](source/track/README.md) is the one that ships with it. The [Top Race Editor](https://github.com/albertowd/top-race-editor)
edits the track and builds every game from the sources, Assetto Corsa, BeamNG.drive and rFactor 2, and `release.ps1`
makes a release with it (see [Making a release](#making-a-release)).

What changed in each version is in the [CHANGELOG](CHANGELOG.md): note each change under the next version's section at
its top, one line per change, written for the players: what they will see or feel, not how it was made. What is still to
be done is in the [TODO](TODO.md), in the same format: move an item to the changelog when it is done. What is broken or
waiting for an answer is in [BUGS](BUGS.md), each with its status.

The track's data is in the editor's format, the same for every game: Techspeed Velopark's
[TRACK_FORMAT.md](https://github.com/albertowd/techspeed-velopark/blob/main/TRACK_FORMAT.md) describes it, as the editor
reads and writes it. Tarumã's roads were drawn in the editor from the start, each one curve with its widths, lines and
kerbs, so Velopark's ROADS.md (its plan for rebuilding its older roads that way) has nothing to do here.

## What is here

| Path | What it is |
|---|---|
| `tools/reference/track.json` | The editor's track file: the roads, layouts, objects and terrain. Each layout's TV cameras are there too, placed with the editor's **Place** (Grid, timing & lines) from the Assetto Corsa build, and the build writes them for each game. |
| `tools/reference/elevation/location.json` | Where the track is: its origin at 30°03'02.5"S 51°01'13.8"W (-30.050694, -51.0205), x west, z north. |
| `tools/reference/elevation/heights_google-elevation_*.json` | Google Elevation's heights, 10 m apart over 2.2 km square round the origin; for the far land round it, 30 m apart out to 4 km and 100 m apart out to 16.5 km (`_30m`, `_100m`). |
| `tools/reference/surroundings/picture.jpg` | Google's satellite picture (zoom 20), 2 km square at 0.25 m a pixel, north up. |
| `tools/reference/surroundings/osm_*.json` | OpenStreetMap's buildings over the same area. |
| `tools/reference/surroundings/far_*.jpg` | The far land's photos, north up: Google's (zoom 17) 4 km square at 1 m a pixel (`far_middle`), Esri World Imagery's (zoom 14) 32.8 km square at 8 m (`far_outer`). The build paints the far ground's pictures from them (`source/textures/FarGround*.jpg`); the photos themselves are not shipped. |
| `tools/reference/terrain/` | The terrain made from them: the heights filtered of trees and roofs, and its layers. The land round it, out to 16 km, is the terrain's `far` in `track.json`: the far ground past the editor's map, its hills on the skyline. |
| `tools/reference/video/` | Onboard laps for reference, kept locally only (see its README). |
| `source/textures/satellite.jpg` | The editor's map: the middle 1 km of the picture. |
| `source/track/` | The rest of the track as it ships in Assetto Corsa: layouts, ui, the Custom Shaders Patch's own settings and README. The build copies it into the track. |
| `docs/` | The README's renders in `renders` (used on the overtake.gg page too), and the track and objects maps. |
| `overtake/OVERTAKE.md` | The overtake.gg description, to paste into its page. |
| `tools/` | The tools beside the editor: the maps, the far land and the README's renders. See [The tools](#the-tools). |
| `.github/workflows/` | The Release action: builds Assetto Corsa and BeamNG.drive with a release of the editor. |

## Opening it

```sh
npm run desktop -- --project "D:/projects/techspeed-taruma"
```

from the editor's folder, or pick it from the track's name at the top left of the editor.

## Building

The editor builds the track: its Build dialog, or from the command line with no window, as `release.ps1` and the Release
action do:

```
"Top Race Editor.exe" --build --project <this folder> --games ac,beamng [--install] [--install-beamng] [--all]
```

(from the editor's project, `npm run build-track -- --project <this folder> ...`). It makes `track/models` from the
sources, then each game's build in `build/ac` and `build/beamng`, and the archives in `build/dist`. `--install` puts the
track in Assetto Corsa, `--install-beamng` the BeamNG.drive archive in its mods. rFactor 2 is left
out of the release until it is tested again: `--games ac,beamng,rf2` still builds it, in `build/rf2`, to test it.

## The tools

They read the Assetto Corsa build in `build/ac`, so build the track first. They need Python 3.13 and the packages in
`tools/requirements.txt`:

```
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install -r tools/requirements.txt
```

| Tool | What it does |
|---|---|
| `python tools/track_map.py` | Draws `docs/track_map.png`: every road and kerb by name, to point at one when talking about a change. Roads are the `1ROAD_` meshes of `track.kn5` (`MAIN 2` is `1ROAD_MAIN_2`); kerbs the `1KERB_KERB_` meshes of `track_kerbs.kn5`, by their road and number (`MAIN_2.3` is `1KERB_KERB_E_MAIN_2_3`). |
| `python tools/objects_map.py` | Draws `docs/objects_map.png`: what stands round the track, each object by its name in the editor (`RACE_TOWER_1`, `TYRES_3`, `POLE_2`); trees and grass as background colours. Both are drawn north up, as the track lies on the ground (`tools/compass.py`, which every picture of the track from above shares). |
| `python tools/plant_woods.py [--dry] [--picture out.jpg]` | Plants the woods round the track where the satellite picture has them, into `track.json`'s `trees`: where the picture is dark and rough (a crown) at 0.5 m a pixel, off the roads, paving, objects and OpenStreetMap's buildings, out to 350 m from the roads. Near the roads the broad leaf trees, big ones and young eucalyptus; farther out the far wood's, their crowns larger with the distance; in the plantation west of the hairpin, tall eucalyptus. The trees already there stay, the new ones fill the gaps round them, so running it again plants only where there is room. `--dry` counts them and `--picture` draws them over the satellite picture; then build and run `build_cameras.py` again. |
| `python tools/far_land.py heights\|google\|esri ...` | Fetches the far land's heights (Google Elevation) or a photo of it (Google's satellite, Esri World Imagery) over a square round the origin, as the editor's terrain reads them; Google's need a Google Maps API key in `GOOGLE_API_KEY`. Its docstring has the commands that fetched Tarumã's. |
| `node tools/readme_renders/render.mjs` | Renders `docs/renders` again with the editor's own renderer, in its Electron, with the editor beside this repository (`../top-race-editor`, its packages installed). |

`tools/kn5io.py` reads the build's kn5 models for the maps. Those two Python tools are Techspeed
Velopark's, made to fit Tarumã's names; `tools/far_land.py` and `tools/plant_woods.py` are Tarumã's own.

The trees (eucalyptus and broad leaf), the pines and the buildings are the editor's (its `npm run model:trees` and
`npm run model:scenery`), their materials, pictures and light series in the editor's library (`models/library`), which
lies under this track's `source/materials.json`, `source/textures` and `source/lights.json`: what the track has of its
own wins. Its Techspeed banner and backdrop are its own pictures of the editor's plain ones, in `source/textures/models`
(`SiteBanner.png`, `SiteBackdrop.png`, the latter drawn by `tools/podium_art.py`): a picture there takes the place of
an editor's model's own picture of the same name, in every game.

## Making a release

Every release follows the rules in steps 1, 3 and 4; don't tag until they all hold.

1. **Consolidate the changelog.** The `## Unreleased` section at the top of [CHANGELOG.md](CHANGELOG.md) becomes
   `## <version>`, the version being released; the release stops without it, and the Release action uses it as the
   release notes. Only finished work goes in: what is half done or doesn't work yet goes back to `TODO.md` (or
   `BUGS.md`), not into the release notes. One line per change, written for the players, each said once (a fix to
   something new in the same release is not a line of its own).
   Each line short and plain, within 160 columns: what the players see or feel, not how it was made.
2. Run `.\release.ps1 -Version <version>`. It sets the version in the track's README, layout files and Custom Shaders
   Patch config in `source/track`, builds Assetto Corsa and BeamNG.drive from the sources with the editor, and
   packs `build\dist\techspeed_taruma_ac.7z` and `build\dist\techspeed_taruma_beamng.zip` (rFactor 2 is left out until
   it is tested again).
   Add `-Install` to install the track in Assetto Corsa and BeamNG.drive too, `-SkipBuild` to only set the version, or `-DryRun` to see
   what it would change.
3. **Bring every picture up to date** from that build, and look at each one: they must show the track as it ships.
   `node tools/readme_renders/render.mjs` renders `docs/renders`, `python tools/track_map.py` and
   `python tools/objects_map.py` draw the maps, and `python tools/techspeed_brand.py` writes the logos in
   `source/track/ui`; the layouts' previews and outlines come from the editor's build. `docs/social_preview.jpg` (the
   repository's picture on GitHub) is made by hand: make it again if the track in it changed. Upload the new social
   preview to GitHub (Settings, Social preview) and the new renders to overtake.gg.
4. **Revise every document.** Read `README.md`, `CONTRIBUTING.md`, `TODO.md`, `BUGS.md`, the track's own
   `source/track/README.md` and `overtake/OVERTAKE.md` (its `Version:` line too) through against the release and fix
   what is stale: layouts, features, figures, file names, install steps, known issues. A finished `TODO.md` item goes
   into the changelog; a fixed bug leaves `BUGS.md`.
5. Commit, then tag and push the tag:

   ```
   git tag v<version>
   git push origin main v<version>
   ```

The Release action builds the archives from the sources with a release of the editor (the workflow's
`EDITOR_VERSION`), on a Windows runner, and attaches them to a GitHub release, with the version's changelog section as its
notes. The tag's commit must be on `main`.
