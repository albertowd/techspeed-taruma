"""Plant the woods round the track where the satellite picture has them: python tools/plant_woods.py [--dry] [--picture out.jpg].

The picture (tools/reference/surroundings/picture.jpg, 0.25 m a pixel) is read at 0.5 m a pixel: a tree's crown is darker than
the grass, the earth and the asphalt round it, and rougher than any of them, a roof or the lake (dark and smooth), so the canopy
is where the picture over 5.5 m is darker than CANOPY_LUM and its spread over it more than CANOPY_SD (as the editor's terrain
filters tell the trees from the ground, at a finer scale). Trees are planted on it, each one's crown mostly over the canopy, its
trunk off the roads and the paving (track.kn5's 1ROAD_ meshes), what stands round the track (track_objects.kn5's meshes) and
OpenStreetMap's buildings: so build the track first, as for the other tools.

The trees already in tools/reference/track.json stay as they are; the new ones fill the canopy's gaps round them and are added to
its `trees`, so running it again plants only where there is still room. Near the roads they are the editor's broad leaf trees,
big ones and young eucalyptus among them, as the ones planted by hand; farther out the far wood's (fewer triangles), their crowns
growing with the distance (fewer trees for the same canopy) to RANGE metres from the roads; in the eucalyptus plantation west of
the circuit's hairpin, tall eucalyptus. --dry plants nothing, --picture draws them over the satellite picture to check by eye.
"""
import argparse
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw

import kn5io
from track_map import TRACK, triangles

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACK_JSON = os.path.join(ROOT, 'tools', 'reference', 'track.json')
PICTURE = os.path.join(ROOT, 'tools', 'reference', 'surroundings', 'picture.jpg')

PX = .5                   # metres a pixel of the masks
CANOPY_LUM = 72           # the canopy: darker than this over 5.5 m...
CANOPY_SD = 14            # ...and its brightness spread over it more than this
RANGE = 350.              # metres from the roads the woods are planted to
FEATHER = 70.             # the woods thinning out over their last metres
NEAR = 120.               # the near trees' metres from the roads; the far wood's past it
GROW = (120., 350., .6)   # the crowns grow from this far to this far, by this share more
COVER = .75               # the share of the canopy under a crown's middle (its radius * .6)
OVERLAP = .7              # two crowns' middles at least this many times their radii apart
OFF_ROAD = 3.             # metres a trunk stands at least off a road, paving, an object or a building
SEED = 31

# each model's crown's radius, metres (the editor's catalogue's size across, halved)
CROWN = {f'broad_n{i}': r for i, r in enumerate((4.9, 4.4, 4.9, 4.8, 3.7, 4.3, 5.2, 4.7))}
CROWN |= {f'broad_big_n{i}': r for i, r in enumerate((7.3, 6.4, 5.9, 6.5, 7.2, 7.2))}
CROWN |= {f'broad_far_n{i}': r for i, r in enumerate((5.9, 3.3, 4.5, 6.4, 4.4, 4.8))}
CROWN |= {f'euca_young_{i}': r for i, r in enumerate((2.2, 2.2, 2.3, 2.5, 2.3, 2.3))}
CROWN |= {f'euca_{i}': r for i, r in enumerate((3.4, 3.1, 3.4, 3.7, 3.2, 3.4, 3.3, 3.0, 3.1, 2.8, 3.1, 2.6))}
CROWN |= {'pine_0': 3.7, 'pine_1': 3.1, 'pine_2': 3.5, 'palm_n0': 2.4, 'palm_n1': 2.9, 'palm_n2': 2.9, 'palm_n3': 4.0}
# which trees, by how far from the roads: (model's name's start, share)
NEAR_MIX = (('broad_n', .55), ('broad_big_n', .25), ('euca_young_', .2))
FAR_MIX = (('broad_far_n', .85), ('broad_big_n', .1), ('broad_n', .05))
# the eucalyptus plantation west of the circuit's hairpin, as the picture has it (its trees' long thin shadows): x, z
EUCA_STAND = ((248., 12.), (300., 22.), (372., 22.), (372., -98.), (300., -98.), (262., -88.), (250., -50.))


def box(a, r):
    """The mean of a over the (2r + 1) pixels square round each."""
    c = np.cumsum(np.cumsum(np.pad(a, ((r + 1, r), (r + 1, r)), mode='edge'), 0), 1)
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


def inside(p, ring):
    """Whether the point x, z is inside the ring."""
    x, z = p
    hit = False
    for (x1, z1), (x2, z2) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            hit = not hit
    return hit


