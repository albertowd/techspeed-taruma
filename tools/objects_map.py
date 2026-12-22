"""Draw what stands round the track from above, each thing by name, to talk about it by name:
python tools/objects_map.py [out.png]. Reads the Assetto Corsa build in build/ac (the Top Race
Editor builds it) and the editor's objects and trees (tools/reference/track.json), north up,
as it lies on the ground (tools/compass.py), as tools/track_map.py draws the roads. From techspeed-velopark's.

The grass, the trees and the roads are background colours (the trees too many to draw each); the
buildings, grandstands, tyre walls, fences, walls, light poles and drums are drawn each, named as
the editor names them (its objects' names: RACE_TOWER_1, TYRES_3, POLE_2, PIT_WALL_1).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import kn5io
from compass import NorthUp
from track_map import TRACK, font, triangles as flat_triangles

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'objects_map.png')
TRACK_JSON = os.path.join(ROOT, 'tools', 'reference', 'track.json')
SCALE = 6.            # pixels a metre
MARGIN = 25.          # metres round the roads and objects
TOP = 84              # the key's height, pixels
COLOURS = dict(grass=(204, 220, 178), trees=(120, 160, 104), road=(158, 158, 158), paving=(210, 204, 190),
               building=(196, 112, 96), stand=(150, 90, 170), tyres=(45, 45, 45), fence=(30, 60, 160),
               wall=(110, 110, 120), pole=(250, 200, 20), cone=(240, 110, 20), object=(0, 140, 140))
# the trees' crowns' radius, by their model's name's start
CROWNS = {'euca': 1.5, 'broad': 4., 'pine': 2.5, 'palm': 2.5}
POLES = {'light_pole', 'utility_pole'}
SMALL = {'drum'}                      # drawn as a dot, named
UNNAMED = {'cone', 'board', 'chair', 'kart'}


def triangles(m):
    """The mesh's triangles in x, z, the upright ones too (fences, walls)."""
    f = m['f']
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return m['v'][f][:, :, [0, 2]]


def footprint(tri):
    """Triangles from above as one shape: the flat ones as they lie, the upright ones (walls,
    panels) as their edges, a little wide."""
    polys = []
    for t in tri:
        p = Polygon(t)
        polys.append(p.buffer(.05) if p.area > .01 else LineString(np.r_[t, t[:1]]).buffer(.12))
    return unary_union(polys)


def curve_points(o):
    return np.array([n['p'] for n in o.get('curve', [])], dtype=float).reshape(-1, 2)


def middle_of(P):
    """A line's point halfway along it."""
    if len(P) < 2:
        return P[0]
    line = LineString(P)
    q = line.interpolate(line.length / 2)
    return np.array([q.x, q.y])


