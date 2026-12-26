# Techspeed Tarumã

<img src="source/track/ui/logo.png" alt="Techspeed, kart equipment" width="300">

The kart track at the Autódromo Internacional de Tarumã, in Viamão, Brazil, made with the Top Race Editor for Assetto
Corsa and BeamNG.drive: six layouts on the real ground's heights, with the paddock, the race director's tower
and the grandstand at turn 1 where they are. Download it from [GitHub's releases](https://github.com/albertowd/techspeed-taruma/releases).

## Video

[![Techspeed Tarumã 0.4.1, a Christmas race in Assetto Corsa](https://img.youtube.com/vi/15kQuAHPEFY/hqdefault.jpg)](https://youtu.be/15kQuAHPEFY)

A Christmas race of 10 karts at Techspeed Tarumã 0.4.1, from the afternoon into the night, in Assetto Corsa, [on YouTube](https://youtu.be/15kQuAHPEFY).

## Renders

The track as the Top Race Editor renders it from the Assetto Corsa build, the same in every game.

[![The whole circuit from above](docs/renders/1-overview.jpg)](docs/renders/1-overview.jpg)

| | |
|---|---|
| [![The grid from behind](docs/renders/2-grid.jpg)](docs/renders/2-grid.jpg) | [![The start and the paddock from turn 1](docs/renders/3-paddock.jpg)](docs/renders/3-paddock.jpg) |
| The grid, its 34 numbered slots | The start and the paddock from turn 1 |

### Screenshots

In the games, from 0.4.1, with Techspeed's rental karts:

| Assetto Corsa | BeamNG.drive |
|---|---|
| ![The start in Assetto Corsa](docs/screens/ac/1-start.jpg) | ![The start in BeamNG.drive](docs/screens/beamng/1-start.jpg) |
| ![The track from above in Assetto Corsa](docs/screens/ac/2-overview.jpg) | ![The track from above in BeamNG.drive](docs/screens/beamng/2-overview.jpg) |
| ![A kart round a corner in Assetto Corsa](docs/screens/ac/3-corner.jpg) | ![A kart round a corner in BeamNG.drive](docs/screens/beamng/3-corner.jpg) |
| ![The track at night in Assetto Corsa](docs/screens/ac/4-night.jpg) | ![The track at night in BeamNG.drive](docs/screens/beamng/4-night.jpg) |

## Layouts

| Layout | Length | Direction | Max karts |
|---|---|---|---|
| Techspeed Tarumã Rental | 933 m | Anticlockwise | 34 |
| Techspeed Tarumã Rental with S | 937 m | Anticlockwise | 34 |
| Techspeed Tarumã Rental with final S | 930 m | Anticlockwise | 34 |
| Techspeed Tarumã Rental with 2 S | 933 m | Anticlockwise | 34 |
| Techspeed Tarumã Short | 755 m | Anticlockwise | 34 |
| Techspeed Tarumã Short with final S | 751 m | Anticlockwise | 34 |

The Rental with 2 S is the layout as the 2026 onboards drive it.

## Download

Download the latest version from [GitHub's releases](https://github.com/albertowd/techspeed-taruma/releases):

- `techspeed_taruma_ac.7z` for Assetto Corsa;
- `techspeed_taruma_beamng.zip` for BeamNG.drive.

rFactor 2 is left out of the downloads until it is tested again; version 0.1.0's `techspeed_taruma_rf2.7z` is still on
its release.

They have the same names in every version, so a new download replaces the old one. See the [changelog](CHANGELOG.md)
for what is new in each version.

## Installing

### Assetto Corsa

Unpack the 7z and copy its `techspeed_taruma` folder into `assettocorsa/content/tracks`. When updating, delete the old
folder first rather than unpacking over it.

Custom Shaders Patch is recommended. It adds the grass, rain effects and night lights. The track still loads without it,
but those features are missing. Replays have TV cameras on every layout: from the race director's tower, the grandstand
at turn 1, beside the grid, and round the lap.

Servers need this same version of the track.

### BeamNG.drive

Drop the zip in BeamNG's `mods` folder as it is, without unzipping it. Every layout has its start, a time trial and an AI
race.

## Known limits

- The AI lines are generated from the track geometry, not recorded from a driven lap, so AI pace may need tuning.
- rFactor 2: not in the downloads until it is tested again.

What is still to be done is in the [TODO](TODO.md).

## Track map

Every road and kerb of the track by name (`MAIN 2` is the road `1ROAD_MAIN_2`, and `MAIN_2.3` is its kerb number 3), to
point at one when reporting a problem. North is up.

[![Track map](docs/track_map.png)](docs/track_map.png)

## Objects map

What stands round the track, by the name the editor gives it: the buildings (`RACE_TOWER_1`, `PIT_BOXES_1`), the
grandstands (`GRANDSTAND_`), the tyre walls (`TYRES_`), the light poles (`POLE_`), the fences (`FENCE_`) and the pit
walls (`PIT_WALL_`). Grass and trees are background colours.

[![Objects map](docs/objects_map.png)](docs/objects_map.png)

## Credits

Barrier tyre: ["Tire"](https://sketchfab.com/3d-models/tire-44168cfdb8044ea8b242c1734d9cb3f9) by
[TahirNilin](https://sketchfab.com/TahirNilin), licensed under [CC Attribution 4.0](http://creativecommons.org/licenses/by/4.0/).
Changes made to the model: reduced to fewer sides with hidden faces removed, rescaled, textures reduced in size, and the
colour texture cleaned of dirt and stains.

Asphalt: ["Aerial Asphalt 01"](https://polyhaven.com/a/aerial_asphalt_01) by Rob Tuytel, and concrete pavers:
["Brick Pavement 03"](https://polyhaven.com/a/brick_pavement_03) by Charlotte Baglioni, both from Poly Haven, licensed
under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The ground's grass, dirt and mud up close and the
trees' leaves and bark: scans from [ambientCG](https://ambientcg.com) and [Poly Haven](https://polyhaven.com), also CC0.

Ground heights: Google's Elevation API. The editor's map in this repository (`source/textures/satellite.jpg`): Google's
satellite imagery, (c) Google and its providers. The land round the track is painted from Google's satellite imagery
and Esri World Imagery (Esri, Maxar, Earthstar Geographics), none of their pixels in the track. The streets and the car
circuit: traced with [OpenStreetMap](https://www.openstreetmap.org/copyright)'s, (c) OpenStreetMap contributors.

## Contributing

The track is edited and built with the [Top Race Editor](https://github.com/albertowd/top-race-editor), which makes every
game's files from its sources. How the sources are laid out, the tools beside them and how a release is made: see
[CONTRIBUTING.md](CONTRIBUTING.md).
