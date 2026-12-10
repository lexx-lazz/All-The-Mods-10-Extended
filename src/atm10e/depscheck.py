"""Check required-dependency version ranges for a merged mod set.

Merged set = every mod from the base pack, plus mods from the other packs
that the base lacks. For mods in several packs the newest file wins.
usage: python deps_check.py <base instance> <other instance> [...]
"""
import os
import re
import sys
import zipfile


def vtuple(v):
    return [int(x) for x in re.findall(r"\d+", v or "")][:6]


def in_range(ver, rng):
    rng = rng.strip()
    if rng in ("", "*"):
        return True
    ok_any = False
    for part in re.findall(r"[\[\(][^\]\)]*[\]\)]", rng) or [rng]:
        if part[0] not in "[(":
            # bare version means ">= version" in maven soft requirement
            ok_any |= vtuple(ver) >= vtuple(part)
            continue
        lo, _, hi = part[1:-1].partition(",")
        if "," not in part:
            ok_any |= vtuple(ver) == vtuple(lo)
            continue
        ok = True
        if lo.strip():
            ok &= vtuple(ver) >= vtuple(lo) if part[0] == "[" else vtuple(ver) > vtuple(lo)
        if hi.strip():
            ok &= vtuple(ver) <= vtuple(hi) if part[-1] == "]" else vtuple(ver) < vtuple(hi)
        ok_any |= ok
    return ok_any


def read_jar(path, _depth=0):
    import io
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        t = None
        for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if toml in names:
                t = z.read(toml).decode("utf-8", "replace")
                break
        mf = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace") if "META-INF/MANIFEST.MF" in names else ""
        nested = []
        if _depth < 2:
            for n in names:
                if n.startswith("META-INF/jarjar/") and n.endswith(".jar"):
                    try:
                        nm, _, nn = read_jar(io.BytesIO(z.read(n)), _depth + 1)
                        nested += nm + nn
                    except Exception:
                        pass
    if not t:
        return [], [], nested
    mods = []
    for blk in re.split(r"(?m)^\s*\[\[mods\]\]", t)[1:]:
        blk = re.split(r"(?m)^\s*\[", blk)[0]
        mid = re.search(r'modId\s*=\s*"([^"]+)"', blk)
        ver = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', blk)
        v = ver.group(1) if ver else ""
        if "${file.jarVersion}" in v:
            m = re.search(r"Implementation-Version:\s*(\S+)", mf)
            v = m.group(1) if m else ""
        if mid:
            mods.append((mid.group(1), v))
    if not mods:
        # inline-table form: mods = [ { modId = 'mvs', version = '5.1.3', ... } ]
        for m in re.finditer(r"\{\s*modId\s*=\s*['\"]([^'\"]+)['\"](?:[^}]*?version\s*=\s*['\"]([^'\"]*)['\"])?", t):
            mods.append((m.group(1), m.group(2) or ""))
    deps = []
    for m in re.finditer(r'(?ms)^\s*\[\[dependencies\.([^\]]+)\]\](.*?)(?=^\s*\[|\Z)', t):
        owner, blk = m.group(1).strip().strip('"'), m.group(2)
        did = re.search(r'modId\s*=\s*"([^"]+)"', blk)
        typ = re.search(r'type\s*=\s*"([^"]+)"', blk)
        man = re.search(r'mandatory\s*=\s*(true|false)', blk)
        rng = re.search(r'versionRange\s*=\s*"([^"]*)"', blk)
        required = (typ and typ.group(1).lower() == "required") or (man and man.group(1) == "true")
        incompatible = typ and typ.group(1).lower() == "incompatible"
        if did and (required or incompatible):
            deps.append((owner, did.group(1), rng.group(1) if rng else "", "incompatible" if incompatible else "required"))
    return mods, deps, nested


def pack_set(inst):
    jars, provided = {}, {}
    md = os.path.join(inst, "mods")
    for fn in os.listdir(md):
        if not fn.endswith(".jar"):
            continue
        p = os.path.join(md, fn)
        try:
            mods, deps, nested = read_jar(p)
        except zipfile.BadZipFile:
            continue
        jars[fn] = (p, mods, deps, nested)
        for mid, v in mods + nested:
            if mid not in provided or vtuple(v) > vtuple(provided[mid]):
                provided[mid] = v
    provided.update(neoforge="21.1.268", minecraft="1.21.1", java="21")
    return jars, provided


def ok(provided, did, rng, kind):
    if kind == "incompatible":
        return not (did in provided and (not rng or in_range(provided[did], rng)))
    return did in provided and in_range(provided[did], rng)


# Mods whose newest jar breaks another mod at runtime: take this pack's copy instead.
# Found by test-booting the server; declared version ranges did not catch them.
PIN = {
    # Aeronautics' 0.6.3 renamed classes ATM10's Bibliobiomes 1.6.1 loads (RuWoodTypes)
    "regions_unexplored": ("ATM10", "Bibliobiomes 1.6.1 crashes on 0.6.x"),
    # Ars Polymorphia 1.0.3 (Aeronautics) mixes into a field 5.13.5 removed; Aeronautics
    # ships the 5.13.3 it was built for, and every Ars addon accepts >=5.13.1
    "ars_nouveau": ("Aeronautics", "Ars Polymorphia 1.0.3 crashes on 5.13.5"),
    # All the Mons' 1.11.2 patches Complementary r5.10, but the shader packs in the overrides
    # are ATM10's r5.9.3: the newer patcher shows red SHADER NOT FOUND errors on every launch
    "euphoria_patcher": ("ATM10", "1.11.2 needs Complementary r5.10; the pack ships r5.9.3"),
}

