"""The site's own pictures, in the colours of the walk round the track of 20 December 2026 (tools/reference/photos).

    python tools/site_pictures.py ../top-race-editor/models

The folder is the editor's models'. Written to source/textures/models, each over the editor's picture of the same name:
the buildings' walls, roofs, tiles and posts and the grandstand's concrete, and the pit wall's banner, drawn after the
real one. Most are the real surfaces, cut from the photos (SURFACES; the photos are kept locally, and without them what is
in the folder stays): a patch straightened, its light evened and its ends joined. The others are the editor's own
pictures, weathered by the real concrete's stains. All of them are brought to the real ones' colour (COLOURS). In
source/textures, the ramp kerb's stripes are cut from the photos too (STRIPES), and the track's asphalt and concrete (ASPHALT)
and the other kerbs' faded red are brought to theirs. Running it again changes nothing more.
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
TEXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'source', 'textures')
MODELS = os.path.join(TEXTURES, 'models')
PHOTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reference', 'photos')

# a picture: a model that has it, and its mean colour at the track
COLOURS = {
    'SiteWallBlueOld': ('race_tower', (118, 122, 120)),        # the tower's weathered grey
    'SiteWallPale': ('wall_low', (130, 142, 148)),             # the pit wall's light blue grey plaster
    'SiteSlab': ('wall_low', (140, 142, 140)),                 # its cap, and the slab roofs
    'SiteWallGrey': ('lounge', (90, 95, 100)),                 # the lounge's slate
    'SiteRoofGrey': ('lounge', (132, 128, 120)),
    'SiteRoofSheet': ('pit_canopy', (126, 120, 110)),          # the pits' roofs, gone grey brown
    'SiteConcreteOld': ('grandstand_steps', (56, 56, 54)),
    'SitePlank': ('grandstand_steps', (76, 75, 71)),
    'SiteTiles': ('gazebo', (152, 142, 92)),                   # yellow with lichen
    'SitePostOld': ('fence_bent', (112, 102, 88)),
    'OutConcrete': ('fence_concrete', (112, 102, 88)),         # and the fence at its foot
    'SiteWallDark': ('shed_open', (78, 83, 86)),
    'SiteWallGreyFoot': ('shed_gable', (168, 150, 126)),       # the gabled shed's cream foot
    'VpCream': ('velopark_marshal_gazebo', (213, 194, 62)),   # the shelter on the lawn: a yellow tarp over it
    'VpCreamUnder': ('velopark_marshal_gazebo', (188, 169, 48)),
    'VpSteel': ('velopark_marshal_gazebo', (200, 200, 196)),  # on white legs
}
# a picture from a photo: the photo, the patch's corners in it (from its top left, clockwise, on the photo 2000 pixels wide),
# the patch's metres across and down, and the metres the picture covers on its model
SURFACES = {
    'SiteWallPale': ('20261220_094155', ((560, 301), (860, 305), (860, 403), (560, 395)), (2.5, 1), (2, 2)),
    'SiteWallBlueOld': ('20261220_093848', ((1146, 262), (1248, 262), (1248, 440), (1141, 440)), (2.4, 3.2), (3, 3)),
    'SiteWallGrey': ('20261220_100543', ((1565, 262), (1985, 238), (1985, 735), (1565, 640)), (2, 1.8), (3, 3)),
    'SiteConcreteOld': ('20261220_093019', ((520, 720), (790, 715), (740, 850), (430, 850)), (1.8, 1.1), (2, 2)),
    'SiteSlab': ('20261220_100441', ((366, 540), (435, 540), (610, 850), (392, 850)), (.5, .9), (2, 2)),
    'SiteTiles': ('20261220_093050', ((1035, 388), (1120, 388), (1143, 430), (1049, 430)), (2, 1.65), (1, 1.11)),
    'SitePostOld': ('20261220_094105', ((567, 500), (578, 500), (578, 572), (567, 572)), (.12, .7), (1, 1)),
}
# the editor's pictures weathered by the real concrete's stains, and how strongly
STAINED = {'SiteRoofSheet': .8, 'SiteRoofGrey': .5, 'SitePlank': .9, 'OutConcrete': .7, 'SiteWallDark': .12, 'SiteWallGreyFoot': .2,
           'VpCream': 0, 'VpCreamUnder': 0, 'VpSteel': 0}
SIZE = 1024
ASPHALT = {'scan_tarmac_dark': (104, 100, 94), 'scan_tarmac_light': (112, 108, 101), 'concrete_old': (126, 117, 106)}
KERB_RED = (172, 108, 104)
# the ramp kerb's stripes, red and white by turns: the photo, the stripe's corners in it (its road side's left and right, then its
# back's right and left, on the photo 2000 pixels wide), and its mean colour
STRIPES = [
    ('20261220_094250', ((938, 722), (1950, 728), (1545, 150), (752, 160)), (172, 114, 106)),
    ('20261220_094411', ((318, 835), (1262, 757), (1480, 165), (705, 245)), (190, 190, 184)),
    ('20261220_094411', ((1290, 748), (1990, 700), (1990, 135), (1515, 160)), (174, 113, 105)),
    ('20261220_094250', ((95, 712), (915, 722), (735, 130), (75, 135)), (178, 176, 168)),
]
KERB_PAINT = 314                                          # the painted rows of the kerb's picture, the road's side first

BLACK, ORANGE, GOLD, WHITE = (44, 44, 46), (200, 86, 56), (205, 200, 120), (226, 230, 234)


def picture_of(folder, model, name):
    """A model's picture, out of its .glb."""
    with open(os.path.join(folder, model + '.glb'), 'rb') as f:
        data = f.read()
    n = struct.unpack('<I', data[12:16])[0]
    doc, body = json.loads(data[20:20 + n]), data[28 + n:]
    view = doc['bufferViews'][next(i for i in doc['images'] if i.get('name') == name)['bufferView']]
    at = view.get('byteOffset', 0)
    return Image.open(io.BytesIO(body[at:at + view['byteLength']])).convert('RGB')


