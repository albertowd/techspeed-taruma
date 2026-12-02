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

YouTube cuts an old yt-dlp off part way (HTTP 403): a current one, with `--js-runtimes node`, fetches them whole.

Both laps turn left at `1ROAD_LINK_51` (the older asphalt through the infield), the end of `1ROAD_MAIN_4`'s first bend closed
by cones, and `1ROAD_LINK_NORTH` is closed by cones after `1ROAD_MAIN_3`'s left.

Fetched again with:

```sh
yt-dlp -f 315 -o "onboard_2026-03-14_%(id)s.%(ext)s" "https://www.youtube.com/watch?v=-m0oOhG1M3M"
ffmpeg -ss 64 -t 58 -i onboard_2026-03-14_-m0oOhG1M3M.webm -vf "fps=1/2" -q:v 3 "lap_2/lap2_%02d.jpg"
```
