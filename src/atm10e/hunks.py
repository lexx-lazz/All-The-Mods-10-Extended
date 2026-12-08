"""Classify how a source pack's version of a shared file differs from ATM10's.

For each file both packs ship with different content, look at the lines only the other
pack has and decide whether the change is about content unique to that pack (its own
mods' namespaces) or is ordinary version drift of the shared ATM10 file.
"""
import difflib
import os
import re

from .overrides import shipped_files

MONS_NS = ("cobblemon", "allthemons", "rctmod", "rctapi", "mega_showdown", "legendarymonuments",
           "legendary_spawns", "cobblemon_legendary_monuments", "productivefarming", "pkgbadges",
           "summoningrituals", "cobbleworkers", "cobblefurnies", "cobbleloots", "cobblenav",
           "cobblemon_utility", "cobblemonraiddens", "cobblemonextrastructures", "rgs", "camol",
           "createmonballsoverhaul", "pika_star", "pokemon", "poke", "apokinetics", "safari",
           "battle_tower", "ultra_wormholes", "fightorflight", "zamega", "berry")
AERO_NS = ("aeronautics", "simulated", "sable", "excessive_utilities", "createpropulsion",
           "aeroworks", "bits_n_bobs", "numismatics", "offroad", "createthrusters", "struts",
           "createstockbridge", "createdeliveryrequired", "solargeneration", "retrofactorymanager",
           "mysticalautomation", "waystonessable", "simulatedcoasters", "ars_polymorphia")

TEXT = (".js", ".json", ".json5", ".toml", ".snbt", ".txt", ".cfg", ".properties", ".mcmeta", ".ts")


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def classify(base, other, namespaces):
    a, b = shipped_files(base), shipped_files(other)
    pattern = re.compile(r"\b(%s)\b" % "|".join(re.escape(n) for n in namespaces), re.I)
    rows = []
    for rel in sorted(set(a) & set(b)):
        if a[rel] == b[rel]:
            continue
        if not rel.lower().endswith(TEXT):
            rows.append((rel, "binary", 0, 0, []))
            continue
        la, lb = read_lines(os.path.join(base, rel)), read_lines(os.path.join(other, rel))
        added = [l for l in difflib.unified_diff(la, lb, lineterm="", n=0)
                 if l.startswith("+") and not l.startswith("+++")]
        removed = [l for l in difflib.unified_diff(la, lb, lineterm="", n=0)
                   if l.startswith("-") and not l.startswith("---")]
        hits = [l[1:].strip() for l in added if pattern.search(l)]
        kind = "own-content" if hits else "drift"
        rows.append((rel, kind, len(added), len(removed), hits[:4]))
    return rows
