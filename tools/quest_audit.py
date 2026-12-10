"""Check that no mod on the Discord ballot is needed by the quest book, beyond the direct
item mentions cut_candidates.py counts. For every ballot mod it looks for:

  direct     an id in its namespace anywhere in the quest files (tasks, rewards, icons,
             dimensions, structures, biomes, entities, advancements, reward tables)
  filter     a mod(<ns>) filter in an FTB Filter System string
  tag        a tag a quest asks for that would be left EMPTY without the ballot mods
  recipe     an item a quest asks for whose every jar recipe needs a ballot mod
  text       quest text that names the mod (a hint, not a break)
  script     pack KubeJS scripts that use it (they get cleaned up when it is cut)

Reads the ATM10E test instance's jars and pack/overrides. Writes docs-free output to
reference/discord-polls/quest-audit.md and prints a summary.
usage: python tools/quest_audit.py
"""
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
from atm10e import depscheck, settings, snbt  # noqa: E402

QUESTS = os.path.join(settings.PACK, "overrides", "config", "ftbquests", "quests")
KUBEJS = os.path.join(settings.PACK, "overrides", "kubejs")
OUT = os.path.join(ROOT, "reference", "discord-polls", "quest-audit.md")
SHARED = {"minecraft", "c", "forge", "neoforge", "common", "curios", "accessories"}
ID = re.compile(r"(?<![\w/.:-])([a-z0-9_.-]+):([a-z0-9_/.-]+)")
TAG_JSON = re.compile(r"^data/([^/]+)/tags/items?/(.+)\.json$")
RECIPE = re.compile(r"^data/([^/]+)/recipes?/.+\.json$")


def short(name):
    n = re.sub(r" \((?:NeoForge|Neoforge|Forge).*?\)", "", name)
    return re.sub(r" \[.*?\]", "", n).replace(" (Forge & NeoForge)", "").strip()


def jar_namespaces(z, ids):
    ns = set(ids)
    for n in z.namelist():
        m = re.match(r"^assets/([^/]+)/lang/", n) or re.match(r"^data/([^/]+)/(?:worldgen|dimension|recipes?|loot_tables?)/", n)
        if m:
            ns.add(m.group(1))
    return ns - SHARED


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def outputs(d):
    out = set()
    for k in ("result", "results", "output", "outputs"):
        if k in d:
            for s in strings(d[k]):
                if ID.fullmatch(s):
                    out.add(s)
    return out


