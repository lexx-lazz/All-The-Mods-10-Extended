"""Draw the Poke Ward and Mob Ward block textures from Torchmaster's Mega Torch.

The Mega Torch is a 4-pixel column (x 6..9) on a 16x16 sheet: flame rows 0-2, a dark
neck at row 3, wood body, gold bands at rows 6 and 13. Each ward keeps that shape and
the Mega Torch's left-to-right shading, recoloured, with its own icon band.

Usage:  python tools/make_ward_textures.py <folder holding megatorch.png and megatorch_top.png>
Writes  kubejs/assets/atm10e/textures/block/{poke,mob}_ward{,_top}.png in pack/overlay and pack/overrides.
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = [os.path.join(ROOT, "pack", side, "kubejs", "assets", "atm10e", "textures", "block")
       for side in ("overlay", "overrides")]
COLS = range(6, 10)

BLACK = (34, 30, 34)
WHITE = (236, 236, 228)


def shade(src):
    """Per-column brightness of the Mega Torch's wood, 1.0 at the lit edge."""
    row = [src.getpixel((x, 9))[:3] for x in COLS]
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in row]
    top = max(lum)
    return [0.55 + 0.45 * (v / top) for v in lum]


def tone(rgb, f):
    return tuple(max(0, min(255, int(c * f))) for c in rgb) + (255,)


def flame_rows(src, colours):
    """Recolour the flame rows 0-2, keeping the Mega Torch's per-pixel brightness."""
    out = {}
    for y in range(3):
        for x in COLS:
            r, g, b, a = src.getpixel((x, y))
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            out[(x, y)] = tone(colours[y], 0.7 + 0.45 * lum)
    return out


def draw(src, top_src, body, flame, icon, band, name):
    f = shade(src)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), c in flame_rows(src, flame).items():
        im.putpixel((x, y), c)
    for i, x in enumerate(COLS):
        im.putpixel((x, 3), tone(BLACK, 0.9 + 0.2 * f[i]))
        for y in range(4, 16):
            colour = body(y)
            if y in band:
                colour = band[y]
            im.putpixel((x, y), tone(colour, f[i]))
        for y, row in icon.items():
            im.putpixel((x, y), tone(row[i], 0.85 + 0.15 * f[i]))
    top = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(6, 10):
        for i, x in enumerate(COLS):
            r, g, b, a = top_src.getpixel((x, y))
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            top.putpixel((x, y), tone(flame[min(2, y - 6)], 0.7 + 0.4 * lum))
    for d in OUT:
        os.makedirs(d, exist_ok=True)
        im.save(os.path.join(d, name + ".png"))
        top.save(os.path.join(d, name + "_top.png"))


def main(folder):
    src = Image.open(os.path.join(folder, "megatorch.png")).convert("RGBA")
    top_src = Image.open(os.path.join(folder, "megatorch_top.png")).convert("RGBA")

    # Poke Ward: pale blue flame over a Poke Ball split down the column.
    red, white = (214, 40, 40), WHITE
    draw(src, top_src,
         body=lambda y: red if y < 9 else white,
         flame=[(190, 235, 255), (140, 205, 255), (235, 250, 255)],
         icon={9: [BLACK] * 4,
               10: [BLACK, WHITE, WHITE, BLACK],
               11: [BLACK] * 4},
         band={},
         name="poke_ward")

    # Mob Ward: green flame, mossy body, hay bands and a cowhide icon band.
    moss, hay, hay_dark = (96, 128, 58), (226, 196, 84), (176, 140, 50)
    draw(src, top_src,
         body=lambda y: moss,
         flame=[(170, 240, 110), (110, 210, 70), (220, 255, 170)],
         icon={8: [WHITE, BLACK, WHITE, WHITE],
               9: [BLACK, WHITE, WHITE, BLACK],
               10: [WHITE, WHITE, BLACK, WHITE]},
         band={6: hay, 7: hay_dark, 13: hay, 14: hay_dark},
         name="mob_ward")
    print("wrote poke_ward, mob_ward (+ _top) to", len(OUT), "folders")


if __name__ == "__main__":
    main(sys.argv[1])
