# Techspeed Tarumã

The kart track at the Autódromo Internacional de Tarumã, in Viamão, Brazil, made with the Top Race Editor for Assetto
Corsa, BeamNG.drive and rFactor 2: six layouts, `rental` (933 m), `rental_s` (937), `rental_final_s` (930), `rental_2s`
(933, as the 2026 onboards drive it), `short` (755) and `short_final_s` (751), on the real ground's heights, with the
paddock, the race director's tower and the grandstand at turn 1 where they are. See [the track's README](source/track/README.md)
for installing it and its credits, and the [changelog](CHANGELOG.md) for what is new in each version.

## Renders

The track as the Top Race Editor renders it from the Assetto Corsa build, the same in every game.

[![The whole circuit from above](docs/renders/1-overview.jpg)](docs/renders/1-overview.jpg)

| | |
|---|---|
| [![The grid from behind](docs/renders/2-grid.jpg)](docs/renders/2-grid.jpg) | [![The start and the paddock from turn 1](docs/renders/3-paddock.jpg)](docs/renders/3-paddock.jpg) |
| The grid, its 34 numbered slots | The start and the paddock from turn 1 |

After a build (`build/ac`), `node tools/readme_renders/render.mjs` renders them again, with the editor beside this
repository (`../top-race-editor`, its packages installed): its own renderer, in its Electron.

## What is here

| Path | What it is |
|---|---|
| `tools/reference/track.json` | The editor's track file: the roads, layouts, objects and terrain. |
| `tools/reference/elevation/location.json` | Where the track is: its origin at 30°03'02.5"S 51°01'13.8"W (-30.050694, -51.0205), x west, z north. |
| `tools/reference/elevation/heights_google-elevation_*.json` | Google Elevation's heights, 10 m apart, over 2.2 km square round the origin. |
| `tools/reference/surroundings/picture.jpg` | Google's satellite picture (zoom 20), 2 km square at 0.25 m a pixel, north up. |
| `tools/reference/surroundings/osm_*.json` | OpenStreetMap's buildings over the same area. |
| `tools/reference/terrain/` | The terrain made from them: the heights filtered of trees and roofs, and its layers. |
| `tools/reference/video/` | An onboard lap for reference, kept locally only (see its README). |
| `source/textures/satellite.jpg` | The editor's map: the middle 1 km of the picture. |
| `docs/renders/` | The renders above, used on the overtake.gg page too. |
| `overtake/OVERTAKE.md` | The overtake.gg description, to paste into its page. |
| `tools/readme_renders/` | What renders `docs/renders` (see [Renders](#renders)). |

## Opening it

```sh
npm run desktop -- --project "D:/projects/techspeed-taruma"
```

from the editor's folder, or pick it from the track's name at the top left of the editor.
