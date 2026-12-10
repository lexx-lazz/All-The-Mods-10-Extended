"""Which mods could be cut without breaking a quest: every content mod in the built
instance, with how many quest files and KubeJS scripts name it, which mods require it,
and how much it registers. Mods a quest names, and every mod those require (transitively),
are marked keep; the rest are candidates for a human to judge.

Reads the CurseForge test instance (its jars and minecraftinstance.json) and the quest
book and scripts in pack/overrides. Writes JSON to stdout or to the path given.
usage: python tools/cut_candidates.py [out.json]
"""
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import mod_weight  # noqa: E402
from atm10e import depscheck, settings  # noqa: E402

PACK_FLAGS = {}  # mod name -> "TAM" letters, from docs/mods.md


def pack_flags():
    with open(os.path.join(ROOT, "docs", "mods.md"), encoding="utf-8") as f:
        for line in f:
            if not line.startswith("| ["):
                continue
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            name = re.sub(r"\]\(.*", "", c[0]).lstrip("[")
            PACK_FLAGS[name] = "".join(k for k, v in zip("TAM", c[3:6]) if v == "x")


def description(path):
    with zipfile.ZipFile(path) as z:
        for t in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if t in z.namelist():
                s = z.read(t).decode("utf-8", "replace")
                m = re.search(r"description\s*=\s*'''(.*?)'''", s, re.S) or \
                    re.search(r'description\s*=\s*"""(.*?)"""', s, re.S) or \
                    re.search(r'description\s*=\s*"([^"]*)"', s)
                return re.sub(r"\s+", " ", m.group(1)).strip()[:300] if m else ""
    return ""


def text_refs(root, exts):
    """namespace -> number of files under root that name an id in it."""
    pat = re.compile(r"""["'#(]([a-z0-9_.-]+):[a-z0-9_/.-]+""")
    out = {}
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            if not fn.endswith(exts):
                continue
            with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as f:
                seen = set(pat.findall(f.read()))
            for ns in seen:
                out[ns] = out.get(ns, 0) + 1
    return out


def main():
    s = settings.load()
    inst = os.path.join(s["instances_dir"], "All The Mods 10 Extended")
    pack_flags()
    with open(os.path.join(inst, "minecraftinstance.json"), encoding="utf-8") as f:
        addons = {a["fileNameOnDisk"]: a for a in json.load(f)["installedAddons"]}
    over = os.path.join(settings.PACK, "overrides")
    quests = text_refs(os.path.join(over, "config", "ftbquests", "quests"), (".snbt",))
    scripts = text_refs(os.path.join(over, "kubejs"), (".js",))

    mods = {}
    owner = {}  # mod id -> jar
    md = os.path.join(inst, "mods")
    for fn in sorted(os.listdir(md)):
        if not fn.endswith(".jar"):
            continue
        p = os.path.join(md, fn)
        ids, deps, nested = depscheck.read_jar(p)
        a = addons.get(fn, {})
        mods[fn] = dict(
            jar=fn, ids=[i for i, _v in ids], name=a.get("name", fn),
            url=a.get("webSiteURL"), thumb=a.get("thumbnailUrl"),
            requires=sorted({d for _o, d, _r, k in deps if k == "required"}),
            desc=description(p), **mod_weight.weigh(p))
        mods[fn]["packs"] = PACK_FLAGS.get(mods[fn]["name"], "")
        for i in mods[fn]["ids"] + [i for i, _v in nested]:
            owner.setdefault(i, fn)
    for m in mods.values():
        m["quests"] = sum(quests.get(i, 0) for i in m["ids"])
        m["scripts"] = sum(scripts.get(i, 0) for i in m["ids"])
        m["required_by"] = sorted({o["name"] for o in mods.values() if o is not m
                                  and any(r in m["ids"] for r in o["requires"])})

    # keep: named by a quest, plus everything such a mod requires, transitively
    keep = {fn for fn, m in mods.items() if m["quests"]}
    todo = list(keep)
    while todo:
        for r in mods[todo.pop()]["requires"]:
            j = owner.get(r)
            if j and j not in keep:
                keep.add(j)
                todo.append(j)
    for fn, m in mods.items():
        m["keep"] = "quest" if m["quests"] else ("needed by a quest mod" if fn in keep else "")
        m["content"] = bool(m["blocks"] or m["items"] or m["entities"] or m["structures"] or m["biomes"])
    out = json.dumps(sorted(mods.values(), key=lambda m: m["name"].lower()), indent=1)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            f.write(out)
    else:
        print(out)
    n_keep = sum(1 for m in mods.values() if m["keep"])
    n_cand = sum(1 for m in mods.values() if not m["keep"] and m["content"])
    print("mods %d | keep (quest or its requirement) %d | content candidates %d"
          % (len(mods), n_keep, n_cand), file=sys.stderr)


if __name__ == "__main__":
    main()
