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


def main_old():
    insts = sys.argv[1:]
    chosen = {}  # modid -> (version, jar path, pack)
    jars = {}
    for inst in insts:
        md = os.path.join(inst, "mods")
        for fn in os.listdir(md):
            if not fn.endswith(".jar"):
                continue
            p = os.path.join(md, fn)
            try:
                mods, deps, _ = read_jar(p)
            except zipfile.BadZipFile:
                continue
            key = mods[0][0] if mods else fn
            prev = jars.get(key)
            ver = mods[0][1] if mods else ""
            if prev is None or vtuple(ver) > vtuple(prev[1]):
                jars[key] = (p, ver, os.path.basename(inst), mods, deps)
    for key, (p, ver, pack, mods, deps) in jars.items():
        for mid, v in mods:
            chosen[mid] = (v, pack)
    chosen["neoforge"] = ("21.1.268", "loader")
    chosen["minecraft"] = ("1.21.1", "loader")
    chosen["java"] = ("21", "loader")
    problems = 0
    for key, (p, ver, pack, mods, deps) in sorted(jars.items()):
        for owner, did, rng, kind in deps:
            if did in ("forge", "javafml", "fml"):
                continue
            if kind == "incompatible":
                if did in chosen and (not rng or in_range(chosen[did][0], rng)):
                    print("INCOMPATIBLE: %s (%s) says it breaks with %s %s" % (owner, pack, did, chosen[did][0]))
                    problems += 1
                continue
            if did not in chosen:
                print("MISSING: %s (%s) needs %s %s" % (owner, pack, did, rng))
                problems += 1
            elif not in_range(chosen[did][0], rng):
                print("RANGE: %s (%s) needs %s %s, merged set has %s from %s" % (owner, pack, did, rng, chosen[did][0], chosen[did][1]))
                problems += 1
    print("mods in merged set:", len(jars), "| problems:", problems)
    for k in ("create", "cobblemon", "kotlinforforge", "sable", "aeronautics", "ponder", "flywheel", "neoforge"):
        if k in chosen:
            print("  %s = %s (%s)" % (k, *chosen[k]))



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


def main():
    insts = sys.argv[1:]
    sets = {os.path.basename(i): pack_set(i) for i in insts}
    # merged: base pack's jars, plus jars whose top mod id the base lacks;
    # for shared mod ids keep the newest
    merged_jars, owner_of = {}, {}
    for pack, (jars, _) in sets.items():
        for fn, (p, mods, deps, nested) in jars.items():
            key = mods[0][0] if mods else re.sub(r"[-_.]?\d.*", "", fn)
            v = mods[0][1] if mods else fn
            if key not in merged_jars or vtuple(v) > vtuple(merged_jars[key][1]):
                merged_jars[key] = (pack, v, fn, mods, deps, nested)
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