def toned(im, colour):
    a = np.asarray(im, np.float32)
    return Image.fromarray(np.clip(a * (np.array(colour, np.float32) / a.mean((0, 1), dtype=np.float64)) + .5, 0, 255).astype(np.uint8))


def blurred(a, sigma):
    """A picture's (floats) wide light and dark, its edges reflected."""
    h, w = a.shape[:2]
    wide = np.pad(a, ((h // 2,) * 2, (w // 2,) * 2, (0, 0)), 'reflect')
    small = np.stack([np.asarray(Image.fromarray(c).resize((256, 256), Image.BOX)) for c in np.moveaxis(wide, -1, 0)], -1)
    k = np.arange(-40, 41)
    g = np.exp(-.5 * (k / (sigma * 128)) ** 2)
    g /= g.sum()
    for axis in (0, 1):
        small = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 40, 'edge'), g, 'valid'), axis, small)
    size = wide.shape[1], wide.shape[0]
    out = np.stack([np.asarray(Image.fromarray(c.astype(np.float32)).resize(size, Image.BICUBIC)) for c in np.moveaxis(small, -1, 0)], -1)
    return out[h // 2:h // 2 + h, w // 2:w // 2 + w]


def joined(a, n, axis):
    """A picture cut to about n pixels along an axis, where its ends match best, and the one faded into the other."""
    a = np.moveaxis(a, axis, 0)
    fade = min(max(n // 8, 8), len(a) // 3)
    t = np.linspace(0, 1, fade)[:, None, None]
    part = a
    while len(a) < n * 1.3:                              # too short: on, faded into itself turned over
        part = part[:, ::-1]
        a = np.concatenate([a[:-fade], a[-fade:] * (1 - t) + part[:fade] * t, part[fade:]])
    grey = a.mean(-1)
    cuts = range(int(n * .85), min(int(n * 1.15), len(a) - fade))
    cut = min(cuts, key=lambda c: np.abs(grey[:fade] - grey[c:c + fade]).mean())
    out = a[:cut].copy()
    out[:fade] = a[:fade] * t + a[cut:cut + fade] * (1 - t)
    return np.moveaxis(out, 0, axis)


def surface(name):
    """A picture from a photo's patch: straightened, its light evened, its ends joined."""
    photo, corners, (across, down), (wide, high) = SURFACES[name]
    im = Image.open(os.path.join(PHOTOS, photo + '.jpg')).convert('RGB')
    w, h = int(SIZE * across / wide), int(SIZE * down / high)
    a = np.asarray(flattened(im, corners, w, h), np.float32)
    if name == 'SiteConcreteOld':                        # without the pine needles and the grass on it
        grey = a.mean(-1, keepdims=True)
        a = grey * (a.mean((0, 1)) / a.mean())
        a = a * np.minimum(1, 1.25 * np.maximum(blurred(a, .06), 1) / np.maximum(a, 1))
    a = np.clip(a * (a.mean((0, 1)) / np.maximum(blurred(a, .35), 1)) ** .85, 0, 255)
    if name == 'SiteWallPale':                           # its foot at the picture's foot and its top half way up, mirrored over it
        a = np.concatenate([a[::-1], a])
        a = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((w, SIZE), Image.LANCZOS), np.float32)
        a = joined(a, SIZE, 1)
    else:
        a = joined(joined(a, SIZE, 1), SIZE, 0)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)


def stained(im, stains, much):
    """A picture with another's light and dark over it."""
    a = np.asarray(im.resize((SIZE, SIZE), Image.BICUBIC), np.float32)
    g = np.asarray(stains.convert('L'), np.float32)
    return Image.fromarray(np.clip(a * ((g / g.mean())[..., None] ** much), 0, 255).astype(np.uint8))


def fade_red(path):
    """A kerb's red brought to the faded one, its white and its concrete left alone."""
    a = np.asarray(Image.open(path).convert('RGB'), np.float32)
    share = np.clip((a[..., 0] / np.maximum(a[..., 1], 1) - 1.2) / .25, 0, 1)
    now = np.median(a[share >= 1], axis=0)
    gain = 1 + share[..., None] * (np.array(KERB_RED, np.float32) / now - 1)
    Image.fromarray(np.clip(a * gain + .5, 0, 255).astype(np.uint8)).save(path)


def flattened(im, corners, w, h):
    """A photo's four cornered patch (corners: top left, clockwise, on the photo 2000 pixels wide) as a picture w by h."""
    k = im.width / 2000
    rows, ends = [], []
    for (x, y), (u, v) in zip(((0, 0), (w, 0), (w, h), (0, h)), corners, strict=True):
        u, v = u * k, v * k
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        ends += [u, v]
    flat = np.linalg.solve(np.array(rows), np.array(ends)).tolist()
    return im.transform((w, h), Image.PERSPECTIVE, flat, Image.BICUBIC)


def kerb_stripes(path):
    """The ramp kerb's painted part, its four stripes the real kerbs' own; the bare concrete under it left as it is."""
    im = Image.open(path).convert('RGB')
    w = im.width // len(STRIPES)
    for i, (photo, corners, colour) in enumerate(STRIPES):
        a = flattened(Image.open(os.path.join(PHOTOS, photo + '.jpg')).convert('RGB'), corners, w * 3, KERB_PAINT * 3)
        im.paste(toned(a.resize((w, KERB_PAINT), Image.LANCZOS), colour), (i * w, 0))
    im.save(path)


def letter(d, c, x, y, w, h, s):
    """A block letter of TECHSPEED, s to a pixel: its uprights v wide, its bars b high."""
    v, b, r = w * .3, h * .235, h * .14
    mid = y + (h - b) / 2

    def box(x0, y0, x1, y1, fill=255):
        d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=fill)

    def ring(y0, y1):
        d.rounded_rectangle([x * s, y0 * s, (x + w) * s, y1 * s], r * s, fill=255)
        d.rounded_rectangle([(x + v) * s, (y0 + b) * s, (x + w - v) * s, (y1 - b) * s], r * s * .35, fill=0)

    if c == 'T':
        box(x, y, x + w, y + b)
        box(x + (w - v) / 2, y, x + (w + v) / 2, y + h)
    elif c == 'E':
        box(x, y, x + v, y + h)
        for t in (y, mid, y + h - b):
            box(x, t, x + w, t + b)
    elif c == 'H':
        box(x, y, x + v, y + h)
        box(x + w - v, y, x + w, y + h)
        box(x, mid, x + w, mid + b)
    elif c in 'CD':
        ring(y, y + h)
        if c == 'C':
            box(x + w - v, y + h * .4, x + w, y + h * .6, 0)
        else:
            box(x, y, x + v, y + h)
    elif c == 'P':
        ring(y, mid + b)
        box(x, y, x + v, y + h)
    elif c == 'S':
        for x0, y0, x1, y1, round_ in ((x, y, x + w, y + b, (1, 1, 0, 0)), (x, y, x + v, mid + b, (1, 0, 0, 1)),
                                       (x, mid, x + w, mid + b, (0, 1, 0, 1)), (x + w - v, mid, x + w, y + h, (0, 1, 1, 0)),
                                       (x, y + h - b, x + w, y + h, (0, 0, 1, 1))):
            d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=255, corners=tuple(map(bool, round_)))


