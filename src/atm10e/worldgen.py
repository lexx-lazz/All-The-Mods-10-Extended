"""Break biome feature-order cycles the merged mod set creates.

Minecraft sorts every placed feature of a dimension into one order per generation step,
built from each biome's feature lists: in every biome, each feature must come after the
one listed before it. If two biomes list the same features in opposite orders the order
has a cycle and the server crashes the first time it decorates a chunk ("Feature order
cycle found"). Each source pack was consistent on its own; ATM10E is the first to run
Terralith (All the Mons) next to Oh The Biomes We've Gone (ATM10), and they disagree.

This module rebuilds that graph from every biome the pack ships (vanilla, then the mod
jars, then kubejs/data on top, exactly as the game layers them), removes the edges the
fewest biomes ask for until no cycle is left, and rewrites only the biomes that asked
for a removed edge: their features keep every other detail and are re-sorted within each
step into an order consistent with all the rest. Those biomes are written to
pack/overrides/kubejs/data, which the game loads above the mod jars.

The game sorts each dimension separately, so so does this: biomes are grouped by the
dimension that generates them (explicit lists in dimension files, then biome tags such as
is_nether, then the namespace of a mod's own dimension; everything else is overworld).
Twilight Forest biomes disagree with vanilla ones, harmlessly, because they never share a
dimension; grouping keeps them untouched.
"""
import glob
import json
import os
import re
import zipfile

from . import depscheck, settings

BIOME = re.compile(r"^data/([^/]+)/worldgen/biome/(.+)\.json$")
DIMENSION = re.compile(r"^data/([^/]+)/dimension/(.+)\.json$")
BIOME_TAG = re.compile(r"^data/([^/]+)/tags/worldgen/biome/(.+)\.json$")
OVERWORLD = "minecraft:overworld"
# dimension files that generate the overworld's own biomes (a quarry copy of the overworld)
OVERWORLD_LIKE = {"excessive_utilities:quantum_quarry"}
OUT = os.path.join("kubejs", "data")
REPORT = os.path.join(settings.ROOT, "docs", "worldgen.md")


def vanilla_jar(s):
    """The vanilla 1.21.1 client jar CurseForge keeps beside its Instances folder."""
    p = os.path.join(os.path.dirname(s["instances_dir"]), "Install", "versions", "1.21.1", "1.21.1.jar")
    if not os.path.exists(p):
        raise SystemExit("worldgen: vanilla jar not found at %s" % p)
    return p


def load_data():
    """(biomes, dimensions, tags), layered as the game layers data packs.
    biomes: id -> (json, where it came from); dimensions: id -> json; tags: id -> entries."""
    s = settings.load()
    sets, merged = depscheck.merged_selection(list(s["sources"].values()))
    jars = [("vanilla", vanilla_jar(s))]
    jars += [(key, sets[pack][0][fn][0]) for key, (pack, _v, fn, *_r) in sorted(merged.items())]
    biomes, dims, tags = {}, {}, {}
    for label, path in jars:
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                m = BIOME.match(n) or DIMENSION.match(n) or BIOME_TAG.match(n)
                if not m:
                    continue
                try:
                    d = json.loads(z.read(n))
                except ValueError:
                    continue
                key = "%s:%s" % m.groups()
                if m.re is BIOME:
                    biomes[key] = (d, label)
                elif m.re is DIMENSION:
                    dims[key] = d
                else:
                    entries = [e["id"] if isinstance(e, dict) else e for e in d.get("values", [])]
                    tags[key] = entries if d.get("replace") else tags.get(key, []) + entries
    root = os.path.join(settings.PACK, "overrides", "kubejs")
    for p in glob.glob(os.path.join(root, "data", "*", "worldgen", "biome", "**", "*.json"), recursive=True):
        m = BIOME.match(os.path.relpath(p, root).replace(os.sep, "/"))
        with open(p, encoding="utf-8") as f:
            biomes["%s:%s" % m.groups()] = (json.load(f), "kubejs/data")
    return biomes, dims, tags


