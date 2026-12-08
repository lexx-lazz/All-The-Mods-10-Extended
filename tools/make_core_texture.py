"""Draw the 16x16 Aeronautic Core item texture (standard library only).

A riveted brass ring holding a glowing levitite-blue core, with four propeller blades
at the diagonals. Run from the project root:  .venv\\Scripts\\python tools\\make_core_texture.py
"""
import os
import struct
import zlib

OUT = os.path.join("pack", "overlay", "kubejs", "assets", "atm10e", "textures", "item", "aeronautic_core.png")

C = {
    ".": (0, 0, 0, 0),
    "k": (38, 30, 24, 255),     # outline
    "b": (176, 128, 56, 255),   # brass
    "B": (222, 176, 92, 255),   # brass highlight
    "d": (118, 80, 36, 255),    # brass shadow
    "p": (150, 160, 172, 255),  # blade steel
    "P": (206, 214, 222, 255),  # blade highlight
    "c": (40, 150, 190, 255),   # core
    "C": (110, 220, 240, 255),  # core glow
    "w": (240, 255, 255, 255),  # core spark
}

ART = [
    "kk............kk",
    "kPpk........kpPk",
    "kppPk......kPppk",
    ".kppk.kkkk.kppk.",
    "..kkkkBBBbkkkk..",
    "....kBbbbbdk....",
    "...kBbkkkkbdk...",
    "...kBkcCCckdk...",
    "...kbkCwCckdk...",
    "...kbkcCccbdk...",
    "....kbkkkkdk....",
    "..kkkkbdddkkkk..",
    ".kppk.kkkk.kppk.",
    "kppPk......kPppk",
    "kPpk........kpPk",
    "kk............kk",
]


def png(rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + b"".join(bytes(C[ch]) for ch in r) for r in rows)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    assert all(len(r) == 16 for r in ART) and len(ART) == 16
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(png(ART))
    print("wrote", OUT)