def main(out):
    load = lambda f: kn5io.Model(os.path.join(TRACK, f))
    track = json.load(open(TRACK_JSON, encoding='utf-8'))
    objects = track['objects']['objects']
    ground = load('track.kn5')
    floors, around = [], []      # (around: the car circuit's and the streets' plain asphalt, drawn as far as the picture goes)
    for m in ground.meshes:
        n, mat = m['name'], ground.material_name(m)
        if m['visible'] and n.startswith(('1ROAD', '1KERB')) and not n.startswith('1ROAD_KERB'):
            t = flat_triangles(m)
            if len(t):
                kind = 'paving' if 'concrete' in mat.lower() or 'light' in mat.lower() else 'road'
                (around if mat == 'Tarmac Wide' else floors).append((kind, t))

    # the picture spans the roads and the objects, with a margin
    every = np.concatenate([t.reshape(-1, 2) for _, t in floors] + [curve_points(o) for o in objects if o.get('curve')])
    # north up, as the track lies on the ground (tools/compass.py); a band of TOP pixels over it for the title
    frame = NorthUp.over(every, MARGIN, SCALE, offset=(0, TOP), extra=(0, TOP))
    to_px = frame.px
    img = Image.new('RGB', frame.size, COLOURS['grass'])
    d = ImageDraw.Draw(img)

    def fill(g, colour, outline=None, holes=False):
        """A shape filled; its holes painted grass again when holes (the roads' infields), else
        filled too (a building drawn as its walls)."""
        for p in getattr(g, 'geoms', [g]):
            if p.is_empty or p.geom_type != 'Polygon':
                continue
            d.polygon([to_px(*c) for c in p.exterior.coords], fill=colour, outline=outline)
            for h in p.interiors if holes else ():
                d.polygon([to_px(*c) for c in h.coords], fill=COLOURS['grass'])

    def dot(x, z, r, colour, outline=(0, 0, 0)):
        px, py = to_px(x, z)
        d.ellipse((px - r, py - r, px + r, py + r), fill=colour, outline=outline)

    # the trees: their crowns where the editor plants them
    ring = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    crowns = [Polygon(np.c_[np.cos(ring), np.sin(ring)] * next((r for k, r in CROWNS.items() if t['model'].startswith(k)), 3.)
                      * t.get('scale', 1.) + (t['x'], t['z'])) for t in track.get('trees', [])]
    fill(unary_union(crowns), COLOURS['trees'])
    # the roads and paving
    for kind, t in around + floors:
        fill(unary_union([Polygon(x) for x in t]).buffer(.05), COLOURS[kind], holes=kind == 'road')

    # what stands: by its meshes' names (the editor's object's name, then its parts')
    stand = load('track_objects.kn5')
    meshes = [m for m in stand.meshes if len(m['f']) and not m['name'].startswith('1')]
    own = lambda o: [m for m in meshes if m['name'] == o['name'] or m['name'].startswith(o['name'] + '_')]

    def named(o):
        """The object's own meshes, else its share of the meshes the build batched every object of
        its model into (SHED_OPEN_...: the four sheds' roofs in one), the triangles nearer it than
        any other object of that model."""
        ms = own(o)
        if ms:
            return [triangles(m) for m in ms]
        batch = [m for m in meshes if m['name'].startswith(o['model'].upper() + '_')]
        if not batch:
            return []
        t = np.concatenate([triangles(m) for m in batch])
        mates = [curve_points(x)[0] for x in objects if x['model'] == o['model'] and x.get('curve')]
        here = curve_points(o)[0]
        c = t.mean(1)
        nearest = np.linalg.norm(c[:, None] - np.array(mates)[None], axis=2).min(1)
        return [t[np.linalg.norm(c - here, axis=1) <= nearest + 1e-6]]
    labels, unfound = [], []
    for o in sorted(objects, key=lambda o: o['model'] in SMALL | POLES):
        model, name, P = o['model'], o['name'], curve_points(o)
        if not len(P) or model in UNNAMED:
            continue
        if model == 'tyre_stack':
            ts = named(o)
            t = np.concatenate(ts) if ts else np.zeros((0, 3, 2))
            g = unary_union([Polygon(tr).buffer(.15) for tr in t[::6] if Polygon(tr).area > .001]) if len(t) else (
                LineString(P).buffer(.4) if len(P) > 1 else Point(P[0]).buffer(.6))
            fill(g, COLOURS['tyres'], holes=True)
            # a ring round a pole is named under it, the pole over it
            at = middle_of(P) if len(P) > 1 else P[0] - (0, 3.5)
            labels.append((name, *at, 10, (0, 0, 0), False))
        elif model in POLES:
            dot(*P[0], 5, COLOURS['pole'])
            labels.append((name, P[0][0], P[0][1] + 3.5, 10, (110, 80, 0), True))
        elif model in SMALL:
            dot(*P[0], 3, COLOURS['object'])
            # a row of them (the drums) named once: DRUM_1 to 5
            near = [x for x in objects if x['model'] == model and x.get('curve')
                    and np.linalg.norm(curve_points(x)[0] - P[0]) < 6.]
            if near[0] is o:
                c = np.mean([curve_points(x)[0] for x in near], 0)
                text = name if len(near) == 1 else '%s to %s' % (name, near[-1]['name'].rsplit('_', 1)[-1])
                labels.append((text, c[0], c[1] - 2.5, 10, COLOURS['object'], False))
        elif model.startswith(('fence', 'wall')):
            kind = 'fence' if model.startswith('fence') else 'wall'
            for a, b in zip(P[:-1], P[1:], strict=True):
                d.line([to_px(*a), to_px(*b)], fill=COLOURS[kind], width=3)
            labels.append((name, *middle_of(P), 10, COLOURS[kind], True))
        else:
            ts = named(o)
            if not ts or not sum(map(len, ts)):
                unfound.append(name)
                continue
            g = footprint(np.concatenate(ts))
            kind = 'stand' if model.startswith('grandstand') else 'building'
            fill(g, COLOURS[kind], outline=(90, 40, 30))
            c = g.representative_point()
            labels.append((name, c.x, c.y, 10, (60, 20, 10) if kind == 'building' else (70, 20, 90), True))
    for o in objects:
        if o['model'] in UNNAMED and o.get('curve'):
            dot(*curve_points(o)[0], 3, COLOURS['cone'], (90, 40, 0))

    for text, x, z, size, colour, bold in labels:
        px, py = to_px(x, z)
        d.text((px, py), text, fill=colour, font=font(size, bold), anchor='mm', stroke_width=2, stroke_fill=(255, 255, 255))
    # the title and the key
    d.rectangle((0, 0, img.width, TOP - 4), fill=(255, 255, 255))
    d.text((12, 8), 'Techspeed Tarumã: what stands round the track', fill=(0, 0, 0), font=font(22, True))
    d.text((12, 38), 'Drawn from the Assetto Corsa build by tools/objects_map.py, each thing by its name in the editor; '
                     'North up. Trees and grass as background colours.', fill=(60, 60, 60), font=font(12))
    keys = [('trees', 'trees'), ('road', 'road'), ('paving', 'concrete, light asphalt'), ('building', 'building'),
            ('stand', 'grandstand'), ('tyres', 'tyre wall'), ('fence', 'fence'), ('wall', 'wall'),
            ('pole', 'pole'), ('object', 'drum'), ('cone', 'cone')]
    x = img.width - 12
    for k, text in reversed(keys):
        x -= d.textlength(text, font=font(12)) + 26
        d.rectangle((x, 62, x + 14, 74), fill=COLOURS[k], outline=(0, 0, 0))
        d.text((x + 18, 61), text, fill=(0, 0, 0), font=font(12))
    y = img.height - 20
    d.line((20, y, 20 + 50 * SCALE, y), fill=(0, 0, 0), width=3)
    d.text((20, y - 16), '50 m', fill=(0, 0, 0), font=font(12))
    img.save(out, optimize=True)
    print('%s: %d objects named, %d by %d%s' % (os.path.relpath(out, ROOT), len(labels), img.width, img.height,
                                                '; no meshes for ' + ', '.join(unfound) if unfound else ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
