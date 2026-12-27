#!/usr/bin/env python3
"""Generate the paper textures into ./assets (run once; PNGs are committed).

For the archive:

  paper_wove.png   commercial paper: faint mottling, a few short fibres
  paper_laid.png   writing paper: close laid lines crossed by wider chain lines
  paper_rough.png  cheap paper: coarser, more fibres
  paper_wavy.png   thin copy paper: no fibre, only the light on a sheet that does not lie flat

For the email, which cannot do as much (see render_email.py), a plainer set, almost without
light marks: some clients darken the paper but not the image, and light would then glare.
  mail_{wove,laid,rough,wavy}.png          the same four papers
  mail32_crease_h.png, mail32_crease_v.png one crease, across and down
  mail32_shade.png, _l, _r                 the shadow under a letter, and its two soft ends
Sent emails load these from the archive's address: never rename or delete one.

The creases and shadows are RGBA ("32"), not palette. Gmail serves images through a proxy that
cuts a palette PNG down to a handful of tones (a fold came out with 7, a shadow with 4), which
turns a soft gradient into flat steps; an RGBA image arrives untouched. The papers stay palette:
they are large, and lose little. mail_fold_{h,v}.png and mail_shade{,_l,_r}.png are the palette
originals: the email of 27 Dec 2026 still loads them, so they stay, but nothing draws them now.

Seamless transparent tiles holding dark and light marks only, so one tile sits on any paper
colour in either theme. Colours, and who writes on what, live in paper.py. Standard library only.
"""
import math, struct, zlib
from pathlib import Path

OUT = Path(__file__).parent.parent / 'assets'
DARK, LIGHT = (78, 58, 24), (255, 255, 250)
M32 = 0xffffffff


def rng(a):
    """mulberry32: a tiny seeded generator, so a tile comes out the same on every machine."""
    def r():
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = ((a ^ (a >> 15)) * (1 | a)) & M32
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M32)) & M32) ^ t
        return (t ^ (t >> 14)) / 4294967296
    return r


def noise(r, n):
    """Smooth value noise with n cells per tile, wrapping at the edges. Takes x, y in 0-1."""
    g = [r() * 2 - 1 for _ in range(n * n)]
    def f(x, y):
        x *= n; y *= n
        i, j = int(x), int(y)
        u, v = x - i, y - j
        u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
        i0, i1, j0, j1 = i % n, (i + 1) % n, (j % n) * n, ((j + 1) % n) * n
        return (g[j0 + i0] * (1 - u) + g[j0 + i1] * u) * (1 - v) + (g[j1 + i0] * (1 - u) + g[j1 + i1] * u) * v
    return f


def png(name, w, h, v, light=LIGHT, levels=85):
    """Write a w x h image. v: one value per pixel, > 0 a dark mark, < 0 a light one, |v| its alpha,
    rounded to `levels` steps (few steps make a small file, and cannot be seen at these strengths).
    Palette PNG (1-127 dark, 128-255 light): a quarter of the data of an RGBA one."""
    px = bytearray(w * h)
    for k, a in enumerate(v):
        q = min(127, int(int(abs(a) * levels + .5) / levels * 255 + .5))
        if q: px[k] = q if a > 0 else 127 + q
    raw = b''.join(b'\0' + bytes(px[j * w:(j + 1) * w]) for j in range(h))
    def ch(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & M32)
    plte = bytes(DARK) * 128 + bytes(light) * 128
    alpha = bytes([0] + list(range(1, 128)) + list(range(1, 129)))
    (OUT / name).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0))
                             + ch(b'PLTE', plte) + ch(b'tRNS', alpha) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
    print(name, '%.1f KB' % ((OUT / name).stat().st_size / 1024))


def rgba(name, w, h, v, light=LIGHT):
    """The same as png(), written as RGBA and at full strength resolution: for the email's small
    gradients, which do not survive Gmail's handling of a palette (see the note at the top)."""
    px = b''.join(bytes((DARK if a >= 0 else light) + (min(255, int(abs(a) * 255 + .5)),)) for a in v)
    raw = b''.join(b'\0' + px[j * w * 4:(j + 1) * w * 4] for j in range(h))
    def ch(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & M32)
    (OUT / name).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                             + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
    print(name, '%d B' % (OUT / name).stat().st_size)