def resolve(tag, tags, seen=None):
    seen = seen or set()
    out = set()
    for e in tags.get(tag, []):
        if e.startswith("#"):
            if e[1:] not in seen:
                seen.add(e[1:])
                out |= resolve(e[1:], tags, seen)
        else:
            out.add(e)
    return out


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def dimension_of(biomes, dims, tags):
    """biome id -> the dimension that generates it (a best reading of the data; the test
    boot is the real check)."""
    where = {}
    for did in sorted(dims):
        if did == OVERWORLD or did in OVERWORLD_LIKE:
            continue
        for s in strings(dims[did].get("generator", {}).get("biome_source", {})):
            for b in (resolve(s[1:], tags) if s.startswith("#") else {s}):
                if b in biomes:
                    where.setdefault(b, did)
    for kind, did in (("is_nether", "minecraft:the_nether"), ("is_end", "minecraft:the_end")):
        for ns in ("minecraft", "c"):
            for b in resolve("%s:%s" % (ns, kind), tags):
                if b in biomes:
                    where.setdefault(b, did)
    own = {}
    for did in dims:
        if did != OVERWORLD and did not in OVERWORLD_LIKE:
            own.setdefault(did.split(":")[0], set()).add(did)
    for b in biomes:
        ns = b.split(":")[0]
        if b not in where and ns != "minecraft" and len(own.get(ns, ())) == 1:
            where[b] = next(iter(own[ns]))
    return {b: where.get(b, OVERWORLD) for b in biomes}


def flat(biome):
    """The biome's features as FeatureSorter sees them: (step, feature id) in list order.
    Inline (unnamed) features are skipped: they are unique to their biome."""
    out = []
    for si, step in enumerate(biome.get("features", [])):
        for f in [step] if isinstance(step, str) else step:
            if isinstance(f, str):
                out.append((si, f))
    return out


def graph(biomes, only=None):
    edges = {}
    for bid, (b, _src) in biomes.items():
        if only is not None and bid not in only:
            continue
        fl = flat(b)
        for a, c in zip(fl, fl[1:]):
            edges.setdefault(a, {}).setdefault(c, set()).add(bid)
    return edges


def find_cycle(edges):
    """One cycle as a list of nodes, or None. Iterative DFS, deterministic order."""
    WHITE, GREY, BLACK = 0, 1, 2
    colour, parent = {}, {}
    for start in sorted(edges):
        if colour.get(start, WHITE) != WHITE:
            continue
        colour[start] = GREY
        stack = [(start, iter(sorted(edges.get(start, {}))))]
        while stack:
            v, it = stack[-1]
            w = next(it, None)
            if w is None:
                colour[v] = BLACK
                stack.pop()
                continue
            c = colour.get(w, WHITE)
            if c == GREY:
                cyc = [w]
                u = v
                while u != w:
                    cyc.append(u)
                    u = parent[u]
                return cyc[::-1]
            if c == WHITE:
                colour[w], parent[w] = GREY, v
                stack.append((w, iter(sorted(edges.get(w, {})))))
    return None


def topo_rank(edges):
    nodes = set(edges) | {w for v in edges for w in edges[v]}
    indeg = {v: 0 for v in nodes}
    for v in edges:
        for w in edges[v]:
            indeg[w] += 1
    import heapq
    ready = [v for v in nodes if indeg[v] == 0]
    heapq.heapify(ready)
    rank = {}
    while ready:
        v = heapq.heappop(ready)
        rank[v] = len(rank)
        for w in edges.get(v, {}):
            indeg[w] -= 1
            if indeg[w] == 0:
                heapq.heappush(ready, w)
    assert len(rank) == len(nodes), "graph still has a cycle"
    return rank


