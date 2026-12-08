"""The land round the track, out to where it is seen from it: its heights and pictures, for the terrain's far part (track.json's
terrain.far, which the editor's build lays as the far ground).

    python tools/far_land.py heights HALF STEP OUT.json [SKIP]     Google Elevation, a point every STEP metres over -HALF..HALF
                                                                   (x and z); with SKIP, none inside that square (a finer file has them)
    python tools/far_land.py google HALF MPP ZOOM OUT.jpg          Google's satellite picture (the Maps Static API at ZOOM)
    python tools/far_land.py esri HALF MPP ZOOM OUT.jpg            Esri World Imagery's (its tiles at ZOOM; no key)

Each over the square -HALF..HALF round the track's origin (tools/reference/elevation/location.json), x west and z north. A
picture is MPP metres a pixel, north up and west on the left (its first pixel at x max, z max), as the editor's are, with
OUT.json beside it saying where it is from. Google's need a Google Maps API key in GOOGLE_API_KEY (never printed).

Tarumã's, 5 December 2026: the hills that make its skyline are 1 to 4 km off, Porto Alegre's (Morro Santana) 10 km
to the west, 1.2 degrees up from the start straight.

    python tools/far_land.py heights 4020 30 tools/reference/elevation/heights_google-elevation_2026-12-05_30m.json 1110
    python tools/far_land.py heights 16500 100 tools/reference/elevation/heights_google-elevation_2026-12-05_100m.json 4000
    python tools/far_land.py google 2048 1 17 tools/reference/surroundings/far_middle.jpg
    python tools/far_land.py esri 16384 8 14 tools/reference/surroundings/far_outer.jpg

Esri's outer picture: Google's at that zoom is a patchwork of hazy blue surveys there.
"""
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EARTH = 6378137
with open(os.path.join(ROOT, 'tools', 'reference', 'elevation', 'location.json'), encoding='utf8') as _f:
    LAT0, LON0 = json.load(_f)['geotag']
ELEVATION = 'https://maps.googleapis.com/maps/api/elevation/json'
STATIC = 'https://maps.googleapis.com/maps/api/staticmap'
ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
BATCH = 400                 # points a request (Google takes 512, its URLs up to 16 kB)
SIZE, LOGO = 640, 24        # a static picture's side, and the strips at its top and bottom left out (its logo), at scale 1


def key():
    k = os.environ.get('GOOGLE_API_KEY', '').strip()
    if not k:
        raise SystemExit('no Google Maps API key: set GOOGLE_API_KEY')
    return k


def fetch(url, k=None, tries=4):
    """An answer's bytes, tried again on a failure; the key out of what is said."""
    req = urllib.request.Request(url, headers={'User-Agent': 'track-tools'})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if attempt == tries - 1:
                said = str(e)
                raise SystemExit(said.replace(k, '...') if k else said) from None
            time.sleep(2 * (attempt + 1))


def latlon(x, z):
    return LAT0 + np.degrees(z / EARTH), LON0 + np.degrees(-x / (EARTH * math.cos(math.radians(LAT0))))


def world_px(lat, lon, zoom):
    n = 256 * 2 ** zoom
    s = np.sin(np.radians(lat))
    return (lon + 180) / 360 * n, (0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)) * n


def heights(half, step, out, skip=-1.):
    n = int(round(2 * half / step)) + 1
    pts = [(-half + i * step, -half + j * step) for j in range(n) for i in range(n)]
    pts = [(x, z, *map(float, latlon(x, z))) for x, z in pts if not (abs(x) < skip and abs(z) < skip)]
    k = key()
    rows = []
    for b in range(0, len(pts), BATCH):
        chunk = pts[b:b + BATCH]
        q = urllib.parse.urlencode({'locations': '|'.join(f'{a:.7f},{o:.7f}' for _, _, a, o in chunk), 'key': k})
        ans = json.loads(fetch(f'{ELEVATION}?{q}', k))
        if ans.get('status') != 'OK':
            raise SystemExit(f"Google Elevation: {ans.get('status')} {ans.get('error_message', '')}")
        for (x, z, a, o), r in zip(chunk, ans['results'], strict=True):
            rows.append([x, z, round(a, 7), round(o, 7), round(r['elevation'], 3), round(r.get('resolution', 0), 2)])
        print(f'{min(b + BATCH, len(pts))}/{len(pts)}', flush=True)
    doc = {'source': 'Google Elevation (© Google)', 'fetched': time.strftime('%Y-%m-%d'), 'grid_m': step,
           'area_x_z': [[-half, half], [-half, half]], 'shape': [n, n], 'location': 'location.json',
           'columns': ['x', 'z', 'lat', 'lon', 'elevation', 'resolution'], 'rows': rows}
    if skip > 0:
        doc['without_x_z'] = [[-skip, skip], [-skip, skip]]
    with open(out, 'w', encoding='utf8', newline='\n') as f:
        json.dump(doc, f)


