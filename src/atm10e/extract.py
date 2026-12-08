"""Extract mods, items, quests and script/config fingerprints from one
CurseForge Minecraft instance into a JSON file, for later comparison.

usage: python pack_extract.py "<instance folder>" <short_name> <out_dir>
"""
import hashlib
import json
import os
import re
import sys
import zipfile


# ---------------------------------------------------------------- SNBT ----
class SNBT:
    """Minimal SNBT reader, enough for FTB Quests files."""

    def __init__(self, text):
        self.s = text
        self.i = 0
        self.n = len(text)

    def ws(self):
        s, n = self.s, self.n
        while self.i < n:
            c = s[self.i]
            if c in " \t\r\n,":
                self.i += 1
            elif c == "/" and s.startswith("//", self.i):
                while self.i < n and s[self.i] != "\n":
                    self.i += 1
            else:
                break

    def value(self):
        self.ws()
        c = self.s[self.i]
        if c == "{":
            return self.compound()
        if c == "[":
            return self.list()
        if c in "\"'":
            return self.string()
        return self.bare()

    def compound(self):
        self.i += 1
        out = {}
        while True:
            self.ws()
            if self.s[self.i] == "}":
                self.i += 1
                return out
            key = self.string() if self.s[self.i] in "\"'" else self.word()
            self.ws()
            if self.s[self.i] == ":":
                self.i += 1
            out[key] = self.value()

    def list(self):
        self.i += 1
        # typed arrays [I; 1, 2]
        m = re.match(r"\s*[BIL]\s*;", self.s[self.i:self.i + 6])
        if m:
            self.i += m.end()
        out = []
        while True:
            self.ws()
            if self.s[self.i] == "]":
                self.i += 1
                return out
            out.append(self.value())

    def string(self):
        q = self.s[self.i]
        self.i += 1
        buf = []
        while True:
            c = self.s[self.i]
            if c == "\\":
                buf.append(self.s[self.i + 1])
                self.i += 2
                continue
            self.i += 1
            if c == q:
                return "".join(buf)
            buf.append(c)

    def word(self):
        j = self.i
        while self.i < self.n and self.s[self.i] not in " \t\r\n,:{}[]":
            self.i += 1
        return self.s[j:self.i]

    def bare(self):
        w = self.word()
        if w == "true":
            return True
        if w == "false":
            return False
        m = re.fullmatch(r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)[bBsSlLfFdD]?", w)
        if m:
            t = m.group(1)
            return float(t) if ("." in t or "e" in t.lower() or w[-1:] in "dDfF") else int(t)
        return w


def read_snbt(path):
    with open(path, encoding="utf-8-sig") as f:
        return SNBT(f.read()).value()


# --------------------------------------------------------------- helpers --
def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def strip_fmt(text):
    """Remove Minecraft & colour codes and {image:...} junk."""
    if isinstance(text, list):
        text = " ".join(str(t) for t in text)
    text = re.sub(r"&[0-9a-fk-or]", "", str(text))
    return text.replace("\\&", "&").strip()


def item_of(obj):
    """Return a readable item id from a task/reward item field."""
    if obj is None:
        return None
    if isinstance(obj, str):
        return obj
    iid = obj.get("id", "")
    comps = obj.get("components", {}) or {}
    if iid == "ftbfiltersystem:smart_filter":
        f = comps.get("ftbfiltersystem:filter", "")
        m = re.search(r"item_tag\(([^)]+)\)", f)
        if m:
            return "#" + m.group(1)
        m = re.search(r"item\(([^)]+)\)", f)
        if m:
            return m.group(1)
        return "filter:" + f[:80]
    return iid


# ------------------------------------------------------------------ mods --
def scan_lang(z, jar, items, entry, depth=0):
    """Collect named items/blocks from every en_us.json in a jar and its nested jars."""
    import io
    for n in z.namelist():
        m = re.fullmatch(r"assets/([^/]+)/lang/en_us\.json", n)
        if m:
            try:
                lang = json.loads(z.read(n).decode("utf-8-sig", "replace"))
            except Exception:
                continue
            for k, v in lang.items():
                km = re.fullmatch(r"(item|block)\.([a-z0-9_\-]+)\.([a-z0-9_/\-]+)", k)
                if km and isinstance(v, str):
                    iid = km.group(2) + ":" + km.group(3)
                    items.setdefault(iid, {"name": v, "kind": km.group(1), "jar": jar})
            continue
        # every item has an item model, named or not (some mods ship no lang keys)
        m = re.fullmatch(r"assets/([^/]+)/models/item/([a-z0-9_/\-.]+)\.json", n)
        if m:
            items.setdefault(m.group(1) + ":" + m.group(2), {"name": None, "kind": "model", "jar": jar})
        elif depth < 2 and n.startswith("META-INF/jarjar/") and n.endswith(".jar"):
            try:
                with zipfile.ZipFile(io.BytesIO(z.read(n))) as nz:
                    for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                        if toml in nz.namelist():
                            t = nz.read(toml).decode("utf-8", "replace")
                            entry.setdefault("nested_mod_ids", []).extend(
                                re.findall(r'(?m)^\s*modId\s*=\s*"([^"]+)"', t))
                    scan_lang(nz, jar, items, entry, depth + 1)
            except zipfile.BadZipFile:
                pass