def resort(biome, rank):
    """Copy of biome with each step's named features ordered by rank. Inline features
    keep their slots; only the named ones move among the named slots."""
    b = json.loads(json.dumps(biome))
    for si, step in enumerate(b.get("features", [])):
        if isinstance(step, str):
            continue
        slots = [i for i, f in enumerate(step) if isinstance(f, str)]
        named = sorted((step[i] for i in slots), key=lambda f: rank[(si, f)])
        for i, f in zip(slots, named):
            step[i] = f
    return b


def solve(biomes, members):
    """Break the cycles among one dimension's biomes: (removed edges, rank)."""
    edges = graph(biomes, members)
    removed = []
    while True:
        cyc = find_cycle(edges)
        if not cyc:
            break
        pairs = list(zip(cyc, cyc[1:] + cyc[:1]))
        # cheapest edge: fewest biomes ask for it; ties broken by name for a stable result
        a, c = min(pairs, key=lambda e: (len(edges[e[0]][e[1]]), e))
        removed.append((a, c, sorted(edges[a][c])))
        del edges[a][c]
    return removed, topo_rank(edges)


def build():
    biomes, dims, tags = load_data()
    dim = dimension_of(biomes, dims, tags)
    groups = {}
    for b, d in dim.items():
        groups.setdefault(d, set()).add(b)
    removed, fixed = [], {}
    for d in sorted(groups):
        rem, rank = solve(biomes, groups[d])
        removed += [(d, a, c, bs) for a, c, bs in rem]
        for b in sorted({b for _a, _c, bs in rem for b in bs}):
            fixed[b] = resort(biomes[b][0], rank)
    out_root = os.path.join(settings.PACK, "overrides", OUT)
    for bid, data in sorted(fixed.items()):
        ns, path = bid.split(":", 1)
        p = os.path.join(out_root, ns, "worldgen", "biome", *path.split("/")) + ".json"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
    # verify: the biomes as the game will now see them have no cycle in any dimension
    final = dict(biomes)
    final.update((b, (data, "kubejs/data")) for b, data in fixed.items())
    left = [d for d in sorted(groups) if find_cycle(graph(final, groups[d]))]
    write_report(biomes, groups, removed, sorted(fixed), dim, left)
    print("worldgen: %d biomes in %d dimensions, %d order conflicts broken, %d biomes re-sorted -> pack/overrides/%s, %s"
          % (len(biomes), len(groups), len(removed), len(fixed), OUT.replace(os.sep, "/"),
             "no feature-order cycle" if not left else "CYCLE LEFT in " + ", ".join(left)))
    return 1 if left else 0


def write_report(biomes, groups, removed, touched, dim, left):
    lines = ["# World generation: feature order", "",
             "Generated by `run.bat worldgen` (part of `run.bat build`). Minecraft crashes on the",
             "first chunk if two biomes of one dimension order the same features differently.",
             "These are the conflicting orders the merged mod set has, and how ATM10E resolves them.", "",
             "Biomes checked: %d in %d dimensions. Result: %s." % (
                 len(biomes), len(groups), "no cycle" if not left else "**cycle left in %s**" % ", ".join(left)), "",
             "## Orders dropped (%d)" % len(removed), "",
             "| Dimension | Step | Feature | Before | Asked for by |", "|---|---|---|---|---|"]
    for d, (si, a), (_s2, c), bs in removed:
        lines.append("| %s | %d | `%s` | `%s` | %s |" % (d, si, a, c, ", ".join("`%s`" % b for b in bs)))
    lines += ["", "## Biomes re-sorted (%d)" % len(touched), "",
              "Written to `kubejs/data`; only the order of features within a step changes.", ""]
    lines += ["- `%s` (%s, from %s)" % (b, dim[b], biomes[b][1]) for b in touched]
    lines += ["", "## Biomes per dimension", ""]
    lines += ["- %s: %d" % (d, len(groups[d])) for d in sorted(groups)]
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
