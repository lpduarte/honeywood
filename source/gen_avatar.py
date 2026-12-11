#!/usr/bin/env python3
"""Generate the sender's avatar into ./assets/avatar.gif (run once; the GIF is committed).

The avatar is the profile picture of the Google account behind the sending address
(HONEYWOOD_FROM), which is what Gmail shows next to "The Honeywood File". It is uploaded
there by hand; nothing in the send or the site reads this file.

It is the favicon's wax seal — same geometry, colour and distress as gen_assets.py, same
seeds — sampled 4x finer (512 px) on the email's paper colour. The ring stays still; the
five dots turn a quarter, with a slight overshoot, like the hands of an old clock.

One quarter-turn per loop: the dots are four-fold symmetric, so only the wax texture jumps
when the GIF restarts, and at avatar size that is not visible.

Needs Pillow (not a dependency of anything else here): pip install pillow
"""
import math, random
from pathlib import Path
from PIL import Image

import gen_assets as ga

OUT = ga.OUT / 'avatar.gif'
K = 4                    # gen_assets draws at 128 px; the avatar at 512
S = ga.N * K
CANVAS = 512
SEAL = 372               # seal diameter inside the canvas: leaves room for the circular crop
PAPER = (232, 226, 212)  # render_email.PAPER, #e8e2d4

FRAME_MS = 40
MOVE_FRAMES = 17         # ~0.68 s of movement
REST_MS = 1600
COLOURS = 16             # wax + paper and the tones between; 8 flattens the texture


def wax_layer(inside, seed=7, distress=0.45, speckle=0.06):
    """ga.wax() at S x S, returned as an RGBA image. Speckle stays on the 128 px grid so the
    mark is the favicon's, not a finer-grained cousin."""
    nf = ga._noise(seed)
    random.seed(seed * 3)
    spk = [[random.random() for _ in range(ga.N)] for _ in range(ga.N)]
    im = Image.new('RGBA', (S, S))
    px = im.load()
    for Y in range(S):
        for X in range(S):
            cov = sum(1 for a in range(3) for b in range(3)
                      if inside((X + (a + .5) / 3) / K, (Y + (b + .5) / 3) / K)) / 9
            al = cov * 0.92
            if al > 0:
                x, y = X / K, Y / K
                al *= (1 - distress) + distress * nf(x, y) * 1.3
                if spk[int(y)][int(x)] < speckle:
                    al = 0
            px[X, Y] = (*ga.OX, max(0, min(255, round(al * 255))))
    return im


def tick(t, zeta=0.6, omega=17.0):
    """Step response of an under-damped spring: 0 -> 1 with ~10% overshoot (about 8 degrees)."""
    wd = omega * math.sqrt(1 - zeta * zeta)
    return 1 - math.exp(-zeta * omega * t) * (math.cos(wd * t) + zeta * omega / wd * math.sin(wd * t))


def main():
    C, OFF, BUD = ga.C, ga.OFF, ga.BUD
    ring = wax_layer(lambda x, y: ga.RIN <= math.hypot(x - C, y - C) <= ga.ROUT)
    dots = wax_layer(lambda x, y: ((x - C) ** 2 + (y - C) ** 2 <= BUD * BUD)
                     or ga._dot(x, y, [(C, C - OFF), (C, C + OFF), (C - OFF, C), (C + OFF, C)]))

    def frame(angle):
        """The seal with the dots turned `angle` degrees clockwise."""
        seal = ring.copy()
        seal.alpha_composite(dots.rotate(-angle, resample=Image.BICUBIC))
        seal = seal.resize((SEAL, SEAL), Image.LANCZOS)
        im = Image.new('RGBA', (CANVAS, CANVAS), (*PAPER, 255))
        o = (CANVAS - SEAL) // 2
        im.alpha_composite(seal, (o, o))
        return im.convert('RGB')

    frames = [frame(90 * tick(i * FRAME_MS / 1000)) for i in range(1, MOVE_FRAMES)] + [frame(90)]
    durations = [FRAME_MS] * (MOVE_FRAMES - 1) + [REST_MS]
    # One palette for every frame, no dithering: dither noise would shimmer between frames.
    palette = frames[-1].quantize(colors=COLOURS, dither=Image.Dither.NONE)
    gif = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    gif[0].save(OUT, save_all=True, append_images=gif[1:], duration=durations,
                loop=0, optimize=True, disposal=1)
    print(f"{OUT}: {len(gif)} frames, {sum(durations) / 1000:.2f} s loop, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == '__main__':
    main()