def curve(points, n=24):
    """A smooth line through the points (Catmull-Rom)."""
    p = np.array([points[0], *points, points[-1]], float)
    out = []
    for a, b, c, e in zip(p, p[1:], p[2:], p[3:], strict=False):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t ** 2 + (3 * b - a - 3 * c + e) * t ** 3)))
    return [*out, tuple(p[-1])]


def banner():
    """The pit wall's banner, 2048 by 410 for its 5.3 by 1.06 m: both its ends the same, mirrored. Its TARUMÃ in Windows' Arial Black."""
    w, h, s = 1024, 205, 4
    end = Image.new('RGB', (w * s, h * s), BLACK)
    d = ImageDraw.Draw(end)

    def shape(points, fill):
        d.polygon([(x * s, y * s) for x, y in points], fill=fill)

    shape([(0, 0), (33, 0), (375, 185), (14, 72), (0, 110)], ORANGE)
    shape([(0, 60), *curve([(10, 75), (22, 112), (42, 152), (72, 180), (124, 194)]), *curve([(100, 203), (60, 203), (0, 165)])], ORANGE)
    shape([*curve([(0, 112), (25, 152), (72, 181)]), *curve([(60, 181), (22, 157), (0, 122)])], BLACK)
    shape([(18, 74), (195, 131), (32, 86), *curve([(32, 86), (54, 143), (76, 169), (135, 185)]),
           *curve([(135, 185), (92, 183), (66, 172), (42, 146), (12, 86)])], GOLD)
    right = end.transpose(Image.FLIP_LEFT_RIGHT)
    end.paste(right.crop((w * s // 2, 0, w * s, h * s)), (w * s // 2, 0))
    words = Image.new('L', end.size, 0)
    wide, gap = 71, 6.5
    for i, c in enumerate('TECHSPEED'):
        one = Image.new('L', end.size, 0)
        letter(ImageDraw.Draw(one), c, 165 + i * (wide + gap), 33, wide, 102, s)
        words.paste(255, (0, 0), one)
    end.paste(WHITE, (0, 0), words)
    under = Image.new('L', (260 * s, 60 * s), 0)
    font = ImageFont.truetype('ariblk.ttf', 38 * s)
    ImageDraw.Draw(under).text((20 * s, 52 * s), 'TARUMÃ', font=font, fill=255, anchor='ls')
    under = under.transform(under.size, Image.AFFINE, (1, .2, -10 * s, 0, 1, 0), Image.BICUBIC)
    under = under.crop(under.getbbox())
    end.paste(WHITE, ((w * s - under.width) // 2, 178 * s - under.height), under)
    d = ImageDraw.Draw(end)
    for x in np.linspace(9, w - 9, 40):                  # its eyelets
        for y in (5, h - 6):
            d.ellipse([(x - 2) * s, (y - 2) * s, (x + 2) * s, (y + 2) * s], fill=(150, 140, 120))
            d.ellipse([(x - .9) * s, (y - .9) * s, (x + .9) * s, (y + .9) * s], fill=(30, 28, 26))
    a = np.asarray(end.resize((w * 2, h * 2), Image.LANCZOS), np.float32)
    x, y = np.meshgrid(np.linspace(0, 1, w * 2), np.linspace(0, 1, h * 2))
    folds = sum(np.sin(2 * np.pi * (f * x + g * y) + p) for f, g, p in ((5, .6, 0), (11, -.9, 1.7), (17, 1.3, 4), (3, 1.1, 2.4)))
    a = a * (1 + .022 * folds * (1.25 - y))[..., None]   # the cloth's slack
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')


def main(folder):
    os.makedirs(MODELS, exist_ok=True)
    photos = os.path.isdir(PHOTOS)
    stains = surface('SiteConcreteOld') if photos else None
    for name, (model, colour) in COLOURS.items():
        if not photos:                                   # (the colours alone, of what is there)
            out = Image.open(os.path.join(MODELS, name + '.png')).convert('RGB')
        elif name in SURFACES:
            out = surface(name)
        else:
            out = stained(picture_of(folder, model, name), stains, STAINED[name])
        toned(out, colour).save(os.path.join(MODELS, name + '.png'))
    banner().save(os.path.join(MODELS, 'SiteBanner.png'))
    for name, colour in ASPHALT.items():
        path = os.path.join(TEXTURES, name + '.png')
        toned(Image.open(path).convert('RGB'), colour).save(path)
    for kerb in ('kerb_floor', 'kerb_concrete'):
        fade_red(os.path.join(TEXTURES, kerb + '.png'))
    if photos:
        kerb_stripes(os.path.join(TEXTURES, 'kerb_ramp.png'))


if __name__ == '__main__':
    main(sys.argv[1])
