# Onboard video

An onboard of a rental kart race at Tarumã, for reference while the track is drawn and dressed: the kerbs, the tyre walls
and stacks, the Armco, the paint, the rubber, and the buildings round it. Kept locally only (see `.gitignore`): it is
someone else's footage.

| File | What it is |
|---|---|
| `onboard_2026-03-14_-m0oOhG1M3M.webm` | "2ª etapa Curva 1 - 2026 - Tarumã - Quali P11 Chegada P6", by Douglas De Marchi, 14 March 2026: <https://www.youtube.com/watch?v=-m0oOhG1M3M>. 21:13, 3840 by 2160 at 60 frames a second, picture only (VP9). |
| `lap_2/lap2_NN.jpg` | The second lap of the race, from the start line (1:04) to the start line again (2:02), a still every 2 s: still N is at 1:04 + 2 (N - 1) s. |
| `onboard_2026-05-17_5T7pMX0_08s_first76s.webm` | "Tomada de tempo da NK Racing no Kartódromo do Tarumã", by Anão Piloto, 17 May 2026: <https://www.youtube.com/watch?v=5T7pMX0_08s>. Its first 76 s of 6:01 only (YouTube refused the rest, HTTP 403), 3840 by 2160 at 30 frames a second, picture only (VP9). |
| `lap_may17/sNN.jpg` | That one from 0:21 (leaving the pit) to 1:15, a still every second: still N is at 0:21 + (N - 1) s. |
| `onboard_2022-11-21_w75XqaFxFFQ.webm` | "5a Etapa Gaucho de Kart 2022 - Bateria 1", by Felipe Leite, <https://www.youtube.com/watch?v=w75XqaFxFFQ>: 13:35, 1920 by 1080 at 30, picture only. A camera fixed to the kart's nose: 18 laps of 44.7 s, by `1ROAD_LINK_NORTH`. The track's roughness (waves, bumps, its map) was measured from it and the March onboard. |
| `onboard_2026-03-15_awDK_iLLbWc.webm` | "Primeira vez correndo em Tarumã", by LeandroWagner, 15 March 2026, <https://www.youtube.com/watch?v=awDK_iLLbWc>: 27:29, 2560 by 1440 at 60, picture only. Laps from a helmet; no building's inside. |

| `onboard_2018-10-22_SkcARg3FIXI_first10s.webm` | "Treino Tarumã - Shifter", by Diego Diehl, 22 October 2018 (driven on the 21st): <https://www.youtube.com/watch?v=SkcARg3FIXI>. Its first 10 s of 7:28 only, 3840 by 2160 at 30 frames a second, picture only (VP9). A shifter kart onto the start straight under the old start light, since taken down. |
| `start_lights_2018/sNN.jpg`, `dense/dNN.jpg` | That one a still every half second (still N at (N - 1) / 2 s), and from 5 s to 8.5 s, as the kart passes under the light, ten a second (dN at 5 + (N - 1) / 10 s). |
| `onboard360_2026-04-11_9lLhlis0DHA.webm` | "360⁰ - Kartleader Team 11/04/2026 - Tarumã", by Altair Borges, 11 April 2026: <https://www.youtube.com/watch?v=9lLhlis0DHA>. 22:26, a 360° camera behind the driver: 3840 by 2160 at 30 frames a second, picture only (VP9), equirectangular (the whole sphere in 16:9, forward in its middle). |

The 360° one's last minute (21:16 to the end) goes along the long straight by the north fence, round `1ROAD_MAIN_4` and
into the pit: the rental karts' pit entry is at the hairpin before the last S, along `TYRES_3`'s inside past a dotted
line, through the gap between its end and `TYRES_10`, into the pit lane under the pit roof. The long pit lane round the
outside (from `1ROAD_LINK_NORTH`) is the competition one. Its kerbs are red and white. Flat views of it, with ffmpeg's
`v360` (yaw: 0 forward, -90 left, 90 right, 180 back):

```sh
ffmpeg -ss 1276 -t 71 -i onboard360_2026-04-11_9lLhlis0DHA.webm -vf "fps=1,v360=e:flat:yaw=0:pitch=-8:h_fov=110:v_fov=62:w=1280:h=720" f_%03d.jpg
```

