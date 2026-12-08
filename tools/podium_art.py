"""The podium's pictures, in the yard at Tarumã's lounge's west end, where the karts' drivers have their photos and
their trophies: five places, the backdrop behind them black with Techspeed's brand on it (the March 2026 onboard and
the April 360 one, tools/reference/video, have its back from the track: a black panel along the fence).

    python tools/podium_art.py ../top-race-editor/scripts/pictures

The backdrop is the track's own: source/textures/models/SiteBackdrop.png (1024 by 492, the backdrop's 5 by 2.4 m), the T on
its white tile and the TECHSPEED wordmark over black, in rows staggered half a step, as a step and repeat is; the
the track's own over the editor's plain picture of the backdrop. podium_numbers.png (640 by 128), in the folder given:
the places' numbers on nothing (see-through) as the steps stand, 4 2 1 3 5, each in a cell 128 square, which the
editor's scripts/scenery.ts lays over black.
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from techspeed_brand import t_logo, text, wordmark  # noqa: E402

W, H = 1024, 492
ROWS = 4


def tile(side):
    """The T on a white tile, side pixels square."""
    mask = Image.new('L', (side, side), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side - 1, side - 1), side * .11, fill=255)
    im = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    im.paste(Image.new('RGBA', (side, side), (246, 246, 246, 255)), (0, 0), mask)
    im.alpha_composite(t_logo(side))
    return im


def backdrop():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    row = H / ROWS
    side = int(row * .46)
    mark = wordmark(int(row * .2))
    unit = side * 1.5 + mark.width                 # a T and its wordmark
    step = unit + side * 1.2                       # then the next
    full = int((W - unit) // step) + 1             # as many as the width holds, the middle row one fewer
    for r in range(ROWS):
        y = row * (r + .5)
        n = full - r % 2
        x = (W - (unit + step * (n - 1))) / 2
        for _ in range(n):
            for thing, at in ((tile(side), x), (mark, x + side * 1.5)):
                im.alpha_composite(thing, (int(at), int(y - thing.height / 2)))
            x += step
    return im


def podium():
    im = Image.new('RGBA', (640, 128), (0, 0, 0, 0))
    for i, n in enumerate('42135'):
        d = text(n, 84)
        im.alpha_composite(d, (int(128 * i + 64 - d.width / 2), int(64 - d.height / 2)))
    return im


if __name__ == '__main__':
    out = sys.argv[1]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    over_black = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    over_black.alpha_composite(backdrop())
    over_black.convert('RGB').save(os.path.join(root, 'source', 'textures', 'models', 'SiteBackdrop.png'))
    podium().save(os.path.join(out, 'podium_numbers.png'))
