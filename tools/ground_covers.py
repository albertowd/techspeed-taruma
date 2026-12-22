"""What covers the ground, for the build to read in place of the satellite photo: source/textures/ground_covers.png (the track
file's ground.covers; the editor goes on showing the photo).

The photo misleads it: the kart track's worn grass, its kerbs' and its asphalt's edges it took for bare earth, and the
woods' blue shade for blue ground. The onboard videos (tools/reference/video) show grass up to the kerbs all round the kart
track, but for the red earth outside the inner hairpin and the bare ground under the trees round the east one. So:

- the kart track's ground (LAWN), the yard round the gabled shed (YARD) and round the bar (BAR) are painted grass, but for EARTH;
- what is paved beyond it (the track file's areas: the car circuit, its pits, the streets) takes the colour of the ground
  beside it, so no edge of bare earth is left along it;
- the greens of the rest, woods and fields, are brought to the grass's hue; the photo's earth is left as it is.

The far land's photos (the terrain's far.pictures, tools/reference/surroundings/far_*.jpg) are as blue in their woods and
fields: their greens are brought to the same hues, the woods dark, into far_*_covers.jpg beside them.

    python tools/ground_covers.py
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom

ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "tools" / "reference" / "track.json"
OUT = ROOT / "source" / "textures" / "ground_covers.png"

# the kart track's grass (x west, z north), from the pits' way out round by the grandstand, the trees and the north fence
LAWN = [
    (70, -14), (60, -19), (38, -22), (15, -16), (0, -11.5), (-10, -8), (-30, 1), (-50, 6), (-62, 12), (-70, 20),
    (-74, 30), (-74, 50), (-72, 62), (-78, 69), (-88, 78), (-87, 90), (-84, 99), (-78, 107), (-62, 111), (-40, 114),
    (0, 117), (60, 119), (128, 119), (135, 104), (150, 88), (168, 70), (172, 50), (171, 21), (150, 8), (131, -1),
    (125, 4), (84, -8), (76, -14),
]  # fmt: skip
# the yard's grass round the gabled shed, as the photos of 20 December 2026 show it
YARD = [
    (152, -38), (149, -26), (147.5, -15), (157, 0.5), (166.5, 7.5), (177, 2), (188.5, 16), (192.5, 22), (189, 9), (181, -12),
    (167.5, -28.5),
]  # fmt: skip
# the grass round the bar: inside its fence before the lounge, and round its west end, the water tower in it, as the
# photos of 20 December 2026 show it
BAR = [
    (40.7, -20.9), (40.8, -20.4), (50.5, -20.2), (53.3, -17.7), (69.4, -18.3), (73.6, -18.5), (81.1, -20.2), (81.3, -23.9),
    (81.3, -26), (79.7, -40.3), (73.8, -39.5), (75.7, -25.7),
]  # fmt: skip
EARTH = [
    # outside the inner hairpin, the asphalt's edge to the grass before the tyres
    [(97, 78), (91, 86.5), (80, 88.5), (70, 87), (62, 80), (55, 70), (53, 71), (59, 82.5), (67, 90), (80, 91.5), (93, 89.5), (99.5, 80)],
    # under the trees round the east hairpin, out to its tyres
    [(-74, 76), (-82, 81), (-84.5, 92), (-82, 101), (-74, 106), (-88, 108), (-90, 92), (-87, 78), (-78, 73)],
]  # fmt: skip
# the dirt road from the road gate past the race tower to the lounge: grey gravel, as the photos of 20 December 2026
# show it (the photo's is reddish)
GRAVEL = [
    [(44, -33.3), (20, -26.3), (-9.4, -17.3), (-30, -11.3), (-52, -5.1), (-57, -3.5), (-57, -8.9), (-52, -10.5), (-30, -16.7),
     (-9.4, -22.7), (20, -31.7), (44, -38.7)],
]  # fmt: skip
EASE_M = 0.6  # their edges, softened over this
EVEN_M = 14.0  # the photo's grass colour evened over this
BESIDE_M = 1.5  # along what is paved, as far as this out, the colour of the ground beyond
GRASS = np.array([112.0, 126.0, 70.0])  # the videos' grass, as light as the photo's
SOIL = np.array([158.0, 112.0, 82.0])  # the videos' red earth
STONE = np.array([146.0, 141.0, 132.0])  # grey gravel
FAR = np.array([140.0, 125.0, 108.0])  # under the middle of wide paving, nothing beside it near enough: plain earth
OWN = 0.45  # the share of the photo's own colour in the grass
WOOD = np.array([47.0, 64.0, 39.0])  # a wood from above
WORK = 2000  # pixels a side the wide blurs are made at


def evened(rgb, weight, metres, px):
    """rgb averaged over metres round each place, where weight says."""
    step = max(1, round(rgb.shape[0] / WORK))
    w = weight[::step, ::step]
    s = metres * px / step
    total = gaussian_filter(w, s) + 1e-3
    small = np.stack([(gaussian_filter(rgb[::step, ::step, k] * w, s) + 1e-3 * FAR[k]) / total for k in range(3)], axis=-1)
    return np.stack([zoom(small[..., k], step, order=1)[: rgb.shape[0], : rgb.shape[1]] for k in range(3)], axis=-1)


def far_covers(path):
    """A far land's photo with its woods and its fields' greens in the near ground's hues, beside it as <name>_covers.jpg."""
    photo = Image.open(path).convert("RGB")
    rgb = np.asarray(photo).astype(np.float32)
    r, g, b = (gaussian_filter(rgb[..., k], 1.0) for k in range(3))
    light = 0.299 * r + 0.587 * g + 0.114 * b
    # (a wood as the build tells one: dark, or a green as blue as it is red)
    wood = (light < 62) | ((g > r + 4) & (b >= r - 2) & (light < 125))
    field = ~wood & (g > r + 3)
    shade = np.clip(0.9 + (light - 50) / 250, 0.85, 1.1)[..., None]
    level = np.clip((r + g + b) / GRASS.sum(), 0.82, 1.12)[..., None]
    out = np.where(wood[..., None], WOOD * shade, np.where(field[..., None], GRASS * level, rgb))
    name = path.with_name(path.stem + "_covers.jpg")
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(name, quality=88, optimize=True)
    print(f"{name.name}: {wood.mean():.0%} of it woods, {field.mean():.0%} fields")


