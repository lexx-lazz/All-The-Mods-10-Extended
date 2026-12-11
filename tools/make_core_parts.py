"""Draw the item textures for the Aeronautic Core's five components.

Each is a 16x16 Unobtainium-Vibranium casing (the alloy ingot's teal into violet) around a
10x10 emblem for what the part does: lift, stability, thrust, guidance, power.

Writes kubejs/assets/atm10e/textures/item/<id>.png into pack/overlay and pack/overrides.
Run from the project root:  .venv\\Scripts\\python tools\\make_core_parts.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTS = [os.path.join(ROOT, "pack", d, "kubejs", "assets", "atm10e", "textures", "item") for d in ("overlay", "overrides")]

EMBLEMS = {
    "levitation_matrix": ({   # a pearlescent levitite crystal
        "O": (110, 60, 110), "L": (255, 245, 252), "P": (236, 176, 220), "D": (176, 112, 178)}, [
        "....OO....",
        "...OLPO...",
        "..OLPPPO..",
        ".OLPPPPPO.",
        "OLPPPPPPDO",
        ".OPPPPPDO.",
        "..OPPPDO..",
        "...OPDO...",
        "....OO....",
        "..........",
    ]),
    "stabilizer_array": ({    # a gyroscope: gold rings round a charged axis
        "O": (70, 54, 24), "Y": (234, 192, 84), "C": (206, 206, 218), "X": (96, 224, 244)}, [
        "...OOOO...",
        ".OOYYYYOO.",
        ".OY....YO.",
        "OY..CC..YO",
        "OY.CXXC.YO",
        "OY.CXXC.YO",
        "OY..CC..YO",
        ".OY....YO.",
        ".OOYYYYOO.",
        "...OOOO...",
    ]),
    "ion_drive": ({           # a thruster nozzle firing an ion plume
        "S": (40, 40, 56), "M": (156, 156, 178), "X": (236, 255, 255), "C": (84, 204, 255), "c": (176, 236, 255)}, [
        "..........",
        "SSS.......",
        "SMMS.cc...",
        "SMMMSCCc..",
        "SMMMMXCCcc",
        "SMMMMXCCcc",
        "SMMMSCCc..",
        "SMMS.cc...",
        "SSS.......",
        "..........",
    ]),
    "flight_computer": ({     # a navigation screen plotting a climb
        "S": (48, 54, 64), "G": (96, 106, 118), "g": (18, 58, 34), "L": (96, 255, 136), "b": (230, 70, 60)}, [
        "SSSSSSSSSS",
        "SGGGGGGGGS",
        "SGgggggLgS",
        "SGggggLggS",
        "SGgggLgggS",
        "SGgLLggggS",
        "SGLggggggS",
        "SGGGGGGGGS",
        "SSSSbbSSSS",
        "..SSSSSS..",
    ]),
    "power_plant": ({         # a burner's flame over an engine block
        "F": (255, 142, 32), "Y": (255, 222, 84), "W": (255, 250, 222), "R": (204, 52, 30),
        "S": (46, 40, 42), "M": (124, 118, 124), "B": (255, 92, 30)}, [
        "....F.....",
        "...FYF....",
        "..FYWYF...",
        "..FYWYFF..",
        ".FFYYYFF..",
        ".FRFFFRF..",
        "SSSSSSSSSS",
        "SMMBMMBMMS",
        "SMMMMMMMMS",
        "SSSSSSSSSS",
    ]),
}
OUTLINE = (20, 16, 30, 255)
INSIDE = (30, 26, 48, 255)
TEAL, VIOLET = (60, 222, 172), (152, 72, 232)


def casing():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            corner = (x in (0, 15)) and (y in (0, 15))
            if corner:
                continue
            edge = x in (0, 15) or y in (0, 15) or ((x in (1, 14)) and (y in (1, 14)))
            ring = x in (1, 14) or y in (1, 14)
            if edge:
                im.putpixel((x, y), OUTLINE)
            elif ring:
                t = (x + y) / 28
                im.putpixel((x, y), tuple(round(a + (b - a) * t) for a, b in zip(TEAL, VIOLET)) + (255,))
            else:
                im.putpixel((x, y), INSIDE)
    return im


def main():
    for name, (pal, rows) in EMBLEMS.items():
        assert len(rows) == 10 and all(len(r) == 10 for r in rows), name
        im = casing()
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    im.putpixel((3 + x, 3 + y), pal[ch] + (255,))
        for out in OUTS:
            os.makedirs(out, exist_ok=True)
            im.save(os.path.join(out, name + ".png"))
        print("texture: atm10e:item/%s" % name)


if __name__ == "__main__":
    main()