The 15 March one from 0:19 and the 17 May one from 0:07, each to the start line, show the pit. The rental karts wait
under the open roof (`PIT_CANOPY_1`) on its concrete floor, the low wall grey on its inside, a drain grating along the
floor's edge. The lane between the two roofs is asphalt, a white line along the open roof and a yellow one along the
boxes (`PIT_BOXES_1`), whose floor is concrete too. The roofs' sheets are light fibre cement on dark grey posts and
beams. Under the open roof, in the middle of each bay, a batten of two fluorescent tubes across the roof (the 15 March
one's 0:14 and 0:24 to 0:25); under the boxes' roof, a round lamp in each bay, seen from the lane just under its front
beam (the 17 May one's 0:10 and 0:18). Blue drums, a black bag over each, are its bins: one at the end of `PIT_WALL_7`,
one under the boxes' roof by its second post from the exit (the fire extinguisher's), two before the boxes' doors (the
15 March one's 0:21 to 0:27). The karts leave round the end of the wall across the roof's end (`PIT_WALL_7`, a blue drum at its end), past
the ambulance (a white Fiat Doblò Cargo, its bumpers black, its back windows dark, the star of life over its back
wheels with the sliding door's rail under it and AMBULÂNCIA under that), and follow a yellow dashed line to the track.
The fence of bent concrete posts (`FENCE_1`) runs along the edge of the lounge's veranda roof and on 5 m past it, a
black panel on that stretch: the back of the podium's backdrop (`PODIUM_BACKDROP_1`), Techspeed's brand on its front,
the podium of five places before it in the yard at the lounge's west end (`PODIUM_1`), where the drivers have their
photos and their trophies. That black panel's shadow is the dark strip the satellite has along the fence there. At the
panel's end the fence turns, braced, well clear of the pit's way out, and runs away from it past the water tower, a red
and white lattice with a pale green tank. The van is parked on the asphalt outside the fence beside the backdrop,
along the fence, the fence behind it from the pit (`AMBULANCE_1`); a strip of grass before the veranda. The
lounge's walls are a plain mid grey; its bar is in the house, at the north-east end of its roof. The 15 March one's
0:30 to 0:34 shows the van and the fence best: the van from the pit at 0:31 (the fence, the water tower and the
lounge's west end behind it), from the end of the wall at 0:32, then close by on the right at 0:33. The 360° one at
1:58 to 2:01, looking right (yaw 75 to 100) from the start straight, has the lounge's whole front, the black panel,
the fence's corner and, that day, a bigger ambulance beside the panel.

YouTube cuts an old yt-dlp off part way (HTTP 403): a current one, with `--js-runtimes node`, fetches them whole.

The October 2018 one shows the old start light over the start line, as the editor's `start_arm` model is made: a white
arm of a box section from the north side of the straight, curving over to a beam across the track; under its end three
heads of two red lamps, then two single lamps, a green-ish one and an amber one, each on a short stem; on its face to the
grid a white sign of Tarumã between two chequered bands, and one of the Escola Gaúcha de Pilotos in blue. Its sizes were
measured against the start line under it, 7 m across (`dense/d14.jpg` the whole arm, `d18.jpg` its lamps from under it).

Both laps turn left at `1ROAD_LINK_51` (the older asphalt through the infield), the end of `1ROAD_MAIN_4`'s first bend closed
by cones, and `1ROAD_LINK_NORTH` is closed by cones after `1ROAD_MAIN_3`'s left.

Fetched again with:

```sh
yt-dlp -f 315 -o "onboard_2026-03-14_%(id)s.%(ext)s" "https://www.youtube.com/watch?v=-m0oOhG1M3M"
ffmpeg -ss 64 -t 58 -i onboard_2026-03-14_-m0oOhG1M3M.webm -vf "fps=1/2" -q:v 3 "lap_2/lap2_%02d.jpg"
yt-dlp --js-runtimes node -f 313 -o "onboard360_2026-04-11_%(id)s.%(ext)s" "https://www.youtube.com/watch?v=9lLhlis0DHA"
yt-dlp --js-runtimes node -f 313 -o "full_%(id)s.webm" "https://www.youtube.com/watch?v=SkcARg3FIXI"    # stopped by a 403 past its first minute: enough
ffmpeg -i full_SkcARg3FIXI.webm -t 10 -c copy onboard_2018-10-22_SkcARg3FIXI_first10s.webm
ffmpeg -i onboard_2018-10-22_SkcARg3FIXI_first10s.webm -vf fps=2 -q:v 2 start_lights_2018/s%02d.jpg
ffmpeg -ss 5 -t 3.5 -i onboard_2018-10-22_SkcARg3FIXI_first10s.webm -vf fps=10 -q:v 2 start_lights_2018/dense/d%02d.jpg
```
