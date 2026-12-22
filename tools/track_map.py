"""Draw the track from above with the name of every road and kerb on it, to talk about them by
name: python tools/track_map.py [out.png]. Reads the Assetto Corsa build in build/ac (the Top Race
Editor builds it), north up, as it lies on the ground (tools/compass.py). From techspeed-velopark's."""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon
from shapely.ops import unary_union

import kn5io
from compass import NorthUp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK = os.path.join(ROOT, 'build', 'ac', 'content', 'tracks', 'techspeed_taruma')
OUT = os.path.join(ROOT, 'docs', 'track_map.png')
SCALE = 9.            # pixels a metre
TOP = 120             # the key's height, pixels
GRASS, ROAD, PAVING = (196, 214, 170), (150, 150, 150), (206, 200, 186)
# the kerbs' materials, as the editor names them, by the start of their name
KERBS = {'KerbConcrete': ((40, 90, 200), 'concrete kerb'), 'KerbRamp': ((214, 50, 50), 'ramp kerb'),
         'KerbFloor': ((230, 140, 20), 'floor kerb'), 'KerbRound': ((235, 195, 0), 'round kerb'),
         'Rumble': ((200, 60, 200), 'other kerb')}


def font(size, bold=False):
    for name in (('arialbd.ttf', 'DejaVuSans-Bold.ttf') if bold else ('arial.ttf', 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def triangles(m):
    """The mesh's triangles in x, z, without the ones blanked out of it or standing on edge."""
    f = m['f']
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    t = m['v'][f][:, :, [0, 2]]
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return t[np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) > 1e-8]


def shape(tri):
    return unary_union([Polygon(t) for t in tri]).buffer(.05).buffer(-.05)


def kerb_kind(mat):
    return next((k for k in KERBS if mat.startswith(k)), None)


def road_label(n):
    """A road's name on the map: the editor's 1ROAD_MAIN_1 as MAIN 1, 1ROAD_LINK_28 as LINK 28."""
    return n[len('1ROAD_'):].replace('_', ' ') if n.startswith('1ROAD_') else n


def kerb_label(n):
    """A kerb's name on the map: the editor's 1KERB_KERB_E_<road>_<n> as <road>.<n> (MAIN_2.3: MAIN_2's fourth kerb)."""
    rest = n.split('KERB_', 2)[-1] if 'KERB_' in n else n
    if rest.startswith('E_') and '_' in rest[2:]:
        road, i = rest[2:].rsplit('_', 1)
        return f'{road}.{i}'
    return rest


def largest(g):
    return max(getattr(g, 'geoms', [g]), key=lambda p: p.area)


def main(out):
    # the editor's build: the roads in track.kn5, the kerbs in track_kerbs.kn5
    roads, concrete, kerb_shapes = [], [], []      # (concrete: the concrete roads and the paved yards)
    for fn in ('track.kn5', 'track_kerbs.kn5'):
        mdl = kn5io.Model(os.path.join(TRACK, fn))
        for m in mdl.meshes:
            n, mat = m['name'], mdl.material_name(m)
            kind = kerb_kind(mat)
            if kind or n.startswith(('1KERB', '1ROAD_KERB')):
                t = triangles(m)
                if len(t):
                    kerb_shapes.append((kerb_label(n), kind or 'Rumble', t))
            # (the car circuit's and the streets' plain asphalt, Tarmac Wide, is left out)
            elif n.startswith('1ROAD') and mat != 'Tarmac Wide':
                t = triangles(m)
                if len(t):
                    (concrete if 'concrete' in mat.lower() or n.startswith('1ROAD_PAVE') else roads).append((n, t))
    every = np.concatenate([t for _, t in roads + concrete])
    # north up, as the track lies on the ground; a band of TOP pixels over it for the title
    frame = NorthUp.over(every, 10, SCALE, offset=(0, TOP), extra=(0, TOP))
    W, H = frame.size
    P = frame.pxs
    im = Image.new('RGB', (int(W), int(H)), GRASS)
    d = ImageDraw.Draw(im)
    for _, tri in concrete:
        for t in tri:
            d.polygon(P(t), fill=PAVING)
    for _, tri in roads:
        for t in tri:
            d.polygon(P(t), fill=ROAD)
    # the road meshes' outlines, so where one ends and the next starts shows
    for _, tri in roads + concrete:
        for g in getattr(shape(tri), 'geoms', [shape(tri)]):
            d.line(P(np.array(g.exterior.coords)), fill=(110, 110, 110), width=1)
    for _, kind, tri in kerb_shapes:
        for t in tri:
            d.polygon(P(t), fill=KERBS[kind][0])
    name_font = font(20, True)
    for name, tri in roads + concrete:
        g = largest(shape(tri))
        if g.area < 2:
            continue
        x, y = P([g.representative_point().coords[0]])[0]
        d.text((x, y), road_label(name), font=name_font, fill=(30, 30, 30), anchor='mm', stroke_width=2, stroke_fill=(235, 235, 235))
    kerb_font = font(16, True)
    for label, kind, tri in kerb_shapes:
        c = tri.reshape(-1, 2)
        p = c[np.linalg.norm(c - c.mean(0), axis=1).argmin()]
        x, y = P([p])[0]
        d.text((x, y), label, font=kerb_font, fill=KERBS[kind][0], anchor='mm', stroke_width=3, stroke_fill='white')
    # the key
    d.rectangle((0, 0, W, TOP - 10), fill='white')
    d.text((20, 14), 'Techspeed Tarumã: roads and kerbs by name', font=font(30, True), fill=(20, 20, 20))
    d.text((20, 58), 'Roads are the 1ROAD_ meshes of track.kn5 (MAIN 1 = 1ROAD_MAIN_1); kerbs are the 1KERB_KERB_ meshes of '
                     'track_kerbs.kn5, by their road and number (MAIN_2.3 = 1KERB_KERB_E_MAIN_2_3). North up.',
           font=font(17), fill=(60, 60, 60))
    x = 20
    used = [k for k in KERBS if any(kind == k for _, kind, _ in kerb_shapes)]
    for col, what in [(ROAD, 'road'), (PAVING, 'concrete, paved yard')] + [KERBS[k] for k in used]:
        d.rectangle((x, 86, x + 22, 104), fill=col, outline=(80, 80, 80))
        d.text((x + 30, 84), what, font=font(17), fill=(40, 40, 40))
        x += 60 + int(d.textlength(what, font=font(17)))
    d.line((W - 20 - 50 * SCALE, 98, W - 20, 98), fill=(20, 20, 20), width=4)
    d.text((W - 20 - 50 * SCALE, 72), '50 m', font=font(17), fill=(20, 20, 20))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, optimize=True)
    print('%s: %d roads, %d concrete or paved, %d kerbs, %dx%d'
          % (os.path.relpath(out, ROOT), len(roads), len(concrete), len(kerb_shapes), W, H))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
