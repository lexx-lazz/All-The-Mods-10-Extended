"""Known item ids of the merged pack, and a check that scripts only use ids that exist.

The id set is the union of what extract.py found in the three source packs (mod lang
files, jar-in-jar included) plus items ATM10E registers itself in its startup scripts.
"""
import glob
import json
import os
import re

from . import settings

# an item id in a place that holds an item stack: recipe keys and results, ingredients
ID = re.compile(r"""(?:"item"\s*:\s*|"id"\s*:\s*|(?m:^\s*[A-Z]\s*:\s*)|item(?:In|Out)\(|Ingredient\.of\(|\.or\(|"""
                r"""shaped\(|shapeless\(|\.create\()['"]([a-z0-9_.-]+):([a-z0-9_./-]+)""")
VANILLA = {"minecraft"}


_cache = {}


def chosen_jars():
    """File names of the jars ATM10E actually ships (the merged selection)."""
    if "jars" not in _cache:
        from . import depscheck
        _, merged = depscheck.merged_selection(list(settings.load()["sources"].values()))
        _cache["jars"] = {fn for (_pack, _v, fn, *_r) in merged.values()}
    return _cache["jars"]


def known():
    """Item ids and mod ids of the shipped jars only: an item a side pack's older or newer
    copy of a mod has, but the chosen copy lacks, does not count."""
    jars = chosen_jars()
    ids, mods = set(), set()
    for p in glob.glob(os.path.join(settings.REFERENCE, "extracted", "*.json")):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        ids.update(i for i, rec in d["items"].items() if rec.get("jar") in jars)
        for m in d["mods"]:
            if m["file"] in jars:
                mods.update(m.get("mod_ids") or [])
                mods.update(m.get("nested_mod_ids") or [])
    # items registered by KubeJS startup scripts (the source packs' and ATM10E's own);
    # an id without a namespace is kubejs:
    roots = list(settings.load()["sources"].values()) + [os.path.join(settings.PACK, "overlay")]
    for root in roots:
        for p in glob.glob(os.path.join(root, "kubejs", "startup_scripts", "**", "*.js"), recursive=True):
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
            for rid in re.findall(r"""\.create\(\s*['"]([a-z0-9_:/]+)['"]""", text):
                rid = rid if ":" in rid else "kubejs:" + rid
                ids.update((rid, rid + "_bucket"))   # a KubeJS fluid also registers its bucket
            # Modern Industrialization machines registered from KubeJS
            if "Modern-Industrialization" in p:
                ids.update("modern_industrialization:" + m
                           for m in re.findall(r"""\.register\(\s*['"]([a-z0-9_]+)['"]""", text))
        # Mystical Customization crops: <name>_seeds and <name>_essence at runtime
        for p in glob.glob(os.path.join(root, "config", "mysticalcustomization", "crops", "*.json")):
            name = os.path.splitext(os.path.basename(p))[0]
            ids.update(("mysticalagriculture:%s_seeds" % name, "mysticalagriculture:%s_essence" % name))
    return ids, mods


def unknown_in(text, ids, mods):
    """Item ids in item-stack positions of text that no mod in the pack provides.
    Vanilla ids are not in the extracted set and are trusted."""
    out = []
    for m in ID.finditer(text):
        ns, path = m.group(1), m.group(2)
        if ns in VANILLA or "%s:%s" % (ns, path) in ids:
            continue
        out.append("%s:%s%s" % (ns, path, "" if ns in mods else "  (mod not in pack)"))
    return sorted(set(out))


def check_syntax():
    """Parse every overlay script with `node --check` (if node is installed): a syntax
    error stops KubeJS at load-complete, which a test boot only finds minutes in."""
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        print("syntax: node not on PATH, overlay scripts not parsed")
        return 0
    bad = 0
    for p in glob.glob(os.path.join(settings.PACK, "overlay", "kubejs", "**", "*.js"), recursive=True):
        r = subprocess.run([node, "--check", p], capture_output=True, text=True)
        if r.returncode:
            bad += 1
            print("%s:\n  %s" % (os.path.relpath(p, settings.PACK), r.stderr.strip().splitlines()[-1]))
    print("syntax: %d overlay scripts with syntax errors" % bad)
    return bad


def check_overlay():
    ids, mods = known()
    bad = check_syntax()
    for p in glob.glob(os.path.join(settings.PACK, "overlay", "kubejs", "**", "*.js"), recursive=True):
        with open(p, encoding="utf-8") as f:
            u = unknown_in(f.read(), ids, mods)
        if u:
            bad += len(u)
            print("%s:\n  %s" % (os.path.relpath(p, settings.PACK), "\n  ".join(u)))
    print("ids: %d unknown item ids in overlay scripts" % bad)
    return bad
