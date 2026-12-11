"""Draw the Extended ATM Star item texture, animated, from ATM10's own ATM Star sprite.

The ATM Star's shape and shading are kept; its colours are remapped from gold into a
gold-magenta-violet ramp (one colour per pack's capstone feel), a cyan gem from the Aeronautic
Core sits at its centre, and four sparkles twinkle around it. Eight frames, stacked vertically
with an .mcmeta beside the png, as Minecraft animates item textures.

Run from the project root:  .venv\\Scripts\\python tools\\make_star_texture.py <atm_star.png>
(atm_star.png comes from the All the Tweaks jar: assets/allthetweaks/textures/item/atm_star.png)
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = [os.path.join(ROOT, "pack", d, "kubejs", "assets", "atm10e", "textures", "item", "extended_atm_star.png")
       for d in ("overlay", "overrides")]

# dark -> light: deep violet, magenta, rose, gold, pale gold, white
RAMP = [(40, 12, 76), (92, 24, 132), (160, 40, 168), (222, 76, 150), (246, 150, 70), (252, 206, 72), (255, 240, 170)]
GEM = {(7, 7): (40, 150, 190), (8, 7): (120, 220, 245), (7, 8): (24, 98, 140), (8, 8): (40, 150, 190)}
SPARKS = [(1, 2), (14, 1), (14, 13), (2, 14)]
FRAMES = 8


def ramp(t):
    t = max(0.0, min(1.0, t)) * (len(RAMP) - 1)
    i = min(int(t), len(RAMP) - 2)
    f = t - i
    return tuple(round(a + (b - a) * f) for a, b in zip(RAMP[i], RAMP[i + 1]))


def frame(base, n):
    img = Image.new("RGBA", base.size, (0, 0, 0, 0))
    px, out = base.load(), img.load()
    lum = [(0.299 * r + 0.587 * g + 0.114 * b) / 255 for (r, g, b, a) in base.get_flattened_data() if a]
    lo, hi = min(lum), max(lum)
    shift = 0.06 * (1 - abs(n - FRAMES / 2) / (FRAMES / 2))       # a slow brighten and fade
    for y in range(base.height):
        for x in range(base.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            t = ((0.299 * r + 0.587 * g + 0.114 * b) / 255 - lo) / ((hi - lo) or 1)
            out[x, y] = ramp(t ** 2.2 + shift) + (a,)     # most of the star is bright: pull it down the ramp
    for (x, y), c in GEM.items():
        if out[x, y][3]:
            out[x, y] = c + (255,)
    s = SPARKS[(n // 2) % len(SPARKS)] if n % 2 == 0 else None    # one sparkle every other frame, round the corners
    if s:
        x, y = s
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            X, Y = x + dx, y + dy
            if 0 <= X < 16 and 0 <= Y < 16 and not out[X, Y][3]:
                out[X, Y] = (255, 255, 236, 255) if (dx, dy) == (0, 0) else (250, 186, 64, 200)
    return img


def main():
    base = Image.open(sys.argv[1]).convert("RGBA")
    base = base.crop((0, 0, base.width, base.width))
    strip = Image.new("RGBA", (16, 16 * FRAMES), (0, 0, 0, 0))
    for n in range(FRAMES):
        strip.alpha_composite(frame(base, n), (0, 16 * n))
    meta = {"animation": {"frametime": 4, "interpolate": False}}
    for p in OUT:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        strip.save(p, optimize=True)
        with open(p + ".mcmeta", "w", encoding="utf-8", newline="\n") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    print("texture: extended_atm_star.png (16x%d, %d frames) -> pack/overlay, pack/overrides" % (16 * FRAMES, FRAMES))


if __name__ == "__main__":
    main()
