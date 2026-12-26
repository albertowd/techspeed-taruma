# Contributing to Techspeed Tarumã

How the track is made, for anyone changing it. Playing it? See the [README](README.md).

The track is made from its sources in [source/](source), its layouts in [source/track](source/track); its
[README](source/track/README.md) is the one that ships with it. The [Top Race Editor](https://github.com/albertowd/top-race-editor)
edits the track and builds every game from the sources, Assetto Corsa, BeamNG.drive and rFactor 2, and `release.ps1`
makes a release with it (see [Making a release](#making-a-release)).

What changed in each version is in the [CHANGELOG](CHANGELOG.md): note each change under the next version's section at
its top, one line per change, written for the players: what they will see or feel, not how it was made. What is still to
be done is in the [TODO](TODO.md), in the same format: move an item to the changelog when it is done.

The track's data is in the editor's format, the same for every game: the editor's
[TRACK_FORMAT.md](https://github.com/albertowd/top-race-editor/blob/main/TRACK_FORMAT.md) describes it, as the editor
reads and writes it. Tarumã's roads were drawn in the editor from the start, each one curve with its widths, lines and
kerbs.

## What is here

| Path | What it is |
|---|---|
| `tools/reference/track.json` | The editor's track file: the roads, layouts, objects and terrain. Each layout's TV cameras are there too, placed with the editor's **Place** (Grid, timing & lines) from the Assetto Corsa build, and the build writes them for each game. |
| `tools/reference/elevation/location.json` | Where the track is: its origin at 30°03'02.5"S 51°01'13.8"W (-30.050694, -51.0205), x west, z north. |
| `tools/reference/elevation/heights_google-elevation_*.json` | Google Elevation's heights, 10 m apart over 2.2 km square round the origin; for the far land round it, 30 m apart out to 4 km and 100 m apart out to 16.5 km (`_30m`, `_100m`). |
| `tools/reference/surroundings/picture.jpg` | Google's satellite picture (zoom 20), 2 km square at 0.25 m a pixel, north up. |
| `tools/reference/surroundings/osm_*.json` | OpenStreetMap's buildings over the same area, and its streets (`streets_2026-12-17.json`). The paved areas `AUTODROME_*` (the car circuit) and `STREET_*` in `track.json` were traced from them on the satellite picture, as plain asphalt. |
| `tools/reference/surroundings/far_*.jpg` | The far land's photos, north up: Google's (zoom 17) 4 km square at 1 m a pixel (`far_middle`), Esri World Imagery's (zoom 14) 32.8 km square at 8 m (`far_outer`). The build paints the far ground's pictures from their `far_*_covers.jpg`, the same with the woods' and fields' greens as the near ground's (`tools/ground_covers.py`), into `source/textures/FarGround*.jpg`; the photos themselves are not shipped. |
| `tools/reference/terrain/` | The terrain made from them: the heights filtered of trees and roofs, and its layers. The land round it, out to 16 km, is the terrain's `far` in `track.json`: the far ground past the editor's map, its hills on the skyline. |
| `tools/reference/video/` | Onboard laps for reference, kept locally only (see its README). |
| `tools/reference/photos/` | Photos of a walk round the track, 20 December 2026, taken 1.5 to 1.75 m over the ground: the buildings' colours, the heights of turn 1's grandstand and lawn and of the light poles, the pit's yellow lines, the tyre piles, the kerbs' paint, the yard's fence and the dirt road's gate are from them. Kept locally only (see `.gitignore`). Each has its GPS position, good to some 10 m, and no heading. |
| `source/textures/satellite.jpg` | The editor's map: the middle 1 km of the picture. |
| `source/textures/ground_covers.png` | Where the build reads what is grass and what is earth (the track file's `ground.covers`), made by `tools/ground_covers.py`. The games' ground is painted from it; the editor shows the map. |
| `source/track/` | The rest of the track as it ships in Assetto Corsa: layouts, ui, the Custom Shaders Patch's own settings and README. The build copies it into the track. |
| `docs/` | The README's renders in `renders` and its screenshots from the games in `screens` (used on the overtake.gg page too), the track and objects maps, and the repository's picture on GitHub, `social_preview.jpg`. |
| `overtake/OVERTAKE.md` | The overtake.gg description, to paste into its page. |
| `tools/` | The tools beside the editor: the maps, the far land and the README's renders. See [The tools](#the-tools). |
| `video/` | The track's video: its storyboard (`taruma.toml`) and the camera players the recorder puts in each game (an Assetto Corsa app and a BeamNG.drive mod). See [The track's video](#the-tracks-video). And the race video's settings (`race.toml`) and camera app: see [The race video](#the-race-video). |
| `.github/workflows/` | The Release action: lints the tools, then builds Assetto Corsa and BeamNG.drive with a release of the editor. |
| `pyproject.toml`, `.pre-commit-config.yaml` | The tools' lint, Ruff, and the hook that runs it before every commit. See [Linting and SonarQube](#linting-and-sonarqube). |
| `docker-compose.yml`, `sonar-project.properties` | A SonarQube server on this machine, to scan the tools' code. |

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
| `python tools/ground_covers.py` | Makes `source/textures/ground_covers.png` and the far photos' `far_*_covers.jpg`: the satellite picture with the kart track's grass (its `LAWN`) and red earth (`EARTH`) as the onboard videos show them, the yard's grass (`YARD`) as the photos do, the ground beside under what is paved, and the greens evened. Run it again when one of those or a paved area changes, then build. |
| `python tools/site_pictures.py ../top-race-editor/models` | Makes the buildings', roofs', fences' and grandstand's pictures in `source/textures/models`: the real surfaces, cut from the photos of 20 December 2026 (its `SURFACES`), or the editor's own pictures weathered by them, all brought to the photos' colours (its `COLOURS`), the ramp kerb's stripes (its `STRIPES`), the asphalt's and concrete's tones (its `ASPHALT`), and the pit wall's banner (`SiteBanner.png`), drawn after the real one. It needs the photos in `tools/reference/photos`; without them it only sets the colours again. It also brings the asphalt (`scan_tarmac_dark.png`) and the kerbs' red in `source/textures` to theirs. Run it again when one of those colours changes, then build. |
| `python tools/start_arm_signs.py` | Draws the old start light's two signs, Tarumã's and the drivers' school's, into `source/textures/models` (`StartArmSign.png`, `StartArmSign2.png`), over the editor's plain ones on its `start_arm`; lettered in Windows' Arial Bold Italic. |
| `python tools/far_land.py heights\|google\|esri ...` | Fetches the far land's heights (Google Elevation) or a photo of it (Google's satellite, Esri World Imagery) over a square round the origin, as the editor's terrain reads them; Google's need a Google Maps API key in `GOOGLE_API_KEY`. Its docstring has the commands that fetched Tarumã's. |
| `node tools/readme_renders/render.mjs` | Renders `docs/renders` again with the editor's own renderer, in its Electron, with the editor beside this repository (`../top-race-editor`, its packages installed). |
| `python tools/social_preview.py <picture> [--x 0.5]` | Makes `docs/social_preview.jpg`, the repository's picture on GitHub (1280 by 640), from a render or a screenshot of the track (`docs/renders/1-overview.jpg`). |
| `python tools/race_video.py` | Films the track's race video in Assetto Corsa and cuts it together: see [The race video](#the-race-video). |
| `python tools/video_storyboard.py taruma` | Checks the track's video's storyboard (`video/taruma.toml`) and lays it on the lap: see [The track's video](#the-tracks-video). |

`tools/kn5io.py` reads the build's kn5 models for the maps. Those two Python tools are Techspeed
Velopark's, made to fit Tarumã's names; `tools/far_land.py`, `tools/plant_woods.py` and `tools/ground_covers.py` are Tarumã's own.

The trees (eucalyptus and broad leaf), the pines and the buildings are the editor's (its `npm run model:trees` and
`npm run model:scenery`), their materials, pictures and light series in the editor's library (`models/library`), which
lies under this track's `source/materials.json`, `source/textures` and `source/lights.json`: what the track has of its
own wins. Its Techspeed banner and backdrop are its own pictures of the editor's plain ones, in `source/textures/models`
(`SiteBanner.png`, drawn by `tools/site_pictures.py` with the buildings' colours, and `SiteBackdrop.png`, drawn by
`tools/podium_art.py`), and so are the signs on the old start
light's arm (`StartArmSign.png`, `StartArmSign2.png`, drawn by `tools/start_arm_signs.py`): a picture there takes the
place of an editor's model's own picture of the same name, in every game.

The start light over the start line (`START_ARM_1`, the editor's `start_arm`) is the one Tarumã had until it was taken
down, as an onboard of October 2018 shows it (see `tools/reference/video`): its arm from the north side of the straight,
its lamps over the middle of the track. It is the layouts' start gantry, lit at the start in every game.

## The track's video

A video of about a minute for each release shows the track in Assetto Corsa and BeamNG.drive, the same moments side by
side or under a slider: a grid of 10 rental karts racing from the start, seen from the track's own places (the
race tower over the grid, turn 1's grandstand, low beside the kerbs, over the sponsors' paint, behind the water box,
under the start arm), by day and by night, then an orbit round the track as the day turns to night. It is Techspeed
Kart's comparison video, borrowed: its tools need the kart's repository beside this one (`../techspeed-kart`, or
`KART_REPO`), built (its `tools/build_all.py`), and the karts installed in both games. Its four steps are the kart's,
as its CONTRIBUTING tells them:

- `video/taruma.toml`: the video's `title` (the track's version in it), the race (`karts`, kart 0's `grid` place,
  `laps`), the scenes in order and the cameras. Besides the kart's (onboard, chase, orbits, flythroughs) a `fixed`
  camera stands at track points (`[x, z, metres over the track]`, the editor's axes), easing from `eye_from` to
  `eye_to`, and looks at a kart or at `look_from`; any camera can ride on or look at another kart (`kart = N`).
  `python tools/video_storyboard.py taruma` checks it and draws `build/video/taruma/storyboard.png`.
- `python tools/video_assets.py`: the games' logos and the sound icons laid over the footage.
- `python tools/video_record.py taruma ac|beamng day|night`: one run in one game, recorded with OBS. AC races the
  grid (kart 0 on Custom Shaders Patch's autopilot, the others AC's AI) and keeps every kart's path; BeamNG puts as
  many karts on each one's place on the grid and each follows its own path of AC's race, so record AC's runs first.
  In BeamNG the karts go through each other (they touched where AC's hadn't, and knocked one another off their paths)
  and only kart 0 drives on AC's pedals (on them the others spun); with more than 10 karts it ran under 40 fps.
  AC's run stops if AC loads another track than the video's (OneDrive's sync once swapped race.ini under it).
- `python tools/video_compose.py taruma`: the video from the four takes, `build/video/taruma/<title>.mp4`.

The packages they need are in `tools/requirements.txt` (OBS's remote control, OpenCV, ffmpeg).

## The race video

A video of about two minutes for the track's page: a grid of 10 karts racing from the afternoon into the night, filmed in
Assetto Corsa in 4K HDR at 60 frames per second, with the track's name and version over the start.
`python tools/race_video.py` makes all of it, in four steps that also run on their own (`plan`, `record`, `compose`, `check`):

- `video/race.toml` is what is the track's own: the kart and how many race, the words over the film, the hours, and where
  the cameras stand along the lap. `plan` draws them on the lap, `build/video/race/plan.png`.
- `record` films every shot in one race, with OBS (about 8 minutes: leave the computer alone), then draws a sheet of
  them, `build/video/race/takes/<take>.jpg`. `--only late,night` films just those again. It names any shot
  that was too much for the graphics card (a low sun over many trees): film that one again a step lower,
  `record --only dusk --dlss 0.5`.
- Look at the sheet. `build/video/race/edit.toml` says which take of each shot is used, and which part of it: change it
  where a kart comes late or a post is in the way, then run `compose` again.
- `check` prints the film's length, loudness and any repeated frames, and draws a sheet of it, `film.jpg`.

It needs the Techspeed Kart repository beside this one (`../techspeed-kart`, or `KART_REPO`: its tools drive OBS and the
game), the track and the kart installed in Assetto Corsa with Custom Shaders Patch, and OBS open with its WebSocket server
on and a scene showing the whole 4K HDR screen. The game's and OBS's settings are put back after. The version in the
film is the changelog's newest: film it after building and installing the release. The script is the same in every
Techspeed track and Guaporé Kartodrome: a change to it goes into all four.

## Linting and SonarQube

The tools' Python is linted with [Ruff](https://docs.astral.sh/ruff/), set up in `pyproject.toml` as in Techspeed
Kart: pyflakes, pycodestyle and bugbear (unused and shadowed names, repeated dict keys, mutable defaults, `zip()` always
given `strict=`), with a few of pylint's checks as Ruff runs them: pylint's errors, `open()` in text mode always given
`encoding=` (Windows otherwise writes its ANSI code page), `subprocess.run` always given `check=`, and names unpacked but
unused marked with a leading `_`. Lines are 120 columns and may run to 140.

Ruff runs before every commit, and a commit with findings stops; set it up once per clone:

```
.venv/Scripts/python -m pip install -r tools/requirements-dev.txt
.venv/Scripts/pre-commit install    # the hook (.pre-commit-config.yaml), beside Git LFS's own
.venv/Scripts/ruff check            # by hand, any time; --fix for what it can mend itself
```

On GitHub it runs as the first job of the Release action: with findings, nothing is built or published. Ruff's version
is pinned in three places that must agree: `tools/requirements-dev.txt`, `.pre-commit-config.yaml` and
`docker-compose.yml`.

`docker-compose.yml` runs a [SonarQube](https://www.sonarsource.com/products/sonarqube/) Community Build on this
machine (http://localhost:9001, with a Postgres for its data; port 9001 so it can run beside Techspeed Kart's on 9000),
for a deeper scan of the tools' Python, the README renders' JavaScript and TypeScript and the workflows, with Ruff's
findings alongside SonarQube's own (`sonar-project.properties`):

```
docker compose up -d --wait           # the server (the first start takes a minute or two)
docker compose run --rm scanner       # Ruff's report into build/sonar, then the scan (about a minute)
docker compose down                   # stop it; the results stay in the volumes (down -v deletes them)
```

The scanner needs a token: log in as admin (admin the first time; it asks for a new password), create one under
My Account, Security (Global Analysis Token), and put it in a `.env` file beside `docker-compose.yml` as
`SONAR_TOKEN=<token>` (`.env` is ignored by Git). The scanner sees `tools/` and `.github/` only, `tools/reference`
covered by an empty folder (it is gigabytes of data, not code), and not `.git`, so SonarQube shows no blame
(`sonar.scm.disabled`).

## Making a release

Every release follows the rules in steps 1, 3 and 4; don't tag until they all hold.

1. **Consolidate the changelog.** The `## Unreleased` section at the top of [CHANGELOG.md](CHANGELOG.md) becomes
   `## <version>`, the version being released; the release stops without it, and the Release action uses it as the
   release notes. Only finished work goes in: what is half done or doesn't work yet goes back to `TODO.md`, not
   into the release notes. One line per change, written for the players, each said once (a fix to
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
   repository's picture on GitHub) comes from the overview render: `python tools/social_preview.py
   docs/renders/1-overview.jpg` makes it again. The screenshots in `docs/screens` are taken in the games with the new
   version installed, the same views in both, with HDR off (a screenshot of an HDR picture comes out burnt or pale).
   Upload the new social preview to GitHub (Settings, Social preview) and the new renders and screens to overtake.gg.
4. **Revise every document.** Read `README.md`, `CONTRIBUTING.md`, `TODO.md`, the track's own
   `source/track/README.md` and `overtake/OVERTAKE.md` (its `Version:` line too) through against the release and fix
   what is stale: layouts, features, figures, file names, install steps, known issues. A finished `TODO.md` item goes
   into the changelog.
5. Commit, then tag and push the tag:

   ```
   git tag v<version>
   git push origin main v<version>
   ```

The Release action builds the archives from the sources with a release of the editor (the workflow's
`EDITOR_VERSION`), on a Windows runner, and attaches them to a GitHub release, with the version's changelog section as its
notes. The tag's commit must be on `main`.
