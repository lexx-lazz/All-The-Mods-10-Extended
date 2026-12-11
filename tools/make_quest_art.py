"""Draw ATM10E's quest-book art in ATM10's own chapter-title style.

ATM10 heads its main chapters with a white block-letter "CHAPTER N" and a coloured, slanted,
striped name ("ATM STAR", "CREATIVE"). Its images only hold the letters it needed, so this
draws the same kind of lettering from a small block font, plus the Extended ATM Star's
recipe card from the real item textures.

Writes kubejs/assets/atm10e/textures/questpics/*.png into pack/overlay and pack/overrides.
Run from the project root, with the item textures pulled from the mod jars into one folder
(atm_star.png, patrick_star.png, shiny_pika_star.png, master_ball.png,
unobtainium_vibranium_alloy_ingot.png; the Aeronautic Core and Extended Star
textures are ATM10E's own):

    .venv\\Scripts\\python tools\\make_quest_art.py <texture folder>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTS = [os.path.join(ROOT, "pack", d, "kubejs", "assets", "atm10e", "textures", "questpics")
        for d in ("overlay", "overrides")]
OWN = os.path.join(ROOT, "pack", "overlay", "kubejs", "assets", "atm10e", "textures", "item")
FONT = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "bahnschrift.ttf")

# 5x6 block glyphs, square corners, as ATM10's chapter titles draw them
GLYPHS = {
    "A": ["#####", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": ["#####", "#....", "#....", "#....", "#....", "#####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", "###"],
    "K": ["#...#", "#..#.", "###..", "#..#.", "#...#", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": ["#####", "#...#", "#...#", "#...#", "#...#", "#####"],
    "P": ["#####", "#...#", "#####", "#....", "#....", "#...."],
    "R": ["#####", "#...#", "#####", "#..#.", "#...#", "#...#"],
    "S": ["#####", "#....", "#####", "....#", "....#", "#####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#####"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", ".#.#.", "#...#"],
    "4": ["#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "#####", "....#", "....#", "#####"],
    "6": ["#####", "#....", "#####", "#...#", "#...#", "#####"],
    "7": ["#####", "....#", "....#", "....#", "....#", "....#"],
}
UNIT = 12          # pixels per glyph cell
OUTLINE = 3        # black outline, pixels
WHITE = (233, 233, 233)
GOLD = [(255, 232, 64), (250, 196, 36)]            # stripes, like ATM10's "ATM STAR"
STAR = [(232, 120, 220), (176, 62, 196)]           # the Extended Star's magenta-violet
GOLD_STAR = [(255, 214, 72), (196, 64, 200)]       # gold into violet, top to bottom
SKY = [(110, 236, 206), (150, 82, 232)]            # the Unobtainium-Vibranium alloy: teal into violet


GAP = 7            # pixels between letters (ATM10's are set tight)
SPACE = 26         # pixels for a space


def text_mask(text):
    glyphs = []
    for ch in text:
        if ch == " ":
            glyphs.append(None)
            continue
        g = GLYPHS[ch]
        m = Image.new("L", (len(g[0]), 6), 0)
        for y, row in enumerate(g):
            for i, c in enumerate(row):
                if c == "#":
                    m.putpixel((i, y), 255)
        glyphs.append(m.resize((m.width * UNIT, m.height * UNIT), Image.NEAREST))
    w = sum(SPACE if g is None else g.width for g in glyphs) + GAP * (len(glyphs) - 1)
    out = Image.new("L", (w, 6 * UNIT), 0)
    x = 0
    for g in glyphs:
        if g is None:
            x += SPACE + GAP
            continue
        out.paste(g, (x, 0))
        x += g.width + GAP
    return out


def title(text, colours=None, italic=False):
    """White block letters (colours=None) or a two-colour striped fill, black outline, soft shadow."""
    mask = text_mask(text)
    pad = 16
    mask = mask.crop((-pad, -pad, mask.width + pad, mask.height + pad))
    if italic:   # lean right, like ATM10's coloured names
        k = 0.22
        mask = mask.transform((mask.width + int(mask.height * k), mask.height), Image.AFFINE,
                              (1, k, -mask.height * k, 0, 1, 0), resample=Image.BICUBIC)
    if colours is None:
        fill = Image.new("RGBA", mask.size, WHITE + (255,))
    else:
        fill = Image.new("RGBA", mask.size)
        d = ImageDraw.Draw(fill)
        top, bottom = colours
        for y in range(mask.height):   # vertical blend, then diagonal stripes on top
            t = y / max(1, mask.height - 1)
            d.line([(0, y), (mask.width, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
        stripes = Image.new("L", mask.size, 0)
        sd = ImageDraw.Draw(stripes)
        for x in range(-mask.height, mask.width, 14):
            sd.line([(x, mask.height), (x + mask.height, 0)], fill=46, width=5)
        fill = Image.composite(Image.new("RGBA", mask.size, (255, 255, 255, 255)), fill, stripes)
    edge = mask.filter(ImageFilter.MaxFilter(OUTLINE * 2 + 1))
    shadow = edge.filter(ImageFilter.GaussianBlur(3)).point(lambda v: v * 0.55)
    out = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", mask.size, (0, 0, 0, 255)), (0, 5), shadow)
    out.paste(Image.new("RGBA", mask.size, (4, 0, 5, 255)), (0, 0), edge)
    out.paste(fill, (0, 0), mask)
    return out.crop(out.getbbox())


def icon(path, scale):
    im = Image.open(path).convert("RGBA")
    im = im.crop((0, 0, im.width, im.width))   # first frame of an animated strip
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def recipe_card(header, parts, result, result_name, gap=100):
    """parts: (texture path, name, sub-label); result: texture path. Icons + "+" -> result."""
    H = 300
    big = ImageFont.truetype(FONT, 34)
    small = ImageFont.truetype(FONT, 24)
    tiny = ImageFont.truetype(FONT, 20)
    plus = ImageFont.truetype(FONT, 64)
    icons = [icon(p, 6) for p, _, _ in parts]
    res = icon(result, 9)
    W = 80 + sum(i.width for i in icons) + gap * (len(icons) - 1) + 30 + 100 + res.width + 60
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=26, fill=(22, 14, 38, 235), outline=(153, 59, 12, 255), width=6)
    d.text((W // 2, 34), header, font=big, fill=(252, 206, 72), anchor="mm")
    x, cy = 80, 150
    for i, (ic, (_, name, sub)) in enumerate(zip(icons, parts)):
        card.alpha_composite(ic, (x, cy - ic.height // 2))
        d.text((x + ic.width // 2, cy + 70), name, font=small, fill=(240, 240, 240), anchor="mm")
        d.text((x + ic.width // 2, cy + 98), sub, font=tiny, fill=(170, 160, 190), anchor="mm")
        x += ic.width
        if i < len(icons) - 1:
            d.text((x + gap // 2, cy), "+", font=plus, fill=(252, 206, 72), anchor="mm")
            x += gap
    ax = x + 30
    d.polygon([(ax, cy - 10), (ax + 44, cy - 10), (ax + 44, cy - 26), (ax + 76, cy), (ax + 44, cy + 26),
               (ax + 44, cy + 10), (ax, cy + 10)], fill=(252, 206, 72))
    rx = ax + 100
    m = 70                                    # room for the blur, so the glow fades out round
    glow = Image.new("L", (res.width + 2 * m, res.height + 2 * m), 0)
    ImageDraw.Draw(glow).ellipse([m - 20, m - 20, m + res.width + 20, m + res.height + 20], fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    card.paste(Image.new("RGBA", glow.size, (232, 120, 220, 255)), (rx - m, cy - res.height // 2 - m), glow)
    card.alpha_composite(res, (rx, cy - res.height // 2))
    d.text((rx + res.width // 2, cy + 98), result_name, font=small, fill=(252, 206, 72), anchor="mm")
    return card


def main():
    tex = sys.argv[1]
    star_parts = [(os.path.join(tex, "atm_star.png"), "ATM Star", "All the Mods 10"),
                  (os.path.join(tex, "patrick_star.png"), "Patrick Star", "All the Mods 10"),
                  (os.path.join(tex, "shiny_pika_star.png"), "Shiny Pika Star", "All the Mons"),
                  (os.path.join(OWN, "aeronautic_core.png"), "Aeronautic Core", "Aeronautics"),
                  (os.path.join(tex, "master_ball.png"), "Master Ball", "All the Mons")]
    core_parts = [(os.path.join(OWN, n + ".png"), name, what) for n, name, what in (
        ("levitation_matrix", "Levitation Matrix", "lift"), ("stabilizer_array", "Gyro Stabilizer", "stability"),
        ("ion_drive", "Ion Drive", "thrust"), ("flight_computer", "Flight Computer", "guidance"),
        ("power_plant", "Power Plant", "power"))]
    art = {
        "chapter_4.png": title("CHAPTER 4"),
        "chapter_5.png": title("CHAPTER 5"),
        "chapter_6.png": title("CHAPTER 6"),
        "chapter_7.png": title("CHAPTER 7"),
        "pika_star_title.png": title("PIKA STAR", GOLD, italic=True),
        "aeronautic_core_title.png": title("AERONAUTIC CORE", SKY, italic=True),
        "extended_star_title.png": title("EXTENDED STAR", GOLD_STAR, italic=True),
        "extended_star_recipe.png": recipe_card("Star Altar  ·  2,048 EU/t  ·  30 seconds", star_parts,
                                                os.path.join(OWN, "extended_atm_star.png"), "Extended ATM Star"),
        "aeronautic_core_recipe.png": recipe_card("Mechanical Crafter  ·  5 x 5  ·  with 4 Smart Propellers", core_parts + [
            (os.path.join(tex, "unobtainium_vibranium_alloy_ingot.png"), "4 Unob-Vib Alloy", "the frame")],
            os.path.join(OWN, "aeronautic_core.png"), "Aeronautic Core", gap=110),
    }
    for out in OUTS:
        os.makedirs(out, exist_ok=True)
        for name, im in art.items():
            im.save(os.path.join(out, name), optimize=True)
    for name, im in art.items():
        print("art: %-28s %dx%d" % (name, im.width, im.height))


if __name__ == "__main__":
    main()