def read_mods(inst):
    mods = []
    mi = os.path.join(inst, "minecraftinstance.json")
    addons = {}
    if os.path.exists(mi):
        with open(mi, encoding="utf-8") as f:
            d = json.load(f)
        for a in d.get("installedAddons", []):
            fn = (a.get("installedFile") or {}).get("fileNameOnDisk") or a.get("fileNameOnDisk")
            addons[fn] = a
    mod_dir = os.path.join(inst, "mods")
    items = {}
    for fn in sorted(os.listdir(mod_dir)):
        if not (fn.endswith(".jar") or fn.endswith(".jar.disabled")):
            continue
        path = os.path.join(mod_dir, fn)
        a = addons.get(fn, {})
        entry = {
            "file": fn,
            "enabled": not fn.endswith(".disabled"),
            "curse_name": a.get("name"),
            "curse_id": a.get("addonID"),
            "url": a.get("webSiteURL"),
            "mod_ids": [],
            "display": None,
            "version": None,
        }
        try:
            with zipfile.ZipFile(path) as z:
                names = set(z.namelist())
                for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                    if toml in names:
                        t = z.read(toml).decode("utf-8", "replace")
                        entry["mod_ids"] = re.findall(r'(?m)^\s*modId\s*=\s*"([^"]+)"', t)
                        dn = re.search(r'(?m)^\s*displayName\s*=\s*"([^"]+)"', t)
                        ver = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', t)
                        entry["display"] = dn.group(1) if dn else None
                        entry["version"] = ver.group(1) if ver else None
                        break
                if not entry["version"] and "META-INF/MANIFEST.MF" in names:
                    mf = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
                    m = re.search(r"Implementation-Version:\s*(\S+)", mf)
                    if m:
                        entry["version"] = m.group(1)
                # items/blocks from en_us lang files, including mods nested in jar-in-jar
                scan_lang(z, fn, items, entry)
        except zipfile.BadZipFile:
            entry["error"] = "bad zip"
        if entry["version"] and "${" in entry["version"]:
            entry["version"] = None
        mods.append(entry)
    return mods, items