def main():
    s = settings.load()
    inst = os.path.join(s["instances_dir"], "All The Mods 10 Extended")
    with open(os.path.join(ROOT, "reference", "discord-polls", "posted.json"), encoding="utf-8") as f:
        ballot = {m["jar"]: m["name"] for p in json.load(f)["polls"] for m in p["mods"]}
    md = os.path.join(inst, "mods")
    jars = sorted(fn for fn in os.listdir(md) if fn.endswith(".jar"))
    vanilla = os.path.join(os.path.dirname(s["instances_dir"]), "Install", "versions", "1.21.1", "1.21.1.jar")
    missing = set(ballot) - set(jars)
    if missing:
        raise SystemExit("quest_audit: ballot jars not in the instance: %s" % sorted(missing))

    ns_of, kept_ids = {}, set()
    tags_all, tags_kept = {}, {}  # tag -> list of entries, all jars / without ballot jars
    recipes = {}  # output id -> list of (from ballot jar?, ingredient namespaces)
    for fn in jars + [vanilla]:
        path = fn if fn == vanilla else os.path.join(md, fn)
        with zipfile.ZipFile(path) as z:
            mods, _deps, _nested = depscheck.read_jar(path) if fn != vanilla else ([], [], [])
            ids = [m for m, _v in mods]
            in_ballot = fn in ballot
            if in_ballot:
                ns_of[fn] = jar_namespaces(z, ids)
            else:
                kept_ids |= set(ids)
            for n in z.namelist():
                m = TAG_JSON.match(n)
                if m:
                    try:
                        d = json.loads(z.read(n))
                    except ValueError:
                        continue
                    key = "%s:%s" % m.groups()
                    vals = [v["id"] if isinstance(v, dict) else v for v in d.get("values", [])]
                    for store, use in ((tags_all, True), (tags_kept, not in_ballot)):
                        if use:
                            store[key] = vals if d.get("replace") else store.get(key, []) + vals
                elif RECIPE.match(n):
                    try:
                        d = json.loads(z.read(n))
                    except ValueError:
                        continue
                    if not isinstance(d, dict):
                        continue
                    outs = outputs(d)
                    ins = {x.split(":")[0].lstrip("#") for x in strings(d) if ID.fullmatch(x.lstrip("#"))} - SHARED
                    for o in outs:
                        recipes.setdefault(o, []).append((in_ballot, ins))
    ballot_ns = {}
    for fn, nss in ns_of.items():
        for ns in nss - kept_ids:
            ballot_ns.setdefault(ns, fn)

    def members(tag, store, seen=None):
        seen = seen or set()
        out = set()
        for e in store.get(tag, []):
            if e.startswith("#"):
                if e[1:] not in seen:
                    seen.add(e[1:])
                    out |= members(e[1:], store, seen)
            else:
                out.add(e)
        return out

    hits = {fn: [] for fn in ballot}
    task_items = set()
    for dp, _dn, fns in os.walk(os.path.join(QUESTS, "chapters")):
        for f in fns:
            if f.endswith(".snbt"):
                for q in snbt.load(os.path.join(dp, f)).get("quests", []):
                    for t in q.get("tasks", []):
                        it = t.get("item")
                        iid = it.get("id") if isinstance(it, dict) else it
                        if t.get("type") == "item" and isinstance(iid, str) and iid != "ftbfiltersystem:smart_filter":
                            task_items.add(iid)
    quest_items, quest_tags = set(), set()
    for dp, _dn, fns in os.walk(QUESTS):
        for f in fns:
            if not f.endswith(".snbt"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), QUESTS).replace(os.sep, "/")
            text = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
            for ns, path in ID.findall(text):
                if ns in ballot_ns:
                    hits[ballot_ns[ns]].append(("direct", "%s:%s in %s" % (ns, path, rel)))
                elif ns not in ("https", "http", "ftbquests") and not rel.startswith("lang"):
                    quest_items.add("%s:%s" % (ns, path))
            for flt in re.findall(r'"ftbfiltersystem:filter":\s*"([^"]*)"', text):
                mods_in = re.findall(r"mod\(([a-z0-9_.-]+)\)", flt)
                if mods_in and all(ns in ballot_ns for ns in mods_in):
                    for ns in mods_in:
                        hits[ballot_ns[ns]].append(("filter", "a quest task accepts only %s in %s" % (flt, rel)))
            quest_tags |= set(re.findall(r"#([a-z0-9_.-]+:[a-z0-9_/.-]+)", text))
            quest_tags |= set(re.findall(r"item_tag\(([a-z0-9_.-]+:[a-z0-9_/.-]+)\)", text))
            if rel.startswith("lang"):
                for fn, name in ballot.items():
                    nm = short(name)
                    if len(nm) >= 5 and re.search(r"(?i)\b%s\b" % re.escape(nm), text):
                        hits[fn].append(("text", "quest text names \"%s\"" % nm))

    empty_tags = []
    for t in sorted(quest_tags):
        before, after = members(t, tags_all), members(t, tags_kept)
        if before and not after:
            empty_tags.append(t)
            for e in before:
                ns = e.split(":")[0]
                if ns in ballot_ns:
                    hits[ballot_ns[ns]].append(("tag", "#%s would be empty without it" % t))
                    break

    for item in sorted(task_items):
        rs = recipes.get(item)
        if not rs:
            continue
        if all(b or (ins & set(ballot_ns)) for b, ins in rs):
            needed = sorted({ns for b, ins in rs for ns in ins & set(ballot_ns)})
            for ns in needed or []:
                hits[ballot_ns[ns]].append(("recipe", "quest task item %s: every recipe for it needs %s (check it has another source)" % (item, ns)))

    for dp, _dn, fns in os.walk(KUBEJS):
        for f in fns:
            if not f.endswith(".js"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), KUBEJS).replace(os.sep, "/")
            text = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
            for ns in {ns for ns, _p in ID.findall(text)} & set(ballot_ns):
                hits[ballot_ns[ns]].append(("script", rel))

    breaking = ("direct", "filter", "tag")
    lines = ["# Quest audit of the Discord ballot", "",
             "%d ballot mods checked against the quest book (%d quest files, %d item ids, %d tags) and %d jar recipes."
             % (len(ballot), sum(len(f) for _d, _n, f in os.walk(QUESTS)), len(quest_items), len(quest_tags), len(recipes)), ""]
    bad = {fn: h for fn, h in hits.items() if any(k in breaking for k, _ in h)}
    lines += ["## Would break a quest (%d)" % len(bad), ""]
    for fn, h in sorted(bad.items(), key=lambda x: ballot[x[0]].lower()):
        lines.append("- **%s**: " % ballot[fn] + "; ".join("%s: %s" % (k, v) for k, v in h if k in breaking))
    chk = {fn: h for fn, h in hits.items() if fn not in bad and any(k == "recipe" for k, _ in h)}
    lines += ["", "## Recipe checks (%d): a quest task item whose every recipe needs it" % len(chk), ""]
    for fn, h in sorted(chk.items(), key=lambda x: ballot[x[0]].lower()):
        lines.append("- **%s**: " % ballot[fn] + "; ".join(v for k, v in h if k == "recipe"))
    soft = {fn: h for fn, h in hits.items() if h and fn not in bad and fn not in chk}
    lines += ["", "## Mentioned only (%d): quest text or pack scripts, no quest needs it" % len(soft), ""]
    for fn, h in sorted(soft.items(), key=lambda x: ballot[x[0]].lower()):
        kinds = {}
        for k, v in h:
            kinds.setdefault(k, []).append(v)
        lines.append("- **%s**: " % ballot[fn] + "; ".join(
            "%s: %s" % (k, ", ".join(sorted(set(v))[:4]) + (" ..." if len(set(v)) > 4 else "")) for k, v in kinds.items()))
    clean = [ballot[fn] for fn, h in hits.items() if not h]
    lines += ["", "## Not referenced anywhere (%d)" % len(clean), "", ", ".join(sorted(clean, key=str.lower))]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("quest_audit: %d ballot mods | would break a quest: %d | recipe checks: %d | mentioned only: %d | clean: %d -> %s"
          % (len(ballot), len(bad), len(chk), len(soft), len(clean), os.path.relpath(OUT, ROOT)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