# File swaps `run.bat cut` applies to an existing manifest (projectID -> the file to use),
# mirroring PIN for when the source packs are not installed. `sides` as CurseForge tags it.
REPLACE = {
    915902: dict(fileID=8884680, file="EuphoriaPatcher-1.10.5-r5.9.3-neoforge.jar", name="Euphoria Patches",
                 url="https://www.curseforge.com/minecraft/mc-mods/euphoria-patches", sides=["Client"],
                 reason="matches the Complementary r5.9.3 shader packs the pack ships"),
}


# Mods none of the three packs has, added for ATM10E: CurseForge project ID -> the file.
EXTRA = {
    689467: dict(fileID=7221528, file="packetfixer-3.3.1-1.20.5-1.21.X-merged.jar", name="Packet Fixer",
                 url="https://www.curseforge.com/minecraft/mc-mods/packet-fixer",
                 reason="the merged pack's join data is over the 2 MiB packet limit; nobody could join"),
    485681: dict(fileID=6383261, file="Chunky-NeoForge-1.4.23.jar", name="Chunky",
                 url="https://www.curseforge.com/minecraft/mc-mods/chunky-pregenerator-forge",
                 reason="pre-generates the world so exploring loads chunks from disk instead of generating them"),
}

# Mods cut from the merge (mod id -> reason), agreed with Alexei after the 0.1.1 test.
# Never a mod a quest names, or one such a mod requires.
CUT = {
    # voted out in the Discord poll (2026-12-10); none is needed by a quest
    "bibliowoods": "Bibliocraft furniture in every modded wood: 10,833 blocks+items",
    "bibliobiomes": "Bibliocraft furniture in biome-mod woods: 9,577 blocks+items",
    "bibliocraft": "furniture covered by Handcrafted, MrCrayfish and Macaw's",
    "dyenamicsandfriends": "other mods' blocks in 16 extra colours: 2,053 blocks+items",
    "xycraft_override": "alternative vanilla textures",
    "chromacarvings": "coloured pumpkins and snowmen",
    "epitaphs": "second grave mod; Corail Tombstone stays",
}


def merged_selection(insts, pins=None):
    """Pick one jar per mod id across the packs: the newest version wins, unless PIN
    names the pack to take it from.

    pins maps mod id -> instance folder name (callers resolve PIN's labels).
    Returns (sets, merged_jars) where merged_jars maps mod id ->
    (pack folder name, version, jar file name, mods, deps, nested).
    """
    if pins is None:
        from . import settings
        src = settings.load()["sources"]
        pins = {k: os.path.basename(src[label]) for k, (label, _) in PIN.items()}
    sets = {os.path.basename(i): pack_set(i) for i in insts}
    merged_jars = {}
    for pack, (jars, _) in sets.items():
        for fn, (p, mods, deps, nested) in jars.items():
            key = mods[0][0] if mods else re.sub(r"[-_.]?\d.*", "", fn)
            v = mods[0][1] if mods else fn
            if key in CUT:
                continue
            if key in pins:
                if pack == pins[key]:
                    merged_jars[key] = (pack, v, fn, mods, deps, nested)
                elif key not in merged_jars:
                    merged_jars[key] = (pack, v, fn, mods, deps, nested)
                continue
            if key not in merged_jars or vtuple(v) > vtuple(merged_jars[key][1]):
                merged_jars[key] = (pack, v, fn, mods, deps, nested)
    return sets, merged_jars


def main():
    insts = sys.argv[1:]
    sets, merged_jars = merged_selection(insts)
    provided = {}
    for key, (pack, v, fn, mods, deps, nested) in merged_jars.items():
        for mid, mv in mods + nested:
            if mid not in provided or vtuple(mv) > vtuple(provided[mid]):
                provided[mid] = mv
    provided.update(neoforge="21.1.268", minecraft="1.21.1", java="21")
    bad = 0
    for key, (pack, v, fn, mods, deps, nested) in sorted(merged_jars.items()):
        own = sets[pack][1]
        for owner, did, rng, kind in deps:
            if did in ("forge", "javafml", "fml"):
                continue
            if ok(own, did, rng, kind) and not ok(provided, did, rng, kind):
                bad += 1
                print("BREAKS IN MERGE: %s [%s, from %s] %s %s %s -> merged has %s" % (
                    owner, fn, pack, kind, did, rng or "*", provided.get(did, "nothing")))
    print("merged jars:", len(merged_jars), "| merge-caused problems:", bad)
    srcs = {}
    for key, (pack, *_r) in merged_jars.items():
        srcs[pack] = srcs.get(pack, 0) + 1
    print("jar sources:", srcs)
    for k in ("create", "flywheel", "ponder", "cobblemon", "kotlinforforge", "sable", "aeronautics", "simulated"):
        print("  %s = %s" % (k, provided.get(k)))


if __name__ == "__main__":
    main()
