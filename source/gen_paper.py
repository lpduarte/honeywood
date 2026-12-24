#!/usr/bin/env python3
"""Generate the paper textures for the archive into ./assets (run once; PNGs are committed).

  paper_wove.png   commercial paper: faint mottling, a few short fibres
  paper_laid.png   writing paper: close laid lines crossed by wider chain lines
  paper_rough.png  cheap paper: coarser, more fibres
  paper_wavy.png   thin copy paper: no fibre, only the light on a sheet that does not lie flat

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


def png(name, n, v):
    """Write an n x n tile. v: one value per pixel, > 0 a dark mark, < 0 a light one, |v| its alpha.
    Palette PNG (1-127 dark, 128-255 light): a quarter of the data of an RGBA one."""
    px = bytearray(n * n)
    for k, a in enumerate(v):
        q = min(126, int(abs(a) * 85 + .5) * 3)   # steps of 1% alpha: invisible, and half the file
        if q: px[k] = q if a > 0 else 127 + q
    raw = b''.join(b'\0' + bytes(px[j * n:(j + 1) * n]) for j in range(n))
    def ch(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & M32)
    plte = bytes(DARK) * 128 + bytes(LIGHT) * 128
    alpha = bytes([0] + list(range(1, 128)) + list(range(1, 129)))
    (OUT / name).write_bytes(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 3, 0, 0, 0))
                             + ch(b'PLTE', plte) + ch(b'tRNS', alpha) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
    print(name, '%.0f KB' % ((OUT / name).stat().st_size / 1024))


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
    png(name, n, [a * level for a in v])


def wavy(name, seed=21, n=380, level=.585):
    """A height field lit from one side. All soft shapes: 380 px is plenty for the 760 it is shown at."""
    r = rng(seed)
    big, small = noise(r, 4), noise(r, 9)
    def h(i, j):
        x, y = (i % n) / n, (j % n) / n
        return big(x, y) + small(x, y) * .3
    v = []
    for j in range(n):
        for i in range(n):
            a = (h(i + 2.5, j) - h(i - 2.5, j)) * .75 + h(i, j + 2.5) - h(i, j - 2.5) + (r() - .5) * .02
            v.append((a * .75 if a > 0 else a * 1.6) * level)
    png(name, n, v)


if __name__ == '__main__':
    sheet('paper_wove.png', 3, .09, [(48, .07), (14, .05)], fibres=70, length=14, ink=.24)
    sheet('paper_laid.png', 5, .06, [(40, .04), (9, .04)], fibres=50, length=22, ink=.22, laid=.085)
    sheet('paper_rough.png', 13, .13, [(72, .09), (20, .05)], fibres=150, length=11, ink=.34)
    wavy('paper_wavy.png')