# ---------------------------------------------------------------- quests --
def read_quests(inst):
    qdir = os.path.join(inst, "config", "ftbquests", "quests")
    if not os.path.isdir(qdir):
        return None
    # lang is either one file (lang/en_us.snbt) or split (lang/en_us/**.snbt)
    lang = {}
    lp = os.path.join(qdir, "lang", "en_us.snbt")
    if os.path.exists(lp):
        lang.update(read_snbt(lp))
    ld = os.path.join(qdir, "lang", "en_us")
    if os.path.isdir(ld):
        for dp, _, fns in os.walk(ld):
            for fn in sorted(fns):
                if fn.endswith(".snbt"):
                    for k, v in read_snbt(os.path.join(dp, fn)).items():
                        lang.setdefault(k, v)
    groups = {}
    gp = os.path.join(qdir, "chapter_groups.snbt")
    if os.path.exists(gp):
        for g in read_snbt(gp).get("chapter_groups", []):
            groups[g["id"]] = strip_fmt(lang.get("chapter_group.%s.title" % g["id"], g.get("title", "")))
    tables = {}
    tdir = os.path.join(qdir, "reward_tables")
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if not fn.endswith(".snbt"):
                continue
            t = read_snbt(os.path.join(tdir, fn))
            tid = str(t.get("id", "")).upper()
            tables[tid] = {
                "id": tid,
                "file": fn,
                "title": strip_fmt(lang.get("reward_table.%s.title" % tid, t.get("title", fn))),
                "loot_size": t.get("loot_size"),
                "items": [item_of(r.get("item")) for r in t.get("rewards", []) if r.get("item")],
            }

    def table_name(raw):
        try:
            hexid = "%016X" % (int(raw) & 0xFFFFFFFFFFFFFFFF)
        except (TypeError, ValueError):
            hexid = str(raw).upper()
        return tables[hexid]["title"] if hexid in tables else hexid

    chapters, quests = [], []
    cdir = os.path.join(qdir, "chapters")
    for fn in sorted(os.listdir(cdir)):
        if not fn.endswith(".snbt"):
            continue
        c = read_snbt(os.path.join(cdir, fn))
        cid = c.get("id")
        ctitle = strip_fmt(lang.get("chapter.%s.title" % cid, c.get("title", c.get("filename", fn))))
        group = groups.get(c.get("group", ""), "")
        qs = c.get("quests", [])
        chapters.append({"file": fn, "id": cid, "title": ctitle, "group": group, "quest_count": len(qs)})
        for q in qs:
            qid = q.get("id")
            tasks, task_types = [], []
            for t in q.get("tasks", []):
                tt = t.get("type", "")
                task_types.append(tt)
                if tt == "item":
                    tasks.append(item_of(t.get("item")))
                elif tt in ("kill",):
                    tasks.append("kill " + str(t.get("entity", "")))
                elif tt in ("dimension", "biome", "structure"):
                    tasks.append("%s %s" % (tt, t.get(tt, t.get("structure", ""))))
                elif tt == "advancement":
                    tasks.append("adv " + str(t.get("advancement", "")))
                elif tt == "observation":
                    tasks.append("observe " + str(t.get("to_observe", "")))
                elif tt == "fluid":
                    tasks.append("fluid " + str(t.get("fluid", "")))
            rewards = []
            for r in q.get("rewards", []):
                rt = r.get("type", "")
                if rt == "item":
                    rewards.append(item_of(r.get("item")))
                elif rt in ("random", "loot", "choice"):
                    rewards.append("%s: %s" % (rt, table_name(r.get("table_id", ""))))
            title = lang.get("quest.%s.title" % qid, q.get("title"))
            title_src = "lang"
            if not title:
                title = next((x for x in tasks if x), "") or ""
                title_src = "first task"
            quests.append({
                "id": qid,
                "chapter_id": cid,
                "chapter": ctitle,
                "chapter_file": fn,
                "group": group,
                "title": strip_fmt(title),
                "title_src": title_src,
                "subtitle": strip_fmt(lang.get("quest.%s.quest_subtitle" % qid, "")),
                "desc": strip_fmt(lang.get("quest.%s.quest_desc" % qid, ""))[:400],
                "task_types": task_types,
                "tasks": [x for x in tasks if x],
                "rewards": [x for x in rewards if x],
                "deps": q.get("dependencies", []),
                "optional": bool(q.get("optional", False)),
            })
    return {"chapters": chapters, "quests": quests, "reward_tables": list(tables.values())}


# ------------------------------------------------------- file fingerprints --
def fingerprint(inst, sub, exts=None):
    root = os.path.join(inst, sub)
    out = {}
    if not os.path.isdir(root):
        return out
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if exts and not fn.lower().endswith(exts):
                continue
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, inst).replace("\\", "/")] = sha1(p)
    return out


def main():
    inst, short, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    info = {"short": short, "folder": inst}
    mp = os.path.join(inst, "manifest.json")
    if os.path.exists(mp):
        with open(mp, encoding="utf-8") as f:
            m = json.load(f)
        info.update(name=m.get("name"), version=m.get("version"),
                    mc=m["minecraft"]["version"],
                    loader=m["minecraft"]["modLoaders"][0]["id"])
    mods, items = read_mods(inst)
    data = {
        "info": info,
        "mods": mods,
        "items": items,
        "quests": read_quests(inst),
        "kubejs": fingerprint(inst, "kubejs", (".js", ".json", ".ts", ".txt", ".toml")),
        "config": fingerprint(inst, "config", (".toml", ".json", ".json5", ".cfg", ".snbt", ".txt", ".yml", ".yaml")),
        "defaultconfigs": fingerprint(inst, "defaultconfigs"),
    }
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, short + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    q = data["quests"] or {"chapters": [], "quests": []}
    print("%s %s %s | mods %d | items %d | chapters %d | quests %d | kubejs files %d -> %s" % (
        info.get("name"), info.get("version"), info.get("loader"), len(mods), len(items),
        len(q["chapters"]), len(q["quests"]), len(data["kubejs"]), out))


if __name__ == "__main__":
    main()