def sheet(name, seed, grain, octaves, fibres, length, ink, laid=0, n=576, level=.54):
    """A paper seen flat. Shown at 288 px, so 576 is sharp on a retina screen."""
    r = rng(seed)
    octs = [(noise(r, cells), amp) for cells, amp in octaves]
    v = []
    for j in range(n):
        line = -math.cos(j / 6 * 2 * math.pi) * laid
        for i in range(n):
            a = -(r() * 2 - 1) * grain + line
            for f, amp in octs: a -= f(i / n, j / n) * amp
            if laid:
                d = min(i % 144, 144 - i % 144)
                a += math.exp(-d * d / 5) * laid * 1.1
            v.append(a if a > 0 else a * 1.5)
    for _ in range(fibres):   # short curved strokes, about as many light as dark
        ang, l, px, py = r() * 7, 8 + r() * length, r() * n, r() * n
        bend, w, dark = (r() - .5) * l * .7, .6 + r() * .9, r() < .62
        a = ink * (.4 + r() * .6) if dark else -ink * (.6 + r() * .8)
        ca, sa = math.cos(ang), math.sin(ang)
        c, e = (ca * l / 2 - sa * bend, sa * l / 2 + ca * bend), (ca * l, sa * l)
        hit = {}
        for s in range(int(l * 3) + 1):
            t = s / (l * 3)
            x = px + 2 * (1 - t) * t * c[0] + t * t * e[0]
            y = py + 2 * (1 - t) * t * c[1] + t * t * e[1]
            for jj in range(int(y) - 1, int(y) + 3):
                for ii in range(int(x) - 1, int(x) + 3):
                    cover = min(1, max(0, w / 2 + .5 - math.hypot(ii + .5 - x, jj + .5 - y)))
                    k = (jj % n) * n + ii % n
                    if cover > hit.get(k, 0): hit[k] = cover
        for k, cover in hit.items():
            v[k] = v[k] * (1 - abs(a) * cover) + a * cover
    png(name, n, n, [a * level for a in v])


def _swell(r, n):
    """The slope of a gently cockled sheet at pixel i, j."""
    big, small = noise(r, 4), noise(r, 9)
    def h(i, j):
        x, y = (i % n) / n, (j % n) / n
        return big(x, y) + small(x, y) * .3
    return lambda i, j: (h(i + 2.5, j) - h(i - 2.5, j)) * .75 + h(i, j + 2.5) - h(i, j - 2.5)


def wavy(name, seed=21, n=380, level=.585):
    """A height field lit from one side. All soft shapes: 380 px is plenty for the 760 it is shown at."""
    r = rng(seed)
    slope = _swell(r, n)
    v = []
    for j in range(n):
        for i in range(n):
            a = slope(i, j) + (r() - .5) * .02
            v.append((a * .75 if a > 0 else a * 1.6) * level)
    png(name, n, n, v)


# ---- the email's set ----
def mail(name, w, h, f, levels=255, write=png):
    """An email image from f(i, j). Light marks are capped hard (see the note at the top)."""
    v = [f(i, j) for j in range(h) for i in range(w)]
    v = [min(a, .5) if a > 0 else max(a, -.16) for a in v]
    if write is png: png(name, w, h, v, light=(255, 248, 232), levels=levels)
    else: write(name, w, h, v, light=(255, 248, 232))


def mail_sheet(name, seed, grain, octaves, k, laid=0, n=288):
    r = rng(seed)
    octs = [(noise(r, cells), amp) for cells, amp in octaves]
    def f(i, j):
        a = (r() * 2 - 1) * grain + sum(g(i / n, j / n) * amp for g, amp in octs)
        if laid:
            d = min(i % 72, 72 - i % 72)
            a += (1 if j % 3 == 0 else -.4) * laid + math.exp(-d * d / 1.4) * laid * 1.1
        return (a + .02) * k
    mail(name, n, n, f, levels=40)


def crease(p):
    """Across a fold, p pixels from it: shade gathering, a dark line, a trace of light.
    The shade does the work, ending hard at the line; the light is kept low for dark themes."""
    t = p - 60
    if t < -62 or t > 54: return 0
    if t < 0: return .11 * (1 + t / 62) if t < -1 else .22
    return -.10 if t < 1 else -.055 if t < 4 else -.036 * (1 - (t - 4) / 50)


def shade(j, d=8):
    """The shadow j pixels below a letter, d pixels in from its end."""
    u = min(1, d / 8)
    return .13 * (1 - j / 8) ** 1.8 * u * u * (3 - 2 * u)


def mail_set():
    mail_sheet('mail_wove.png', 3, .05, [(48, .03), (14, .022)], k=.6)
    mail_sheet('mail_laid.png', 5, .03, [(40, .03), (9, .04)], k=.55, laid=.075)
    mail_sheet('mail_rough.png', 13, .085, [(72, .045), (20, .025)], k=.6)
    slope = _swell(rng(21), 380)
    mail('mail_wavy.png', 380, 380, lambda i, j: slope(i, j) * .435)
    mail('mail32_crease_h.png', 4, 120, lambda i, j: crease(j), write=rgba)
    mail('mail32_crease_v.png', 120, 4, lambda i, j: crease(i), write=rgba)
    mail('mail32_shade.png', 4, 8, lambda i, j: shade(j), write=rgba)
    mail('mail32_shade_l.png', 16, 8, lambda i, j: shade(j, i + .5), write=rgba)
    mail('mail32_shade_r.png', 16, 8, lambda i, j: shade(j, 15.5 - i), write=rgba)


if __name__ == '__main__':
    mail_set()
    sheet('paper_wove.png', 3, .09, [(48, .07), (14, .05)], fibres=70, length=14, ink=.24)
    sheet('paper_laid.png', 5, .06, [(40, .04), (9, .04)], fibres=50, length=22, ink=.22, laid=.085)
    sheet('paper_rough.png', 13, .13, [(72, .09), (20, .05)], fibres=150, length=11, ink=.34)
    wavy('paper_wavy.png')
