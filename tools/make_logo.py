"""Draw the ATM10E quest-book logo: ATM10's logo with "EXTENDED" added in the same style.

ATM10's logo is two colours: yellow faces with a thin brown outline and a brown extrusion
falling down and to the left, each letter tipped at its own small angle. This keeps that
logo as it is and sets "EXTENDED" beneath it the same way.

Run from the project root:  .venv\\Scripts\\python tools\\make_logo.py
Needs Pillow and Gill Sans Ultra Bold (C:\\Windows\\Fonts\\GILSANUB.TTF, ships with Office).
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "pack", "overrides", "kubejs", "assets", "atm", "textures", "logo.png")
OUTS = [os.path.join(ROOT, "pack", d, "kubejs", "assets", "atm10e", "textures", "logo.png")
        for d in ("overlay", "overrides")]
FONT = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "GILSANUB.TTF")

YELLOW = (245, 230, 14, 255)
BROWN = (153, 59, 12, 255)

WORD = "EXTENDED"
SIZE = 118             # font size of "EXTENDED"
SQUEEZE = 0.74         # letter width scale: ATM's letters are tall and narrow
TILT = [-7, 5, -4, 6, -5, 4, -6, 5]      # degrees per letter, like ATM's hand-set look
LIFT = [4, -3, 2, -4, 3, -2, 4, -3]      # pixels up/down per letter
DEPTH = 18             # extrusion steps
STEP = (-0.85, 0.65)   # extrusion direction per step: down and to the left
OUTLINE = 3            # outline thickness in pixels
GAP = -16              # space between letters (negative: they overlap a little, as ATM's do)


def letter(ch, font, angle):
    """One letter: brown extrusion and outline under a yellow face, on its own tile."""
    pad = 60
    l, t, r, b = font.getbbox(ch)
    w, h = r - l + pad * 2, b - t + pad * 2
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((pad - l, pad - t), ch, font=font, fill=255)
    w = round(w * SQUEEZE)
    mask = mask.resize((w, h), Image.LANCZOS)
    mask = mask.rotate(angle, resample=Image.BICUBIC, expand=False)
    edge = mask.filter(ImageFilter.MaxFilter(OUTLINE * 2 + 1))

    tile = Image.new("RGBA", (w + DEPTH * 2, h + DEPTH * 2), (0, 0, 0, 0))
    ox, oy = DEPTH, DEPTH
    brown = Image.new("RGBA", edge.size, BROWN)
    for i in range(DEPTH, 0, -1):
        dx, dy = round(STEP[0] * i), round(STEP[1] * i)
        tile.paste(brown, (ox + dx, oy + dy), edge)
    tile.paste(brown, (ox, oy), edge)
    tile.paste(Image.new("RGBA", mask.size, YELLOW), (ox, oy), mask)
    return tile.crop(tile.getbbox())


def word_image():
    font = ImageFont.truetype(FONT, SIZE)
    tiles = [letter(ch, font, a) for ch, a in zip(WORD, TILT)]
    width = sum(t.width for t in tiles) + GAP * (len(tiles) - 1)
    height = max(t.height for t in tiles) + max(abs(v) for v in LIFT) * 2
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    x = 0
    for t, lift in zip(tiles, LIFT):
        y = (height - t.height) // 2 + lift
        img.alpha_composite(t, (x, y))
        x += t.width + GAP
    return img


def main():
    base = Image.open(SRC).convert("RGBA")
    base = base.crop(base.getbbox())
    word = word_image().rotate(4, resample=Image.BICUBIC, expand=True)  # same lean as "MODS"
    word = word.crop(word.getbbox())
    if word.width > base.width + 30:
        k = (base.width + 30) / word.width
        word = word.resize((round(word.width * k), round(word.height * k)), Image.LANCZOS)

    margin = 12
    w = max(base.width, word.width) + margin * 2
    h = base.height + word.height - 22 + margin * 2      # tuck "EXTENDED" just under "MODS"
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(base, ((w - base.width) // 2, margin))
    out.alpha_composite(word, ((w - word.width) // 2 + 10, margin + base.height - 22))
    for p in OUTS:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        out.save(p, optimize=True)
    print("logo: %dx%d -> %s" % (w, h, ", ".join(os.path.relpath(p, ROOT) for p in OUTS)))


if __name__ == "__main__":
    main()
