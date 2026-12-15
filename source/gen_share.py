#!/usr/bin/env python3
"""Generate the link-preview image into ./assets/share.png (run once; the PNG is committed).

It is what a chat app shows when someone pastes a link to the archive (the og:image that
build_site.py points at): the calendar's masthead set on a card over the pattern, with the
wax seal stamped on the corner of the title.

The seal is the favicon's — same geometry, colour and distress as gen_assets.py, same seeds
— but its texture is tone, not alpha: the ink is opaque where the mark is and clear
everywhere else, so it covers the title's stroke like a stamp instead of tinting it.

The type is the site's own web fonts, so the card is laid out as HTML and photographed by
a headless Chrome/Chromium (set $CHROME if it is not found). Needs Pillow and a network
connection for the fonts.
"""
import base64, glob, io, math, os, random, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

import gen_assets as ga

OUT = ga.OUT / 'share.png'
W, H = 1200, 630              # the size chat apps expect for a large preview
K = 4                         # gen_assets draws at 128 px; the stamp at 512
S = ga.N * K
CARD = (250, 246, 236)        # the card's paper, #faf6ec


def stamp(inside, seed=7, distress=0.45, speckle=0.06):
    """ga.wax() at S x S with the distress as tone on the card's paper: alpha is the
    shape's coverage alone. Speckle stays on the 128 px grid, as in gen_avatar.py."""
    nf = ga._noise(seed)
    random.seed(seed * 3)
    spk = [[random.random() for _ in range(ga.N)] for _ in range(ga.N)]
    im = Image.new('RGBA', (S, S))
    px = im.load()
    for Y in range(S):
        for X in range(S):
            cov = sum(1 for a in range(3) for b in range(3)
                      if inside((X + (a + .5) / 3) / K, (Y + (b + .5) / 3) / K)) / 9
            if cov == 0:
                continue
            x, y = X / K, Y / K
            t = min(1, 0.92 * ((1 - distress) + distress * nf(x, y) * 1.3))
            if spk[int(y)][int(x)] < speckle:
                t *= 0.45
            px[X, Y] = tuple(round(CARD[i] + (ga.OX[i] - CARD[i]) * t) for i in range(3)) + (round(cov * 255),)
    return im


def seal():
    C, OFF, BUD = ga.C, ga.OFF, ga.BUD
    im = stamp(lambda x, y: ga.RIN <= math.hypot(x - C, y - C) <= ga.ROUT)
    im.alpha_composite(stamp(lambda x, y: ((x - C) ** 2 + (y - C) ** 2 <= BUD * BUD)
                             or ga._dot(x, y, [(C, C - OFF), (C, C + OFF), (C - OFF, C), (C + OFF, C)])))
    return im


def data_uri(png_bytes):
    return 'data:image/png;base64,' + base64.b64encode(png_bytes).decode()


def card_html():
    buf = io.BytesIO()
    seal().save(buf, 'PNG')
    return f"""<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Mea+Culpa&family=EB+Garamond&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden}}
body{{background:#e8e2d4 url({data_uri((ga.OUT / 'pattern.png').read_bytes())}) repeat;background-size:192px 192px;position:relative}}
.card{{position:absolute;left:90px;right:90px;top:80px;bottom:80px;background:#faf6ec;border-radius:10px;
 display:flex;flex-direction:column;align-items:center;justify-content:center}}
.t{{position:relative;font-family:'Mea Culpa',cursive;font-size:120px;line-height:1;color:#5c4f38}}
.t img{{position:absolute;z-index:2;width:100px;height:100px;left:-16px;top:-26px}}
.s{{margin-top:44px;font-family:'EB Garamond',serif;font-size:25px;letter-spacing:5px;text-transform:uppercase;color:#a89a78}}
</style>
<div class="card"><div class="t"><img src="{data_uri(buf.getvalue())}">The Honeywood File</div>
<div class="s">An Adventure in Building &middot; H. B. Creswell &middot; 1929</div></div>"""


def find_chrome():
    cands = [os.environ.get('CHROME', ''),
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
             '/Applications/Chromium.app/Contents/MacOS/Chromium']
    cands += sorted(glob.glob(os.path.expanduser('~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell*')), reverse=True)
    return next((c for c in cands if c and os.path.isfile(c) and os.access(c, os.X_OK)), None)


def main():
    chrome = find_chrome()
    if not chrome:
        sys.exit("No Chrome/Chromium found: set $CHROME to a browser binary.")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / 'share.html'
        page.write_text(card_html(), encoding='utf-8')
        subprocess.run([chrome, '--headless', f'--screenshot={OUT}', f'--window-size={W},{H}',
                        '--hide-scrollbars', '--force-device-scale-factor=1',
                        '--virtual-time-budget=10000', page.as_uri()],
                       check=True, capture_output=True, timeout=120)
    im = Image.open(OUT)
    assert im.size == (W, H), im.size
    print(f"{OUT}: {W}x{H}, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == '__main__':
    main()
