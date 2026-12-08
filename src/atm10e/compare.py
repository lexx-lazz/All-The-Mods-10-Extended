"""Build a comparison workbook from JSON files made by pack_extract.py.

usage: python pack_compare.py <out.xlsx> <label>=<file.json> [<label>=<file.json> ...]
"""
import json
import sys
from collections import OrderedDict

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

GREEN = PatternFill("solid", fgColor="C6EFCE")
RED = PatternFill("solid", fgColor="FFC7CE")
YELLOW = PatternFill("solid", fgColor="FFEB9C")
GREY = PatternFill("solid", fgColor="D9D9D9")
HEAD = PatternFill("solid", fgColor="305496")
BOLD_W = Font(bold=True, color="FFFFFF")
YES, NO = "✔", "✘"


def load(args):
    packs = OrderedDict()
    for a in args:
        label, path = a.split("=", 1)
        with open(path, encoding="utf-8") as f:
            packs[label] = json.load(f)
    return packs


def status(present, labels):
    if len(present) == len(labels):
        return "In all %d" % len(labels)
    if len(present) == 1:
        return "Only " + present[0]
    missing = [l for l in labels if l not in present]
    return "Missing from " + ", ".join(missing)


class Sheet:
    def __init__(self, wb, title, headers, widths):
        self.ws = wb.create_sheet(title)
        self.ws.freeze_panes = "A2"
        for i, w in enumerate(widths, 1):
            self.ws.column_dimensions[get_column_letter(i)].width = w
        self.ncol = len(headers)
        row = []
        for h in headers:
            c = WriteOnlyCell(self.ws, value=h)
            c.fill, c.font = HEAD, BOLD_W
            c.alignment = Alignment(wrap_text=True, vertical="center")
            row.append(c)
        self.ws.append(row)
        self.rows = 1

    def add(self, values):
        row = []
        for v in values:
            c = WriteOnlyCell(self.ws, value=v)
            if v == YES:
                c.fill = GREEN
            elif v == NO:
                c.fill = RED
            elif isinstance(v, str):
                if v.startswith("Only "):
                    c.fill = YELLOW
                elif v.startswith("Missing from"):
                    c.fill = RED
                elif v.startswith("In all"):
                    c.fill = GREEN
                elif v.startswith("DIFFERENT"):
                    c.fill = YELLOW
            row.append(c)
        self.ws.append(row)
        self.rows += 1

    def finish(self):
        self.ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(self.ncol), max(self.rows, 2))


def mod_key(m):
    if m.get("curse_id"):
        return "cf:%s" % m["curse_id"]
    if m.get("mod_ids"):
        return "mod:" + m["mod_ids"][0]
    return "file:" + m["file"]


