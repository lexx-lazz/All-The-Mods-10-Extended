"""Draw ATM10E's square icons from the quest-book logo (run tools/make_logo.py first).

- ATM10E-icon.png (512x512): the picture friends pick as the CurseForge profile image.
  CurseForge keeps profile images in its own app folder, so a pack can only ship the file.
- server-icon.png (64x64): the icon Minecraft shows for the server in the server list.

Both go to the root of pack/overlay and pack/overrides, so they land in the profile folder and
in the server pack. Run from the project root:  .venv\\Scripts\\python tools\\make_icon.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "pack", "overlay", "kubejs", "assets", "atm10e", "textures", "logo.png")
BG_TOP, BG_BOTTOM = (58, 36, 92), (24, 16, 40)    # deep purple, darker at the bottom
EDGE = (153, 59, 12)                               # the logo's brown, as a thin border


def background(size, radius, border):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)) + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    img.paste(grad, (0, 0), mask)
    if border:
        ImageDraw.Draw(img).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius,
                                              outline=EDGE + (255,), width=border)
    return img


def icon(size, pad, radius, border):
    logo = Image.open(LOGO).convert("RGBA")
    box = size - pad * 2
    k = min(box / logo.width, box / logo.height)
    logo = logo.resize((round(logo.width * k), round(logo.height * k)), Image.LANCZOS)
    img = background(size, radius, border)
    img.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2))
    return img


def main():
    big = icon(512, 34, 72, 8)
    # the server list shows 64x64: draw big, then shrink, so the letters stay smooth
    small = icon(256, 10, 0, 0).resize((64, 64), Image.LANCZOS)
    for d in ("overlay", "overrides"):
        base = os.path.join(ROOT, "pack", d)
        big.save(os.path.join(base, "ATM10E-icon.png"), optimize=True)
        small.save(os.path.join(base, "server-icon.png"), optimize=True)
    print("icons: ATM10E-icon.png 512x512, server-icon.png 64x64 -> pack/overlay, pack/overrides")


if __name__ == "__main__":
    main()
