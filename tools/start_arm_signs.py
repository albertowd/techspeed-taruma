"""The signs on the old start light's arm, as an onboard of October 2018 shows them over Tarumã's start line
(tools/reference/video, its first 10 s): Tarumã in black between two chequered bands, and the drivers' school's name
in blue over a blue band. Each is the track's own picture of the editor's plain one (its scripts/scenery.ts draws the
arm, start_arm): source/textures/models/StartArmSign.png (512 by 220, the sign's 0.75 by 0.32 m) and StartArmSign2.png
(512 by 168, its 1.1 by 0.36 m).

    python tools/start_arm_signs.py

Lettered in Arial Bold Italic, Windows' own (C:/Windows/Fonts/arialbi.ttf), as the signs were.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'source', 'textures', 'models')
FONT = 'C:/Windows/Fonts/arialbi.ttf'
WHITE = (236, 236, 232)
BLACK = (24, 24, 26)
BLUE = (40, 112, 178)
SS = 4                                             # drawn this many times bigger, then made smaller: smooth edges


def lettered(size, lines, color, box):
    """An image of size (drawn SS times bigger) with lines of text, each as big as fits, centred in box (x0, y0, x1, y1)."""
    w, h = size
    im = Image.new('RGB', (w * SS, h * SS), WHITE)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = (v * SS for v in box)
    row = (y1 - y0) / len(lines)
    for i, s in enumerate(lines):
        px = int(row * .9)
        f = ImageFont.truetype(FONT, px)
        while d.textlength(s, font=f) > (x1 - x0) and px > 8:
            px -= 4
            f = ImageFont.truetype(FONT, px)
        d.text(((x0 + x1) / 2, y0 + row * (i + .5)), s, font=f, fill=color, anchor='mm')
    return im, d


def chequers(d, y, w, square):
    """A band of two rows of squares, square pixels each, from y (all SS times bigger)."""
    for r in range(2):
        for c in range(w // square + 1):
            if (r + c) % 2:
                x = c * square
                d.rectangle((x * SS, (y + r * square) * SS, (x + square) * SS - 1, (y + (r + 1) * square) * SS - 1), fill=BLACK)


def taruma():
    im, d = lettered((512, 220), ['Tarumã'], BLACK, (30, 40, 482, 180))
    chequers(d, 6, 512, 11)
    chequers(d, 192, 512, 11)
    return im.resize((512, 220), Image.LANCZOS)


def school():
    im, d = lettered((512, 168), ['Escola Gaúcha', 'de Pilotos'], BLUE, (40, 10, 472, 140))
    d.rectangle((0, 147 * SS, 512 * SS, 168 * SS), fill=BLUE)
    return im.resize((512, 168), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, im in (('StartArmSign.png', taruma()), ('StartArmSign2.png', school())):
        im.save(os.path.join(OUT, name))
        print(name, im.size)


if __name__ == '__main__':
    main()
