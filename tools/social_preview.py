"""docs/social_preview.jpg, the repository's picture on GitHub (1280 x 640), from a screenshot of the track:

    python tools/social_preview.py <screenshot> [--x 0.5]

The screenshot (or a render, docs/renders/1-overview.jpg) scaled to cover 1280 x 640 and cut to it (--x: where across
it the cut lies, 0 its left edge, 1 its right), darkening to grey at the foot, with the Techspeed badge over its lower
left and the track's name under it, as Techspeed Kart's tools/render_docs.py makes its own. Upload it to GitHub
after (Settings, Social preview)."""
import argparse
import os

from PIL import Image

import techspeed_brand as brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZE = (1280, 640)                  # GitHub's social preview size
CAPTION = 'TARUMÃ - VIAMÃO'


def social_preview(screen, x=0.5):
    w, h = SIZE
    shot = Image.open(screen).convert('RGB')
    scale = max(w / shot.width, h / shot.height)
    shot = shot.resize((round(shot.width * scale), round(shot.height * scale)), Image.LANCZOS)
    left = round((shot.width - w) * x)
    top = (shot.height - h) // 2
    im = shot.crop((left, top, left + w, top + h)).convert('RGBA')
    fade = Image.linear_gradient('L').resize((w, h // 2))          # 0 at its top, 255 at its foot
    shade = Image.new('RGBA', (w, h // 2), (24, 24, 28, 255))
    shade.putalpha(fade.point(lambda a: int(a * 0.6)))
    im.alpha_composite(shade, (0, h - h // 2))
    badge = brand.badge(520)
    im.alpha_composite(badge, (55, 425))
    caption = brand.fit(lambda px: brand.text(CAPTION, px, (250, 250, 250), weight=500), w - 2 * 60, 48)
    im.alpha_composite(caption, (66, 565 - caption.height // 2))
    out = os.path.join(ROOT, 'docs', 'social_preview.jpg')
    im.convert('RGB').save(out, quality=90)
    print('wrote', out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('screenshot')
    p.add_argument('--x', type=float, default=0.5, help='where across the screenshot the cut lies (0 to 1)')
    a = p.parse_args()
    social_preview(a.screenshot, a.x)
