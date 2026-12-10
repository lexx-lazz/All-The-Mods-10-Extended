"""Rough content weight of every mod in the merged set: blocks and items it registers
(counted from its en_us lang file), entity types, biomes, structures and jar size.

Blocks and items are what the server sends a joining client during configuration, and
structures and biomes are what new chunks cost, so this ranks the candidates for cutting.
usage: python tools/mod_weight.py [top N]
"""
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from atm10e import depscheck, settings  # noqa: E402

LANG = re.compile(r"^assets/([^/]+)/lang/en_us\.json$")


def weigh(path):
    w = dict(blocks=0, items=0, entities=0, biomes=0, structures=0, mb=os.path.getsize(path) / 1e6)
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if re.match(r"^data/[^/]+/worldgen/biome/.+\.json$", n):
                w["biomes"] += 1
            elif re.match(r"^data/[^/]+/worldgen/structure/.+\.json$", n):
                w["structures"] += 1
            elif LANG.match(n):
                try:
                    d = json.loads(z.read(n).decode("utf-8", "replace"))
                except ValueError:
                    continue
                for k in d:
                    p = k.split(".")
                    if len(p) == 3 and p[0] == "block":
                        w["blocks"] += 1
                    elif len(p) == 3 and p[0] == "item":
                        w["items"] += 1
                    elif len(p) == 3 and p[0] == "entity":
                        w["entities"] += 1
    return w


def main():
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    s = settings.load()
    sets, merged = depscheck.merged_selection(list(s["sources"].values()))
    rows = []
    for key, (pack, _v, fn, *_r) in merged.items():
        rows.append((key, pack, weigh(sets[pack][0][fn][0])))
    tot = {k: sum(r[2][k] for r in rows) for k in rows[0][2]}
    print("totals:", {k: round(v) for k, v in tot.items()})
    rows.sort(key=lambda r: -(r[2]["blocks"] + r[2]["items"]))
    print("%-28s %6s %6s %5s %5s %5s %6s" % ("mod", "blocks", "items", "ents", "biome", "struc", "MB"))
    for key, pack, w in rows[:top]:
        print("%-28s %6d %6d %5d %5d %5d %6.1f" % (key[:28], w["blocks"], w["items"], w["entities"],
                                                  w["biomes"], w["structures"], w["mb"]))
    print("\nby structures:")
    for key, pack, w in sorted(rows, key=lambda r: -r[2]["structures"])[:30]:
        print("  %-28s %d" % (key, w["structures"]))


if __name__ == "__main__":
    main()