class Grid:
    """The masks' pixels over the picture's area, north up and west on the left (as the picture): row i, column j is x, z of
    x0 - j * PX, z0 - i * PX."""

    def __init__(s, area):
        (xa, xb), (za, zb) = area
        s.x0, s.z0 = xb, zb
        s.n = int(round((xb - xa) / PX)), int(round((zb - za) / PX))   # columns, rows

    def px(s, x, z):
        return (s.x0 - x) / PX, (s.z0 - z) / PX

    def ij(s, x, z):
        c, r = s.px(x, z)
        return int(r), int(c)


def canopy(g):
    """Where the picture has a tree's crown, by pixel."""
    im = Image.open(PICTURE).convert('L').resize(g.n, Image.BOX)
    L = np.asarray(im, dtype=np.float32)
    m = box(L, 5)
    sd = np.sqrt(np.maximum(box(L * L, 5) - m * m, 0))
    return (m < CANOPY_LUM) & (sd > CANOPY_SD)


def buildings(track):
    """OpenStreetMap's buildings as rings of x, z (as the editor's terrain reads them)."""
    loc = json.load(open(os.path.join(ROOT, track['terrain']['place']['location']), encoding='utf-8'))
    lat0, lon0 = loc['geotag']
    c, s, earth = math.cos(loc['theta']), math.sin(loc['theta']), 6378137.
    out = []
    for f in track['terrain'].get('buildings', {}).get('files', []):
        for e in json.load(open(os.path.join(ROOT, f), encoding='utf-8'))['elements']:
            if e.get('type') == 'way' and 'building' in e.get('tags', {}) and e.get('geometry'):
                ring = []
                for q in e['geometry']:
                    east = math.radians(q['lon'] - lon0) * earth * math.cos(math.radians(lat0)) - loc['east']
                    north = math.radians(q['lat'] - lat0) * earth - loc['north']
                    ring.append((-(c * east + s * north), -s * east + c * north))
                out.append(ring)
    return out


def blocked(g, track):
    """Where no trunk may stand: the roads and paving, what stands round the track, the buildings, OFF_ROAD metres round them;
    and the roads' points, to measure how far from them a tree is."""
    img = Image.new('L', g.n, 0)
    d = ImageDraw.Draw(img)
    floor = kn5io.Model(os.path.join(TRACK, 'track.kn5'))
    road_pts = []
    for m in floor.meshes:
        if m['name'].startswith('1ROAD'):
            t = triangles(m)
            for tri in t:
                d.polygon([g.px(x, z) for x, z in tri], fill=255)
            road_pts.append(t.reshape(-1, 2))
    kerbs = kn5io.Model(os.path.join(TRACK, 'track_kerbs.kn5'))
    stand = kn5io.Model(os.path.join(TRACK, 'track_objects.kn5'))
    for m in kerbs.meshes + stand.meshes:
        f = m['f']
        if len(f):
            for tri in m['v'][f][:, :, [0, 2]]:
                d.polygon([g.px(x, z) for x, z in tri], fill=255, outline=255)
    for ring in buildings(track):
        d.polygon([g.px(x, z) for x, z in ring], fill=255, outline=255)
    b = np.asarray(img) > 0
    r = int(round(OFF_ROAD / PX))
    return box(b.astype(np.float32), r) > 0, np.concatenate(road_pts)