def sampled(mos, px0, py0, zoom, half, mpp):
    """A mosaic (its first pixel world pixel px0, py0 at zoom) sampled onto the track's x and z: each pixel's middle,
    linear between the mosaic's, the mosaic shrunk first where the picture is coarser (each pixel the mean it covers)."""
    n = int(round(2 * half / mpp))
    t = (np.arange(n) + 0.5) * mpp
    X, Z = np.meshgrid(half - t, half - t)
    wx, wy = world_px(*latlon(X, Z), zoom)
    fx, fy = wx - px0 - 0.5, wy - py0 - 0.5
    img = Image.fromarray(mos)
    f = int(mpp / (2 * math.pi * EARTH * math.cos(math.radians(LAT0)) / (256 * 2 ** zoom)))
    if f > 1:
        img = img.resize((mos.shape[1] // f, mos.shape[0] // f), Image.BOX)
        fx, fy = (fx + 0.5) / f - 0.5, (fy + 0.5) / f - 0.5
    m = np.asarray(img).astype(np.float32)
    x0 = np.clip(np.floor(fx).astype(int), 0, m.shape[1] - 2)
    y0 = np.clip(np.floor(fy).astype(int), 0, m.shape[0] - 2)
    ax, ay = np.clip(fx - x0, 0, 1)[..., None], np.clip(fy - y0, 0, 1)[..., None]
    v = m[y0, x0] * (1 - ax) * (1 - ay) + m[y0, x0 + 1] * ax * (1 - ay) + m[y0 + 1, x0] * (1 - ax) * ay + m[y0 + 1, x0 + 1] * ax * ay
    return Image.fromarray(np.clip(v + 0.5, 0, 255).astype(np.uint8)), n


def corners(half, zoom):
    """The square's world pixels at zoom: its west, north, east and south edges."""
    wx0, wy1 = world_px(*latlon(half, -half), zoom)
    wx1, wy0 = world_px(*latlon(-half, half), zoom)
    return float(wx0), float(wy0), float(wx1), float(wy1)


def google(half, mpp, zoom, out):
    """Static pictures 640 square at scale 2 (each a zoom + 1's pixels), their logo strips cut off, side by side."""
    k = key()
    px0, py0, px1, py1 = corners(half, zoom)
    px0, py0, px1, py1 = px0 - 8, py0 - 8, px1 + 8, py1 + 8
    sx, sy = SIZE, SIZE - 2 * LOGO
    nx, ny = math.ceil((px1 - px0) / sx), math.ceil((py1 - py0) / sy)
    mos = np.zeros((ny * sy * 2, nx * sx * 2, 3), np.uint8)
    world = 256 * 2 ** zoom
    for j in range(ny):
        for i in range(nx):
            cx, cy = px0 + (i + 0.5) * sx, py0 + (j + 0.5) * sy
            lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * cy / world))))
            q = urllib.parse.urlencode({'center': f'{lat:.7f},{cx / world * 360 - 180:.7f}', 'zoom': zoom, 'size': f'{SIZE}x{SIZE}',
                                        'scale': 2, 'maptype': 'satellite', 'format': 'jpg', 'key': k})
            im = np.asarray(Image.open(io.BytesIO(fetch(f'{STATIC}?{q}', k))).convert('RGB'))
            mos[j * sy * 2:(j + 1) * sy * 2, i * sx * 2:(i + 1) * sx * 2] = im[LOGO * 2:(SIZE - LOGO) * 2]
            print(f'{j * nx + i + 1}/{nx * ny}', flush=True)
    credit = f'Google Maps, zoom {zoom}, fetched {time.strftime("%Y-%m-%d")} (Imagery © Google)'
    return sampled(mos, px0 * 2, py0 * 2, zoom + 1, half, mpp), credit


def esri(half, mpp, zoom, out):
    """Esri World Imagery's tiles over the square, side by side."""
    px0, py0, px1, py1 = corners(half, zoom)
    tx0, ty0, tx1, ty1 = int(px0 // 256), int(py0 // 256), int(px1 // 256), int(py1 // 256)
    mos = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), np.uint8)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            im = np.asarray(Image.open(io.BytesIO(fetch(ESRI.format(z=zoom, x=tx, y=ty)))).convert('RGB'))
            mos[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = im
        print(f'{ty - ty0 + 1}/{ty1 - ty0 + 1} rows', flush=True)
    return (sampled(mos, tx0 * 256, ty0 * 256, zoom, half, mpp),
            f'Esri World Imagery, zoom {zoom}, fetched {time.strftime("%Y-%m-%d")} (Esri, Maxar, Earthstar Geographics)')


def picture(how, half, mpp, zoom, out):
    (im, n), source = how(half, mpp, zoom, out)
    im.save(out, quality=92)
    with open(os.path.splitext(out)[0] + '.json', 'w', encoding='utf8', newline='\n') as f:
        json.dump({'source': source, 'area_x_z': [[-half, half], [-half, half]], 'metres_a_pixel': mpp, 'size': [n, n]}, f, indent=1)


if __name__ == '__main__':
    what, a = sys.argv[1], sys.argv[2:]
    if what == 'heights':
        heights(float(a[0]), float(a[1]), a[2], float(a[3]) if len(a) > 3 else -1.)
    elif what in ('google', 'esri'):
        picture(google if what == 'google' else esri, float(a[0]), float(a[1]), int(a[2]), a[3])
    else:
        raise SystemExit(__doc__)
