# Techspeed Tarumã

The kart track at the Autódromo Internacional de Tarumã, in Viamão, Brazil, made with the Top Race Editor for Assetto
Corsa, BeamNG.drive and rFactor 2. Work in progress: the ground, the roads, the rumbles and what stands round the track are
made, and six layouts: `rental` (933 m), `rental_s` (937), `short` (755), `short_final_s` (751), `rental_final_s` (930)
and `rental_2s` (933, as the 2026 onboards drive it). Built for Assetto Corsa so far, as a test: the ground is Google's
picture (choose the generated ground before handing the track on), no TV cameras yet, and the barrier tyre's credit
(["Tire"](https://sketchfab.com/3d-models/tire-44168cfdb8044ea8b242c1734d9cb3f9) by TahirNilin, CC Attribution 4.0) goes with it.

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

## Opening it

```sh
npm run desktop -- --project "D:/projects/techspeed-taruma"
```

from the editor's folder, or pick it from the track's name at the top left of the editor.