def main():
    out = sys.argv[1]
    packs = load(sys.argv[2:])
    L = list(packs)
    wb = Workbook(write_only=True)

    # every item name we know of, and which namespaces (mod ids) each pack loads
    names = {}
    for d in packs.values():
        for iid, v in d["items"].items():
            names.setdefault(iid, v["name"])
    namespaces = {l: {mid for m in d["mods"] for mid in m["mod_ids"]} | {"minecraft"} for l, d in packs.items()}

    def exists(label, iid):
        if iid in packs[label]["items"]:
            return YES
        ns = iid.split(":")[0]
        return "mod loaded" if ns in namespaces[label] else NO

    # ------------------------------------------------------------- Summary
    s = Sheet(wb, "Summary", ["", *L], [34] + [26] * len(L))
    info = lambda k: [packs[l]["info"].get(k) for l in L]
    s.add(["Pack name", *info("name")])
    s.add(["Pack version", *info("version")])
    s.add(["Minecraft", *info("mc")])
    s.add(["Loader", *info("loader")])
    s.add(["Mods", *[len(packs[l]["mods"]) for l in L]])
    s.add(["Named items + blocks", *[len(packs[l]["items"]) for l in L]])
    s.add(["Quest chapters", *[len(packs[l]["quests"]["chapters"]) for l in L]])
    s.add(["Quests", *[len(packs[l]["quests"]["quests"]) for l in L]])
    s.add(["Reward tables", *[len(packs[l]["quests"]["reward_tables"]) for l in L]])
    s.add(["KubeJS files", *[len(packs[l]["kubejs"]) for l in L]])
    s.add([])
    s.add(["How to read this workbook"])
    for line in [
        "Every sheet has filters on the header row. Filter the Status column for 'Only X' or 'Missing from X'.",
        "Mods: matched by CurseForge project ID. Version columns show the version in each pack (blank = not in pack).",
        "Chapters / Quests: matched by FTB Quests internal ID, which these packs share because they were built from the same quest book.",
        "Quests 'Changed in' = the quest exists in several packs but its tasks or rewards differ.",
        "Quest Items: every item a quest asks for or gives. 'mod loaded' = the item's mod is in that pack but the item has no name",
        "   in the mod's language file (generated items like seeds, glyphs, modules) - it almost certainly exists.",
        "All Items: named items/blocks read from each mod's language file. Generated items are missing from this list.",
        "KubeJS / Configs: letters A/B/C mark file content. Same letter = identical file; different letters = edited.",
        "Decision / Notes columns are blank for you to fill in.",
    ]:
        s.add([line])
    s.finish()

    # ---------------------------------------------------------------- Mods
    mods = OrderedDict()
    for l, d in packs.items():
        for m in d["mods"]:
            e = mods.setdefault(mod_key(m), {"m": m, "v": {}})
            e["v"][l] = m.get("version") or m["file"]
    s = Sheet(wb, "Mods", ["Mod", "Mod IDs", "Status", *["%s version" % l for l in L],
                           "Versions differ", "CurseForge", "Decision", "Notes"],
              [38, 28, 26] + [22] * len(L) + [10, 50, 14, 30])
    for k, e in sorted(mods.items(), key=lambda kv: (kv[1]["m"].get("curse_name") or kv[1]["m"]["display"] or kv[1]["m"]["file"]).lower()):
        m = e["m"]
        present = [l for l in L if l in e["v"]]
        vs = {e["v"][l] for l in present}
        s.add([m.get("curse_name") or m.get("display") or m["file"], ", ".join(m["mod_ids"]),
               status(present, L), *[e["v"].get(l, "") for l in L],
               "yes" if len(vs) > 1 else "", m.get("url") or "", "", ""])
    s.finish()

    # ------------------------------------------------------------ Chapters
    chaps = OrderedDict()
    for l, d in packs.items():
        for c in d["quests"]["chapters"]:
            e = chaps.setdefault(c["id"], {"c": c, "n": {}})
            e["n"][l] = c["quest_count"]
    s = Sheet(wb, "Chapters", ["Group", "Chapter", "File", "Status", *["%s quests" % l for l in L], "Decision", "Notes"],
              [22, 34, 34, 26] + [12] * len(L) + [14, 30])
    for cid, e in sorted(chaps.items(), key=lambda kv: (kv[1]["c"]["group"], kv[1]["c"]["title"])):
        c = e["c"]
        present = [l for l in L if l in e["n"]]
        s.add([c["group"] or "(no group)", c["title"], c["file"], status(present, L),
               *[e["n"].get(l, "") for l in L], "", ""])
    s.finish()

    # -------------------------------------------------------------- Quests
    quests = OrderedDict()
    for l, d in packs.items():
        for q in d["quests"]["quests"]:
            quests.setdefault(q["id"], {})[l] = q
    s = Sheet(wb, "Quests", ["Group", "Chapter", "Quest", "Status", *L, "Changed in",
                             "Tasks", "Rewards", "Task types", "Description", "Quest ID", "Decision", "Notes"],
              [18, 26, 36, 26] + [8] * len(L) + [24, 50, 40, 14, 60, 18, 14, 30])
    chap_order = {cid: i for i, cid in enumerate(chaps)}
    for qid, per in sorted(quests.items(), key=lambda kv: (
            next(iter(kv[1].values()))["group"], next(iter(kv[1].values()))["chapter"], kv[0])):
        present = [l for l in L if l in per]
        ref = per[present[0]]
        sig = lambda q: (tuple(q["tasks"]), tuple(q["rewards"]))
        base = sig(ref)
        changed = [l for l in present[1:] if sig(per[l]) != base]
        changed_txt = ""
        if changed:
            changed_txt = "DIFFERENT: " + "; ".join(
                "%s tasks=%s rewards=%s" % (l, ", ".join(per[l]["tasks"]), ", ".join(per[l]["rewards"]))
                for l in changed)
        s.add([ref["group"] or "(no group)", ref["chapter"], ref["title"], status(present, L),
               *[YES if l in per else NO for l in L], changed_txt,
               ", ".join(ref["tasks"]), ", ".join(ref["rewards"]),
               ", ".join(sorted(set(ref["task_types"]))), ref["desc"], qid, "", ""])
    s.finish()

    # --------------------------------------------------------- Quest items
    qitems = OrderedDict()
    for l, d in packs.items():
        for q in d["quests"]["quests"]:
            for kind, lst in (("task", q["tasks"]), ("reward", q["rewards"])):
                for iid in lst:
                    if ":" not in iid or " " in iid or iid.startswith(("random:", "loot:", "choice:", "filter:")):
                        continue
                    e = qitems.setdefault(iid, {"uses": {}, "kinds": set()})
                    e["uses"][l] = e["uses"].get(l, 0) + 1
                    e["kinds"].add(kind)
    s = Sheet(wb, "Quest Items", ["Item ID", "Name", "Mod", "Used as", *["used in %s quests" % l for l in L],
                                  *["exists in %s" % l for l in L], "Problem"],
              [44, 34, 22, 12] + [12] * len(L) + [13] * len(L) + [40])
    for iid, e in sorted(qitems.items()):
        if iid.startswith("#"):
            ex = ["tag"] * len(L)
        else:
            ex = [exists(l, iid) for l in L]
        problem = [l for l, x in zip(L, ex) if x == NO]
        s.add([iid, names.get(iid, ""), iid.lstrip("#").split(":")[0], "/".join(sorted(e["kinds"])),
               *[e["uses"].get(l, "") for l in L], *ex,
               ("not in " + ", ".join(problem)) if problem else ""])
    s.finish()

    # ------------------------------------------------------- Reward tables
    tabs = OrderedDict()
    for l, d in packs.items():
        for t in d["quests"]["reward_tables"]:
            tabs.setdefault(t["id"], {})[l] = t
    s = Sheet(wb, "Reward Tables", ["Table", "Status", *["%s items" % l for l in L], "Changed in", "Items", "Table ID"],
              [40, 26] + [10] * len(L) + [30, 80, 18])
    for tid, per in sorted(tabs.items(), key=lambda kv: next(iter(kv[1].values()))["title"]):
        present = [l for l in L if l in per]
        ref = per[present[0]]
        changed = [l for l in present[1:] if per[l]["items"] != ref["items"]]
        s.add([ref["title"].replace(".snbt", ""), status(present, L),
               *[len(per[l]["items"]) if l in per else "" for l in L],
               ("DIFFERENT: " + ", ".join(changed)) if changed else "",
               ", ".join(ref["items"]), tid])
    s.finish()

    # ------------------------------------------------------ file diff sheets
    def file_sheet(title, key):
        files = OrderedDict()
        for l, d in packs.items():
            for sect in key:
                for p, h in d[sect].items():
                    files.setdefault(p, {})[l] = h
        s = Sheet(wb, title, ["Path", "Folder", "Status", *L, "Content"], [80, 26, 26] + [8] * len(L) + [26])
        for p, per in sorted(files.items()):
            present = [l for l in L if l in per]
            letters, cells = {}, []
            for l in L:
                if l in per:
                    letters.setdefault(per[l], "ABC"[len(letters)] if len(letters) < 3 else "?")
                    cells.append(letters[per[l]])
                else:
                    cells.append("")
            content = "identical" if len(letters) == 1 else "DIFFERENT"
            parts = p.split("/")
            s.add([p, "/".join(parts[:2]) if len(parts) > 2 else parts[0], status(present, L), *cells,
                   content if len(present) > 1 else ""])
        s.finish()

    file_sheet("KubeJS", ["kubejs"])
    file_sheet("Configs", ["config", "defaultconfigs"])

    # ------------------------------------------------------------ All items
    allitems = OrderedDict()
    for l, d in packs.items():
        for iid in d["items"]:
            allitems.setdefault(iid, set()).add(l)
    s = Sheet(wb, "All Items", ["Item ID", "Name", "Mod", "Kind", "Status", *L], [48, 40, 24, 8, 26] + [8] * len(L))
    for iid in sorted(allitems):
        present = [l for l in L if l in allitems[iid]]
        v = packs[present[0]]["items"][iid]
        s.add([iid, v["name"], iid.split(":")[0], v["kind"], status(present, L),
               *[YES if l in allitems[iid] else NO for l in L]])
    s.finish()

    wb.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