def main():
    for path in sorted((ROOT / "tools" / "reference" / "surroundings").glob("far_*.jpg")):
        if not path.stem.endswith("_covers"):
            far_covers(path)
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    span = track["satellite_span"]
    photo = Image.open(ROOT / track["satellite"]).convert("RGB")
    size = photo.width
    px = size / span  # pixels a metre

    def painted(rings, grow=0.0):
        """The share of each pixel in the rings (metres), grown and softened."""
        image = Image.new("L", photo.size, 0)
        draw = ImageDraw.Draw(image)
        for ring in rings:
            draw.polygon([((span / 2 - x) * px, (span / 2 - z) * px) for x, z in ring], fill=255)
        if grow:
            image = image.filter(ImageFilter.MaxFilter(2 * round(grow * px) + 1))
        return gaussian_filter(np.asarray(image).astype(np.float32) / 255, EASE_M * px)[..., None]

    rgb = np.asarray(photo).astype(np.float32)
    # what is paved beyond the kart track: the colour of the ground beside it
    paved = painted([a["points"] for a in track["objects"]["areas"]], BESIDE_M)
    rgb = rgb * (1 - paved) + evened(rgb, 1 - np.minimum(paved[..., 0] * 1.02, 1), 5.0, px) * paved
    # the greens, to the grass's hue: as dark as they are in the fields, the woods' shade lit
    soft = np.stack([gaussian_filter(rgb[..., k], 1.5 * px) for k in range(3)], axis=-1)
    r, g, b = soft[..., 0], soft[..., 1], soft[..., 2]
    light = soft.sum(axis=-1)
    green = np.clip((g - r - 3) / 6, 0, 1)[..., None]
    level = np.clip(light / GRASS.sum(), 0.82, 1.12)[..., None]
    rgb = rgb * (1 - green) + GRASS * level * green
    # the kart track's lawn and its bare earth
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    own = evened(rgb, ((g > r + 6) & (g > b + 20)).astype(np.float32), EVEN_M, px)
    lawn = painted([LAWN, YARD, BAR])
    rgb = rgb * (1 - lawn) + (GRASS * (1 - OWN) + own * OWN) * lawn
    earth = painted(EARTH)
    rgb = rgb * (1 - earth) + SOIL * earth
    gravel = painted(GRAVEL)
    # (its light and shade the photo's, its colour grey)
    shade = np.clip(rgb.mean(axis=-1) / max(float((rgb.mean(axis=-1) * gravel[..., 0]).sum() / gravel.sum()), 1.0), 0.85, 1.15)[..., None]
    rgb = rgb * (1 - gravel) + STONE * shade * gravel
    Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)).save(OUT, optimize=True)
    print(f"{OUT.name}: {size} px, {(lawn > 0.5).sum() / px**2:.0f} m2 of it the kart track's grass")


if __name__ == "__main__":
    main()