def distance_from(points, g, step=4.):
    """Metres from the nearest of the points, on a grid of step metres (rows along z down, columns along x down, as the masks)."""
    pts = points[::max(1, len(points) // 3000)]
    # the points thinned to one in each 2 m square
    keep = {}
    for x, z in pts:
        keep.setdefault((round(x / 2), round(z / 2)), (x, z))
    pts = np.array(list(keep.values()))
    cols, rows = int(g.n[0] * PX / step), int(g.n[1] * PX / step)
    X = g.x0 - (np.arange(cols) + .5) * step
    Z = g.z0 - (np.arange(rows) + .5) * step
    out = np.full((rows, cols), np.inf, dtype=np.float32)
    for k in range(0, len(pts), 256):
        p = pts[k:k + 256]
        dx = X[None, :, None] - p[None, None, :, 0]
        for i, z in enumerate(Z):
            dz = z - p[:, 1]
            out[i] = np.minimum(out[i], np.sqrt(dx[0] ** 2 + dz[None, :] ** 2).min(1))
    return lambda x, z: float(out[min(rows - 1, max(0, int((g.z0 - z) / step))), min(cols - 1, max(0, int((g.x0 - x) / step)))])


def pick(rng, mix):
    u, acc = rng.random(), 0.
    for start, share in mix:  # noqa: B007  (start is the one the loop stops at, used after it)
        acc += share
        if u <= acc:
            break
    names = [k for k in CROWN if k.startswith(start) and k[len(start):].isdigit()]
    return names[rng.integers(len(names))]


def plant(track, dry=False, picture=None):
    g = Grid(track['terrain']['image']['area_x_z'])
    print('the canopy ...')
    wood = canopy(g)
    print('the roads, objects and buildings ...')
    no, road_pts = blocked(g, track)
    print('how far from the roads ...')
    far = distance_from(road_pts, g)
    # the canopy's share round each pixel, to see how much of a crown is over it
    share = {}

    def cover(x, z, r):
        k = max(1, int(round(r * .6 / PX)))
        if k not in share:
            share[k] = box(wood.astype(np.float32), k)
        i, j = g.ij(x, z)
        return share[k][i, j]

    trees = track['trees']
    cell = 8.
    hashed = {}

    def add(t, r):
        hashed.setdefault((int(t['x'] // cell), int(t['z'] // cell)), []).append((t['x'], t['z'], r))

    def room(x, z, r):
        cx, cz = int(x // cell), int(z // cell)
        for a in range(cx - 2, cx + 3):
            for b in range(cz - 2, cz + 3):
                for (u, v, q) in hashed.get((a, b), ()):
                    if (u - x) ** 2 + (v - z) ** 2 < (OVERLAP * (r + q)) ** 2:
                        return False
        return True

    for t in trees:
        add(t, CROWN.get(t['model'], 4.) * t.get('scale', 1.))

    rng = np.random.default_rng(SEED)
    # the candidates: a point in each metre square of the canopy, in a random order
    I, J = np.nonzero(wood[::2, ::2])
    xs = g.x0 - (J * 2 + rng.random(len(J)) * 2) * PX
    zs = g.z0 - (I * 2 + rng.random(len(I)) * 2) * PX
    order = rng.permutation(len(xs))
    new = []
    for k in order:
        x, z = float(xs[k]), float(zs[k])
        d = far(x, z)
        # the woods' edge thinning out over its last FEATHER metres, not cut round
        if d > RANGE or rng.random() < (d - RANGE + FEATHER) / FEATHER:
            continue
        i, j = g.ij(x, z)
        if no[i, j]:
            continue
        if inside((x, z), EUCA_STAND):
            model = pick(rng, (('euca_', 1.),))
            scale = rng.uniform(.85, 1.1)
        else:
            model = pick(rng, NEAR_MIX if d < NEAR else FAR_MIX)
            a, b, more = GROW
            scale = rng.uniform(.85, 1.15) * (1 + more * min(1., max(0., (d - a) / (b - a))))
        r = CROWN[model] * scale
        if cover(x, z, r) < COVER or not room(x, z, r):
            continue
        t = dict(model=model, x=round(x, 2), z=round(z, 2), heading=round(float(rng.uniform(-math.pi, math.pi)), 3),
                 scale=round(float(scale), 3))
        add(t, r)
        new.append(t)

    count = {}
    for t in new:
        k = re.sub(r'_n?\d+$', '', t['model'])
        count[k] = count.get(k, 0) + 1
    print(f'{len(new)} trees planted ({", ".join(f"{v} {k}" for k, v in sorted(count.items()))}), {len(trees) + len(new)} in all')
    if picture:
        draw(g, trees, new, picture)
    if not dry:
        track['trees'] = trees + new
        # as the editor writes it
        open(TRACK_JSON, 'w', encoding='utf-8', newline='\n').write(json.dumps(track, indent=1))
        print('written', os.path.relpath(TRACK_JSON, ROOT))
    return new


def draw(g, old, new, out, span=RANGE + 250.):
    """The trees over the satellite picture, the old ones yellow, the new ones by kind, 2 pixels a metre."""
    im = Image.open(PICTURE)
    mpp = 1 / 4.
    c = lambda x, z: ((1000 - x) / mpp, (1000 - z) / mpp)
    L, T = c(span, span)
    R, B = c(-span, -span)
    size = int(2 * span * 2)
    pic = im.crop((int(L), int(T), int(R), int(B))).resize((size, size), Image.LANCZOS)
    d = ImageDraw.Draw(pic)
    to = lambda x, z: ((span - x) * 2, (span - z) * 2)
    colours = dict(broad_far=(255, 140, 0), broad_big=(255, 0, 255), broad=(255, 255, 0), euca_young=(255, 60, 60),
                   euca=(0, 220, 255), pine=(0, 120, 255), palm=(255, 255, 255))
    for ts, width in ((old, 1), (new, 2)):
        for t in ts:
            kind = next(k for k in colours if t['model'].startswith(k + '_'))
            r = CROWN.get(t['model'], 4.) * t.get('scale', 1.) * 2
            X, Y = to(t['x'], t['z'])
            d.ellipse((X - r, Y - r, X + r, Y + r), outline=(200, 200, 200) if ts is old else colours[kind], width=width)
    pic.save(out, quality=88)
    print('drawn', out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dry', action='store_true', help='plant nothing, only count (and draw)')
    ap.add_argument('--picture', help='draw the trees over the satellite picture into this file')
    a = ap.parse_args()
    plant(json.load(open(TRACK_JSON, encoding='utf-8')), a.dry, a.picture)
