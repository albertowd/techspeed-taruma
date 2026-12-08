"""The lettering on the sides of the ambulance parked by Tarumã's pit exit, as in the March 2026 onboard
(tools/reference/video): the blue star of life, the rod and its snake white in it, over AMBULÂNCIA in dark blue, on
nothing (see-through). The editor's scripts/scenery.ts lays it over the van's white (its SiteVanSide picture,
512 by 256): on the van's sides the star and the word apart, the star high and the word low with the sliding
door's rail between them, as on the van; the word alone on its back and turned round on its hood. Where the word is
in the picture is its VAN_WORD, and the star's and the word's rectangles are in its vanDetails: to be measured again
if the layout here changes.

    python tools/ambulance_lettering.py ../top-race-editor/scripts/pictures/ambulance_lettering.png

The words are in Pillow's own face (its default font, made heavier by a stroke), so no font file is needed.
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 512, 256
SS = 4                      # drawn this many times over and scaled down, for smooth edges
BLUE = (36, 92, 196, 255)   # the star
INK = (22, 34, 70, 255)     # the words
WHITE = (250, 250, 250, 255)


def star(d, cx, cy, arm, bar, edge):
    """The star of life: three bars a third of a turn apart, white edged; the rod of Asclepius in it."""
    for grow, fill in ((edge, WHITE), (0, BLUE)):
        for k in range(3):
            a = math.radians(90 + 60 * k)
            ux, uy = math.cos(a), -math.sin(a)
            vx, vy = -uy, ux
            L, B = arm + grow, bar / 2 + grow
            corners = ((1, 1), (1, -1), (-1, -1), (-1, 1))
            d.polygon([(cx + ux * s * L + vx * t * B, cy + uy * s * L + vy * t * B) for s, t in corners], fill=fill)
    # (the rod, and the snake round it)
    rod = bar * 0.12
    d.rectangle([cx - rod, cy - arm * 0.8, cx + rod, cy + arm * 0.8], fill=WHITE)
    pts = [(cx + math.sin(t / 30 * 3 * math.pi) * bar * 0.28, cy + arm * 0.6 - t / 30 * arm * 1.2) for t in range(31)]
    d.line(pts, fill=WHITE, width=max(1, int(rod * 1.6)), joint='curve')
    d.ellipse([cx - rod * 2.2, cy - arm * 0.68 - rod * 2.2, cx + rod * 2.2, cy - arm * 0.68 + rod * 1.2], fill=WHITE)


def main(out):
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    star(d, W * SS / 2, 92 * SS, 74 * SS, 44 * SS, 4 * SS)
    # (its face has no Â: an A, its circumflex drawn over it)
    words, hat = 'AMBULANCIA', 5
    font = ImageFont.load_default(46 * SS)
    stroke = 2 * SS
    box = d.textbbox((0, 0), words, font=font, stroke_width=stroke)
    x0, y0 = (W * SS - (box[2] - box[0])) / 2 - box[0], 192 * SS - box[1]
    d.text((x0, y0), words, font=font, fill=INK, stroke_width=stroke, stroke_fill=INK)
    a = d.textbbox((x0, y0), words[:hat], font=font, stroke_width=stroke)[2]
    b = d.textbbox((x0, y0), words[:hat + 1], font=font, stroke_width=stroke)[2]
    top = d.textbbox((x0, y0), words, font=font, stroke_width=stroke)[1]
    mid, half = (a + b) / 2 - stroke / 2, (b - a) * 0.3
    d.line([(mid - half, top - 4 * SS), (mid, top - 12 * SS), (mid + half, top - 4 * SS)], fill=INK, width=4 * SS, joint='curve')
    im.resize((W, H), Image.LANCZOS).save(out)
    print(f'{out}: {W} by {H}')


if __name__ == '__main__':
    main(sys.argv[1])
