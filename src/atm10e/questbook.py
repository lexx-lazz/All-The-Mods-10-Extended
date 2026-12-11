"""Build the ATM10E FTB quest book from the three source packs' books.

ATM10's book is the base. Chapters only Aeronautics or All the Mons have are added whole
(file copied byte for byte). Chapters all share by ID get the quests the other packs
added, unless listed in SKIP_QUESTS. Then the ATM10E-specific edits: Excessive Utilities
swaps become "either item" tasks, the Extended ATM Star quests, Cobblemon's start linked to
chapter 1. Output: pack/overrides/config/ftbquests/quests with one lang/en_us.snbt.
"""
import glob
import os
import re
import shutil

from . import settings, snbt

QDIR = os.path.join("config", "ftbquests", "quests")
OUT = os.path.join(settings.PACK, "overrides", QDIR)


# ------------------------------------------------------------------ load --
class Book:
    def __init__(self, label, inst):
        self.label = label
        self.root = os.path.join(inst, QDIR)
        self.chapters = {}  # id -> {"file", "data", "path"}
        for p in sorted(glob.glob(os.path.join(self.root, "chapters", "*.snbt"))):
            d = snbt.load(p)
            self.chapters[d["id"]] = {"file": os.path.basename(p), "data": d, "path": p}
        self.groups = snbt.load(os.path.join(self.root, "chapter_groups.snbt"))["chapter_groups"]
        self.tables = {}
        for p in sorted(glob.glob(os.path.join(self.root, "reward_tables", "*.snbt"))):
            d = snbt.load(p)
            self.tables[d["id"]] = {"file": os.path.basename(p), "data": d, "path": p}
        self.data = snbt.load(os.path.join(self.root, "data.snbt"))
        self.lang = load_lang(os.path.join(self.root, "lang"), "en_us")
        self.quests = {}  # quest id -> (chapter id, quest)
        for cid, c in self.chapters.items():
            for q in c["data"].get("quests", []):
                self.quests[q["id"]] = (cid, q)

    def title(self, q):
        t = self.lang.get("quest.%s.title" % q["id"])
        if t:
            return strip(t)
        for task in q.get("tasks", []):
            t = self.lang.get("task.%s.title" % task["id"])
            if t:
                return strip(t)
            if "item" in task:
                return item_id(task["item"]) or "?"
            for k in ("entity", "dimension", "structure", "advancement", "biome", "stat", "observe_type"):
                if k in task:
                    return "%s %s" % (task.get("type"), task[k])
            return task.get("type", "?")
        return "?"


def load_lang(lang_dir, locale):
    """One locale's keys: the single <locale>.snbt, then the split folder on top
    (what ftbquestslangsplitter merges at launch; *.snbt_merged are its renamed parts)."""
    out = {}
    single = os.path.join(lang_dir, locale + ".snbt")
    if os.path.exists(single):
        out.update(snbt.load(single))
    for p in sorted(glob.glob(os.path.join(lang_dir, locale, "**", "*.snbt*"), recursive=True)):
        if p.endswith((".snbt", ".snbt_merged")):
            out.update(snbt.load(p))
    return out


def strip(t):
    if isinstance(t, list):
        t = " ".join(t)
    return re.sub(r"&[0-9a-fk-or]", "", str(t)).replace("\\&", "&").strip()


def item_id(it):
    if isinstance(it, str):
        return it
    if isinstance(it, dict):
        f = (it.get("components") or {}).get("ftbfiltersystem:filter")
        if f:
            return "filter:" + f
        return it.get("id")
    return None


def load_all():
    s = settings.load()
    return {label: Book(label, inst) for label, inst in s["sources"].items()}


# ---------------------------------------------------------------- survey --
def survey():
    """Print, per chapter shared by ID, the quests Aeronautics / All the Mons have that
    ATM10 does not, and ATM10 quests whose tasks they changed."""
    books = load_all()
    base = books["ATM10"]
    for label in ("Aeronautics", "AllTheMons"):
        b = books[label]
        print("\n################ %s" % label)
        for cid, c in b.chapters.items():
            if cid not in base.chapters:
                print("\n== NEW CHAPTER %s %s (%d quests) group=%s" % (
                    c["file"], strip(b.lang.get("chapter.%s.title" % cid, "")),
                    len(c["data"].get("quests", [])), c["data"].get("group")))
                continue
            bq = {q["id"]: q for q in base.chapters[cid]["data"].get("quests", [])}
            extra = [q for q in c["data"].get("quests", []) if q["id"] not in bq]
            if not extra:
                continue
            print("\n== %s %s: +%d" % (c["file"], strip(base.lang.get("chapter.%s.title" % cid, "")), len(extra)))
            for q in extra:
                deps = q.get("dependencies", [])
                dep_ok = ["%s%s" % (d, "" if d in base.quests else "(new)" if d in b.quests else "(missing)")
                          for d in deps]
                items = [item_id(t.get("item")) or t.get("type") for t in q.get("tasks", [])]
                print("  %s  %-38s x=%s y=%s deps=%s tasks=%s" % (
                    q["id"], b.title(q)[:38], q.get("x"), q.get("y"), dep_ok, items))


# ------------------------------------------------------------- decisions --
# Whole chapters added from a side pack (file name in that pack)
ADD_CHAPTERS = {
    "Aeronautics": ["aeronautics.snbt", "aeronautics_addons.snbt", "excessive_utilities.snbt", "enderio.snbt"],
    "AllTheMons": ["getting_started.snbt", "evolution.snbt", "catch_em_all.snbt", "legendaries.snbt",
                   "allthemodium_cobblemon.snbt", "mega_showdown.snbt", "paradox.snbt", "ultra_beasts.snbt",
                   "intro.snbt", "atm_team.snbt", "bdsp_wip.snbt", "content_creators.snbt", "radical_red.snbt",
                   "unbound.snbt", "poke_farming.snbt", "productive_farming.snbt",
                   "the_pika_star_009BBEA41077ED01.snbt"],
}

# Side-pack quests in shared chapters that are NOT carried over, with the reason
SKIP_QUESTS = {
    # Aeronautics: its copy of ATM10's hidden licence-notice quest in each chapter
    **{q: "duplicate licence notice" for q in (
        "2DA135EDD655B095", "3C84621C74AF5080", "396CFD3042B77917", "7AAC523E4168C246", "10E70F49C2115F93",
        "61C55C45F09EDC46", "2907724624B34A66", "3B376D18E5A2D2A2", "109E21940AC25CFC", "287A8DE4506FD9C4",
        "5375A9856F9FC602", "7C9AC7526D299054")},
    # Aeronautics swapped an ATM Star part for Ender IO; ATM10E uses ATM10's star recipe
    "25DF42B99D658884": "Aeronautics star part", "4069785E5822068C": "Aeronautics star part",
    # All the Mons' own ATM Star recipe parts; ATM10E uses ATM10's (Master Ball is kept)
    "75206FB2D4AA534A": "All the Mons star part", "4D2A93D9B246F961": "All the Mons star part",
    "4D660BB94FD3D1D4": "All the Mons star part", "61185D546A8F9EBD": "All the Mons star part",
    "233AFC56C01A3EEC": "All the Mons star part", "197AC6B76C28E63B": "All the Mons star part",
    "08EC6BAB5CC07513": "All the Mons creative-chapter crafter step",
}
# All the Mons' own chapter 1 ("New Beginning") is not used: ATM10's chapter 1 is the start
SKIP_CHAPTER_ADDITIONS = {("AllTheMons", "mainquestline_part_1.snbt"): "ATM10's chapter 1 is the start"}

# The 10 quests Aeronautics re-pointed at Excessive Utilities: the task accepts either.
# quest id -> (task index in ATM10's quest, extra filter terms, task title)
EITHER = {
    "346860B8EBC4C28C": (0, ["item(excessive_utilities:magmatic_generator)"], None),
    "5792CC9E3AFAB229": (0, ["item(excessive_utilities:survivalist_generator)",
                             "item(excessive_utilities:furnace_generator)"], "Copper, Survivalist or Furnace Generator"),
    "5869E198DA416346": (0, ["item(excessive_utilities:opinium_core)"], "Antimatter Pellet or Opinium Core"),
    "4CB488E5CF10F3A4": (0, ["item(excessive_utilities:rainbow_generator)"], "64x Netherstar Generator or Rainbow Generator"),
    "263C9A0FC04472AB": (0, ["item(excessive_utilities:heated_redstone_generator)"], "64x Magmatic Generator or Heated Redstone Generator"),
    "59EC02C1FBCF14EA": (0, ["item(excessive_utilities:ender_quarry_fortune_three_upgrade)"], "Ender Generator or Ender Quarry Fortune III Upgrade"),
    "4B12425E74C5E511": (0, ["item(excessive_utilities:explosive_generator)"], "Explosive Mycelial Generator or Explosive Generator"),
    "0BB42C5861B22D32": (0, ["item(excessive_utilities:rainbow_generator)"], "Mycelial Reactor or Rainbow Generator"),
    "72DB967E59EEA729": (0, "from Aeronautics", "Any Glassential or Excessive Utilities glass"),
    "538186D01429F05F": (3, ["item(excessive_utilities:flat_transfer_node_items)"], "Transfer Labels or a Flat Item Transfer Node"),
    # Aeronautics and All the Mons added this Ender IO seed quest under the same id with two names
    "787E714014EC2C02": (0, ["item(mysticalagriculture:conductive_alloy_seeds)"], "Copper Alloy or Conductive Alloy Seeds"),
}

# Item ids ATM10's own book still uses that its mods renamed (Eternal Starlight 0.9).
# None drops the id from an "any of" filter.
RENAMED = {
    "eternal_starlight:swamp_silver_sword": "eternal_starlight:deepsilver_sword",
    "eternal_starlight:swamp_silver_block": "eternal_starlight:deepsilver_block",
    "eternal_starlight:starlight_mangrove_log": None,
}

STAR_QUEST = "05850541675B2493"
MASTER_BALL_QUEST = "47E35A6182A87276"   # All the Mons' chapter 3 quest, moved into Chapter 6
WELCOME_QUEST = "5CF320E9C4C1B1E1"       # ATM10 chapter 1 root
COBBLEMON_ROOT = "270BEFADE842144B"      # All the Mons "Getting Started" root
GROUP_CREATE = "345801DAE9BD6E39"        # Aeronautics' "Create" group
GROUP_ORDER = ["2084F3F6FB861C5B", "52E24F4D0DDFF37E", "21FB9D458E942C6D", GROUP_CREATE,
               "15E5B587D291A4AA", "1AC60211DE7427FC", "3D4E23B1100491AB", "6614EE2378B8AFB9",
               "2B51AC12041E3F89", "6700DB960E16A321", "49AECADBA9E79A3B", "02FE661031A105D8",
               "5A4775CCD6D26C80"]
# chapter file -> (group, order_index) for chapters ATM10E moves or re-orders
PLACE = {
    "create.snbt": (GROUP_CREATE, 0), "create_addons.snbt": (GROUP_CREATE, 1),
    "aeronautics.snbt": (GROUP_CREATE, 2), "aeronautics_addons.snbt": (GROUP_CREATE, 3),
    "the_pika_star_009BBEA41077ED01.snbt": ("2084F3F6FB861C5B", 3),    # Chapter 4
    "achapter_2r_6the_atm_star.snbt": ("2084F3F6FB861C5B", 6),         # Creative, Chapter 7
}                                                                      # (Chapters 5, 6 are orders 4, 5)


# ----------------------------------------------------------------- helpers --
HEX = re.compile(r"^[0-9A-F]{16}$")


def new_id(name, used):
    """Stable 16-hex id for an ATM10E object, unique within the book."""
    import hashlib
    n = 0
    while True:
        h = hashlib.sha1(("atm10e:%s:%d" % (name, n)).encode()).hexdigest()[:16].upper()
        h = "%X" % (int(h[0], 16) & 7) + h[1:]   # keep it a positive long
        if h not in used:
            used.add(h)
            return h
        n += 1


def walk_ids(obj, out):
    if isinstance(obj, dict):
        v = obj.get("id")
        if isinstance(v, str) and HEX.match(v):
            out.append(v)
        for x in obj.values():
            walk_ids(x, out)
    elif isinstance(obj, list):
        for x in obj:
            walk_ids(x, out)
    return out


def num(v):
    return float(v.value) if isinstance(v, snbt.Num) else float(v or 0)


def _size(q):
    return num(q.get("size", snbt.Num("1.0d"))) or 1.0


def _layout(chapter, skip=()):
    """Quests as circles and images as boxes, for overlap tests."""
    qs = [(num(q.get("x")), num(q.get("y")), _size(q)) for q in chapter.get("quests", []) if not any(q is s for s in skip)]
    ims = [(num(i.get("x")), num(i.get("y")), num(i.get("width")) / 2, num(i.get("height")) / 2)
           for i in chapter.get("images", [])]
    return qs, ims


def _quest_free(qs, ims, x, y, size):
    r = size / 2
    if any(abs(x - ix) < hw + r * 0.7 and abs(y - iy) < hh + r * 0.7 for ix, iy, hw, hh in ims):
        return False
    return all(((x - ox) ** 2 + (y - oy) ** 2) ** 0.5 >= (size + os_) / 2 for ox, oy, os_ in qs)


def _image_free(qs, x, y, hw, hh):
    return all(not (abs(x - ox) < hw + s / 2 * 0.7 and abs(y - oy) < hh + s / 2 * 0.7) for ox, oy, s in qs)


def _offsets(step=0.5, rings=80):
    for r in range(rings):
        ring = [(dx * step, dy * step) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
                if max(abs(dx), abs(dy)) == r]
        ring.sort(key=lambda p: (p[0] ** 2 + p[1] ** 2, p[1], p[0]))
        yield from ring


def place_block(chapter, quests, images=()):
    """Shift a group of new quests (and their images) as one block, keeping their layout,
    by the smallest offset that overlaps nothing already in the chapter. Returns it."""
    qs, ims = _layout(chapter)
    for dx, dy in _offsets():
        if all(_quest_free(qs, ims, num(q["x"]) + dx, num(q["y"]) + dy, _size(q)) for q in quests) and \
                all(_image_free(qs, num(i["x"]) + dx, num(i["y"]) + dy, num(i["width"]) / 2, num(i["height"]) / 2)
                    for i in images):
            for o in list(quests) + list(images):
                o["x"] = snbt.Num("%sd" % (num(o["x"]) + dx))
                o["y"] = snbt.Num("%sd" % (num(o["y"]) + dy))
            return dx, dy
    raise RuntimeError("no clear area for %d quests" % len(quests))


def place_free(chapter, quest, near=None):
    """Move one quest to the nearest clear spot from near (else from where it is)."""
    qs, ims = _layout(chapter, skip=[quest])
    x0, y0 = near if near else (num(quest.get("x")), num(quest.get("y")))
    for dx, dy in _offsets():
        if _quest_free(qs, ims, x0 + dx, y0 + dy, _size(quest)):
            quest["x"], quest["y"] = snbt.Num("%sd" % (x0 + dx)), snbt.Num("%sd" % (y0 + dy))
            return True
    raise RuntimeError("no free spot for quest %s" % quest["id"])


# ------------------------------------------------------------------ build --
MAIN_GROUP = "2084F3F6FB861C5B"          # "Main Questline"
WELCOME_CHAPTER = "5B00676D79306EA2"     # ATM10's "Welcome" page, first in the book
WELCOME_HOME = "3BC0A50886A3222B"        # its "Welcome to All The Mods 10!" quest
WELCOME_LOGO = "4DCA427C4A2193B3"        # its logo image
WELCOME_DISCORD = "35330639CC2CF5EF"     # its arrow image linking to the ATM Discord
WELCOME_LICENSE = "49EDAA2F57D3BF1D"     # its invisible licence quest
LOGO = ("atm10e:textures/logo.png", 5.0, 5.6)   # made by tools/make_logo.py, 490x547
LOGO_ROTATION = "4.0d"                   # ATM10's page turns its logo 8 degrees; 4 keeps "EXTENDED" level
STAR_ALTAR_QUEST = "70CCE558E03227AB"    # Chapter 3's "Runic Star Altar" build quest
PIKA_CHAPTER = "009BBEA41077ED01"
PIKA_STAR_QUEST = "7A0693A3016549F6"     # All the Mons' "Shiny Pika Star" capstone
PATRICK_STAR_QUEST = "17542D7633FBF098"  # Chapter 3's "Patrick Star" quest
CREATIVE_CHAPTER = "792AD692F1468B1F"    # ATM10's "Chapter 4: Creative", now Chapter 7
PICS = "atm10e:textures/questpics/"      # made by tools/make_quest_art.py


def _img(iid, image, x, y, w, h, rotation="0.0d"):
    return {"height": snbt.Num(h), "id": iid, "image": image, "rotation": snbt.Num(rotation),
            "width": snbt.Num(w), "x": snbt.Num(x), "y": snbt.Num(y)}


def _item_task(name, item, used):
    return {"id": new_id(name, used), "item": {"count": snbt.Num("1"), "id": item}, "type": "item"}


# The Aeronautic Core's components: (id, name, what it gives, colour, two key ingredients with names, how-to)
CORE_PARTS = [
    ("levitation_matrix", "Levitation Matrix", "lift", "&d", [
        ("aeronautics:pearlescent_levitite", "Pearlescent Levitite"),
        ("aeronautics:gyroscopic_propeller_bearing", "Gyroscopic Propeller Bearing")],
     "8 &dPearlescent Levitite&r and 4 &bGyroscopic Propeller Bearings&r round &eAllthemodium&r plates and a block."),
    ("stabilizer_array", "Gyro Stabilizer Array", "stability", "&e", [
        ("simulated:gyroscopic_mechanism", "Gyroscopic Mechanism"),
        ("aeroworks:stepper_servo", "Stepper Servo")],
     "8 &bGyroscopic Mechanisms&r, 4 &bGyroscopes&r, 4 &bStepper Servos&r and 4 &bGimbal Sensors&r round a &5Vibranium&r plate."),
    ("ion_drive", "Ion Drive", "thrust", "&b", [
        ("createpropulsion:ion_thruster", "Ion Thruster"),
        ("createthrusters:propulsion_upgrade_t4", "Tier 4 Propulsion Upgrade")],
     "&bIon Thrusters&r, &bRCS Thrusters&r, 4 &bVector Thrusters&r, 2 &bTier 4 Propulsion Upgrades&r and &7Platinum&r sheets round an &dUnobtainium&r plate."),
    ("flight_computer", "Flight Computer", "guidance", "&a", [
        ("createthrusters:computation_mechanism", "Computation Mechanism"),
        ("createthrusters:advanced_navigation_table", "Advanced Navigation Table")],
     "8 &bComputation Mechanisms&r, 2 &bAdvanced Navigation Tables&r, &bAltitude&r, &bVelocity&r and &bLaser&r sensors and 2 &bControl Desks&r round a &5Vibranium-Allthemodium&r alloy ingot."),
    ("power_plant", "Power Plant", "power", "&6", [
        ("simulated:engine_assembly", "Engine Assembly"),
        ("createthrusters:industrial_motor", "Industrial Motor")],
     "&bEngine Assemblies&r, &bStirling Engines&r, &bIndustrial Motors&r, &bAlternators&r, &bAdjustable Burners&r and &bFuel Oxidizers&r round an &dUnobtainium-Allthemodium&r alloy ingot."),
]
# a pentagon, the first point on top; quests and their two ingredients further out on the same line
PENTAGON = [(0.0, -6.5), (6.25, -2.0), (3.75, 5.25), (-3.75, 5.25), (-6.25, -2.0)]


def _q(qid, x, y, size, shape, tasks, deps=None):
    q = {"id": qid, "shape": shape, "size": snbt.Num(size), "x": snbt.Num("%.2fd" % x), "y": snbt.Num("%.2fd" % y), "tasks": tasks}
    if deps:
        q["dependencies"] = deps
    return q


def aeronautic_core_chapter(lang, used, log):
    """Chapter 5: the Aeronautic Core, Aeronautics' own ATM Star. The Core in the centre, its five
    components on a pentagon, each fed by two of its key airship parts further out, and the
    recipe card below. Returns the chapter entry for build()'s `chapters`."""
    import math
    cid = new_id("chapter/aeronautic_core", used)
    core = _q(new_id("quest/aeronautic_core", used), 0, 0, "4.5d", "hexagon",
              [_item_task("task/aeronautic_core", "atm10e:aeronautic_core", used)])
    core["rewards"] = [
        {"id": new_id("reward/core_atm", used), "item": {"count": snbt.Num("1"), "id": "allthemodium:allthemodium_block"}, "type": "item"},
        {"id": new_id("reward/core_vib", used), "item": {"count": snbt.Num("1"), "id": "allthemodium:vibranium_block"}, "type": "item"},
        {"id": new_id("reward/core_unob", used), "item": {"count": snbt.Num("1"), "id": "allthemodium:unobtainium_block"}, "type": "item"},
        {"id": new_id("reward/core_xp", used), "type": "xp_levels", "xp_levels": snbt.Num("10")},
    ]
    quests, deps = [core], []
    for (pid, name, what, col, ings, how), (px, py) in zip(CORE_PARTS, PENTAGON):
        ang = math.atan2(py, px)
        ing_ids = []
        for k, (iid, iname) in enumerate(ings):
            a = ang + math.radians(-15 if k == 0 else 15)
            iq = _q(new_id("quest/core_ing_%s_%d" % (pid, k), used), round(10.5 * math.cos(a) * 4) / 4,
                    round(10.5 * math.sin(a) * 4) / 4, "1.5d", "circle",
                    [_item_task("task/core_ing_%s_%d" % (pid, k), iid, used)])
            quests.append(iq)
            ing_ids.append(iq["id"])
            lang["quest.%s.title" % iq["id"]] = iname
            lang["quest.%s.quest_desc" % iq["id"]] = [
                "A key part of the %s%s&r. The recipe viewer shows how to make it." % (col, name)]
        pq = _q(new_id("quest/core_part_" + pid, used), px, py, "2.5d", "rsquare",
                [_item_task("task/core_part_" + pid, "atm10e:" + pid, used)], ing_ids)
        pq["rewards"] = [{"id": new_id("reward/core_part_%s_xp" % pid, used), "type": "xp_levels", "xp_levels": snbt.Num("5")}]
        quests.append(pq)
        deps.append(pq["id"])
        lang["quest.%s.title" % pq["id"]] = "%s&l%s" % (col, name)
        lang["quest.%s.quest_subtitle" % pq["id"]] = "The Core's %s" % what
        lang["quest.%s.quest_desc" % pq["id"]] = [
            "In a 5 by 5 &6Mechanical Crafter&r grid: " + how,
            "",
            "The two parts linked to it are the hardest to make. The recipe viewer shows the full layout.",
        ]
    core["dependencies"] = deps
    data = {
        "default_hide_dependency_lines": False, "default_quest_shape": "", "filename": "chapter_5_aeronautic_core",
        "group": MAIN_GROUP, "icon": {"id": "atm10e:aeronautic_core"}, "id": cid,
        "images": [
            _img(new_id("image/ch5c_chapter", used), PICS + "chapter_5.png", "0.0d", "-15.75d", "12.4d", "2.0d"),
            _img(new_id("image/ch5c_title", used), PICS + "aeronautic_core_title.png", "0.0d", "-13.25d", "20.8d", "2.0d"),
            _img(new_id("image/ch5c_recipe", used), PICS + "aeronautic_core_recipe.png", "0.0d", "13.75d", "20.5d", "4.0d"),
        ],
        "order_index": snbt.Num("4"), "progression_mode": "flexible",
        "quests": quests,
    }
    lang["chapter.%s.title" % cid] = "&aChapter 5&r: &bThe Aeronautic Core"
    lang["chapter.%s.chapter_subtitle" % cid] = ["Aeronautics' own ATM Star"]
    lang["quest.%s.title" % core["id"]] = "&b&lAeronautic &f&lCore"
    lang["quest.%s.quest_subtitle" % core["id"]] = "Every airship you ever built, in one part"
    lang["quest.%s.quest_desc" % core["id"]] = [
        "&bATM10 Aeronautics&r ends here. Where ATM10 has its &6ATM Star&r, Aeronautics has the &bAeronautic Core&r.",
        "",
        "Build its five components, each from one corner of airship engineering: &dlift&r, &estability&r, "
        "&bthrust&r, &aguidance&r and &6power&r. Then join them round 4 &dUnobtainium-Vibranium Alloy&r ingots "
        "and 4 &bSmart Propellers&r in a 5 by 5 &6Mechanical Crafter&r grid.",
        "",
        "{image:atm10e:textures/questpics/aeronautic_core_recipe.png width:308 height:60 align:center}",
        "",
        "The Core is one of the five parts of the &dExtended ATM Star&r in &aChapter 6&r.",
    ]
    log.append("chapter5   %s: Aeronautic Core %s from %s" % (cid, core["id"], ", ".join(deps)))
    return {"data": data, "dirty": True, "file": "chapter_5_aeronautic_core.snbt", "src": "ATM10E"}


def extended_star_chapter(chapters, lang, used, log, core_quest):
    """Chapter 6: the Extended ATM Star at the centre, its five parts on a pentagon around it,
    the Star Altar and the recipe card below. Returns the chapter entry for build()'s `chapters`.

    All the Mons' Master Ball quest is taken out of Chapter 3 (step 2 brings it there) and
    reused here, so its id, text and rewards carry over."""
    sc, star = find_quest(chapters, STAR_QUEST)
    _, mb = find_quest(chapters, MASTER_BALL_QUEST)
    sc["data"]["quests"].remove(mb)
    sc["dirty"] = True

    cid = new_id("chapter/extended_star", used)
    centre = new_id("quest/extended_atm_star", used)

    def part(name, item, x, y, deps):
        q = {"id": new_id("quest/" + name, used), "shape": "octagon", "size": snbt.Num("2.5d"),
             "x": snbt.Num(x), "y": snbt.Num(y), "tasks": [_item_task("task/" + name, item, used)]}
        if deps:
            q["dependencies"] = deps
        return q

    # a pentagon around the star, one point per part, ATM10's own star on top
    atm = part("ext_part_atm_star", "allthetweaks:atm_star", "0.0d", "-6.5d", [STAR_QUEST])
    pika = part("ext_part_pika_star", "allthemons:shiny_pika_star", "6.25d", "-2.0d", [PIKA_STAR_QUEST])
    patrick = part("ext_part_patrick_star", "allthetweaks:patrick_star", "-6.25d", "-2.0d", [PATRICK_STAR_QUEST])
    core = part("ext_part_aeronautic_core", "atm10e:aeronautic_core", "-3.75d", "5.25d", [core_quest])
    mb["x"], mb["y"], mb["size"], mb["shape"] = snbt.Num("3.75d"), snbt.Num("5.25d"), snbt.Num("2.5d"), "octagon"
    parts = [atm, patrick, pika, core, mb]
    final = {"id": centre, "shape": "pentagon", "size": snbt.Num("5.0d"), "icon_scale": snbt.Num("1.1d"),
             "x": snbt.Num("0.0d"), "y": snbt.Num("0.0d"), "dependencies": [q["id"] for q in parts],
             "tasks": [_item_task("task/extended_atm_star", "atm10e:extended_atm_star", used)],
             "rewards": [{"id": new_id("reward/extended_star_xp", used), "type": "xp_levels", "xp_levels": snbt.Num("100")}]}
    data = {
        "default_hide_dependency_lines": False, "default_quest_shape": "", "filename": "chapter_6_extended_star",
        "group": MAIN_GROUP, "icon": {"id": "atm10e:extended_atm_star"}, "id": cid,
        "images": [
            _img(new_id("image/ch5_chapter", used), PICS + "chapter_6.png", "0.0d", "-12.25d", "12.4d", "2.0d"),
            _img(new_id("image/ch5_title", used), PICS + "extended_star_title.png", "0.0d", "-9.75d", "18.4d", "2.0d"),
            _img(new_id("image/ch5_recipe", used), PICS + "extended_star_recipe.png", "0.0d", "11.5d", "17.25d", "4.0d"),
        ],
        "order_index": snbt.Num("5"), "progression_mode": "flexible",
        "quest_links": [{"id": new_id("link/ch5_star_altar", used), "linked_quest": STAR_ALTAR_QUEST,
                         "shape": "hexagon", "size": snbt.Num("2.0d"), "x": snbt.Num("0.0d"), "y": snbt.Num("7.25d")}],
        "quests": [final] + parts,
    }

    lang["chapter.%s.title" % cid] = "&aChapter 6&r: &dThe Extended ATM Star"
    lang["chapter.%s.chapter_subtitle" % cid] = ["Every pack's capstone, fused into one"]
    lang["quest.%s.title" % centre] = "&d&lExtended &6&lATM Star"
    lang["quest.%s.quest_subtitle" % centre] = "The end of All The Mods 10 Extended"
    lang["quest.%s.quest_desc" % centre] = [
        "Each pack in &dATM10E&r ends in a capstone. This is where they become one.",
        "",
        "Fuse these five on the &6Runic Star Altar&r:",
        "&6ATM Star&r: the end of All the Mods 10, built in &aChapter 3&r.",
        "&dPatrick Star&r: ATM10's other star, also from &aChapter 3&r.",
        "&eShiny Pika Star&r: the end of All the Mons, from &aChapter 4&r.",
        "&bAeronautic Core&r: the end of Aeronautics, from &aChapter 5&r.",
        "&5Master Ball&r: the &5Master Ball&r chapter in the &cCobblemon&r group shows how.",
        "",
        "{image:atm10e:textures/questpics/extended_star_recipe.png width:259 height:60 align:center}",
        "",
        "Hold it, and you have finished &dAll The Mods 10 Extended&r.",
    ]
    lang["quest.%s.title" % atm["id"]] = "&6&lATM Star"
    lang["quest.%s.quest_subtitle" % atm["id"]] = "All the Mods 10's capstone"
    lang["quest.%s.quest_desc" % atm["id"]] = [
        "The first part is the &6ATM Star&r itself, made on the &6Runic Star Altar&r.",
        "",
        "&aChapter 3&r walks through every part of it.",
    ]
    lang["quest.%s.title" % patrick["id"]] = "&d&lPatrick &a&lStar"
    lang["quest.%s.quest_subtitle" % patrick["id"]] = "ATM10's other star"
    lang["quest.%s.quest_desc" % patrick["id"]] = [
        "The second part is a fresh &dPatrick Star&r. The ATM Star eats one, so you need another.",
        "",
        "Craft it from concrete in the shape of a star, or on the &6Runic Star Altar&r. &aChapter 3&r's "
        "&dPatrick Star&r quest shows the recipe.",
    ]
    lang["quest.%s.title" % pika["id"]] = "&e&lShiny Pika Star"
    lang["quest.%s.quest_subtitle" % pika["id"]] = "All the Mons' capstone"
    lang["quest.%s.quest_desc" % pika["id"]] = [
        "The third part is the &eShiny Pika Star&r: ten regional Pika Stars and a ritual with Kurt.",
        "",
        "&aChapter 4&r walks through it.",
    ]
    lang["quest.%s.title" % core["id"]] = "&b&lAeronautic &f&lCore"
    lang["quest.%s.quest_subtitle" % core["id"]] = "Aeronautics' capstone"
    lang["quest.%s.quest_desc" % core["id"]] = [
        "The fourth part is the &bAeronautic Core&r: five airship components in one.",
        "",
        "&aChapter 5&r walks through it.",
    ]
    lang["quest.%s.title" % mb["id"]] = "&5&lMaster &c&lBall"
    lang["quest.%s.quest_subtitle" % mb["id"]] = "The ball that never misses"
    lang["quest.%s.quest_desc" % mb["id"]] = [
        "The fifth part is a &5Master Ball&r, the rarest Poké Ball there is.",
        "",
        "The &5Master Ball&r chapter in the &cCobblemon&r group shows how to craft one.",
    ]
    log.append("chapter6   %s: Extended ATM Star %s from %s" % (cid, centre, ", ".join(q["id"] for q in parts)))
    return {"data": data, "dirty": True, "file": "chapter_6_extended_star.snbt", "src": "ATM10E"}


def main_questline(chapters, lang, used, log):
    """Number every main chapter: Pika Star is Chapter 4, Creative Chapter 7, each with an
    ATM10-style "CHAPTER N" banner. (Chapters 5 and 6 are ATM10E's own and made numbered.)"""
    pika, creative = chapters[PIKA_CHAPTER], chapters[CREATIVE_CHAPTER]
    pika["data"]["order_index"] = snbt.Num("3")
    creative["data"]["order_index"] = snbt.Num("6")
    lang["chapter.%s.title" % PIKA_CHAPTER] = "&aChapter 4&r: &eThe Pika Star"
    lang["chapter.%s.title" % CREATIVE_CHAPTER] = "&aChapter 7&r: &dCreative"
    if not any(i["image"].startswith(PICS) for i in pika["data"].get("images", [])):
        pika["data"].setdefault("images", []).extend([
            _img(new_id("image/ch4_chapter", used), PICS + "chapter_4.png", "0.0d", "-16.0d", "12.4d", "2.0d"),
            _img(new_id("image/ch4_title", used), PICS + "pika_star_title.png", "0.0d", "-13.75d", "12.2d", "2.0d"),
        ])
    for im in creative["data"].get("images", []):
        if im["image"] == "atm:textures/questpics/chap3/creative_chap4.png":   # ATM10's "CHAPTER 4"
            im["image"] = PICS + "chapter_7.png"
            im["width"] = snbt.Num("12.4d")
    pika["dirty"] = creative["dirty"] = True
    log.append("chapters   Pika Star = Chapter 4, Creative = Chapter 7, with chapter banners")


def extend_welcome(chapters, lang, used, log, centre):
    """The welcome page: ATM10E's logo, level; the welcome quests; and the Extended ATM Star,
    linked from Chapter 6, as the centrepiece. ATM's Discord arrow goes: ATM10E is private."""
    wc = chapters[WELCOME_CHAPTER]
    d = wc["data"]
    d["images"] = [im for im in d.get("images", []) if im["id"] != WELCOME_DISCORD]
    for im in d["images"]:
        if im["id"] == WELCOME_LOGO:
            im["image"] = LOGO[0]
            im["width"], im["height"] = snbt.Num("%.1fd" % LOGO[1]), snbt.Num("%.1fd" % LOGO[2])
            im["x"], im["y"], im["rotation"] = snbt.Num("0.0d"), snbt.Num("-5.25d"), snbt.Num(LOGO_ROTATION)
    if not any(im["image"] == PICS + "extended_star_title.png" for im in d["images"]):
        d["images"].append(_img(new_id("image/welcome_ext_title", used), PICS + "extended_star_title.png",
                                "0.0d", "7.0d", "11.0d", "1.2d"))
    for q in d["quests"]:
        if q["id"] == WELCOME_HOME:
            q["icon"] = {"components": {"ftbquests:icon": LOGO[0]}, "id": "ftbquests:custom_icon"}
        if q["id"] == WELCOME_LICENSE:
            q["y"] = snbt.Num("9.5d")
    links = d.setdefault("quest_links", [])
    if not any(l["linked_quest"] == centre for l in links):
        links.append({"id": new_id("link/welcome_extended_star", used), "linked_quest": centre,
                      "shape": "pentagon", "size": snbt.Num("4.0d"), "x": snbt.Num("0.0d"), "y": snbt.Num("4.0d")})
    lang["quest.%s.title" % WELCOME_HOME] = "&dWelcome to All The Mods 10 Extended!"
    lang["quest.%s.quest_desc" % WELCOME_HOME] = [
        "&dATM10E&r puts three packs together: &6All the Mods 10&r, &bATM10 Aeronautics&r and "
        "&cAll the Mons&r. Their mods and their quest chapters are all here, in one book.",
        "",
        "Play it your own way. The &aMain Questline&r leads to the goal: the &dExtended ATM Star&r below, "
        "fused from every pack's capstone.",
        "",
        "&7ATM10E is a private pack, so ask about it in our own Discord. The ATM Discord only supports ATM10.",
    ]
    wc["dirty"] = True
    log.append("welcome    ATM10E logo (rotation %s), Extended ATM Star %s linked as the centrepiece" % (LOGO_ROTATION, centre))


def find_quest(chapters, qid):
    for cid, c in chapters.items():
        for q in c["data"].get("quests", []):
            if q["id"] == qid:
                return c, q
    raise KeyError(qid)


def table_hex(v):
    return "%016X" % (int(str(v).rstrip("Ll")) & 0xFFFFFFFFFFFFFFFF)


def build():
    import copy
    books = load_all()
    base = books["ATM10"]
    log = []

    chapters = {cid: dict(c, src="ATM10", dirty=False) for cid, c in base.chapters.items()}
    tables = {tid: dict(t, src="ATM10") for tid, t in base.tables.items()}
    lang = dict(base.lang)
    origin = {}   # object id -> side pack it came from (for its lang keys)
    used = set(walk_ids([c["data"] for c in base.chapters.values()], []) + list(base.tables))

    # 1. whole chapters only a side pack has
    for label, files in ADD_CHAPTERS.items():
        byfile = {c["file"]: (cid, c) for cid, c in books[label].chapters.items()}
        for fn in files:
            cid, c = byfile[fn]
            assert cid not in chapters and fn not in {x["file"] for x in chapters.values()}, fn
            chapters[cid] = dict(c, src=label, dirty=False)
            for i in walk_ids(c["data"], []):
                origin.setdefault(i, label)
            log.append("chapter  + %-11s %s (%d quests)" % (label, fn, len(c["data"].get("quests", []))))

    # 2. quests the side packs added to chapters all share
    for label in ("Aeronautics", "AllTheMons"):
        for cid, c in books[label].chapters.items():
            if cid not in base.chapters or (label, c["file"]) in SKIP_CHAPTER_ADDITIONS:
                continue
            target = chapters[cid]
            have = {q["id"] for q in target["data"].get("quests", [])}
            new = [copy.deepcopy(q) for q in c["data"].get("quests", [])
                   if q["id"] not in have and q["id"] not in SKIP_QUESTS]
            if not new:
                continue
            # the side pack's own images among these quests come along
            have_img = {i["id"] for i in target["data"].get("images", [])}
            xs, ys = [num(q["x"]) for q in new], [num(q["y"]) for q in new]
            imgs = [copy.deepcopy(i) for i in c["data"].get("images", []) if i["id"] not in have_img
                    and min(xs) - 2 <= num(i["x"]) <= max(xs) + 2 and min(ys) - 2 <= num(i["y"]) <= max(ys) + 2]
            dx, dy = place_block(target["data"], new, imgs)
            target["data"].setdefault("quests", []).extend(new)
            if imgs:
                target["data"].setdefault("images", []).extend(imgs)
            target["dirty"] = True
            for i in walk_ids(new + imgs, []):
                origin.setdefault(i, label)
            for q in new:
                log.append("quest    + %-11s %-28s %s %s" % (label, target["file"], q["id"], books[label].title(q)[:40]))
            if (dx, dy) != (0, 0) or imgs:
                log.append("           %d quest(s), %d image(s) shifted by %+.1f, %+.1f to a clear area"
                           % (len(new), len(imgs), dx, dy))

    # 3. Excessive Utilities swaps: the task accepts either item
    for qid, (ti, terms, title) in EITHER.items():
        c, q = find_quest(chapters, qid)
        task = q["tasks"][ti]
        f = item_id(task["item"])
        if terms == "from Aeronautics":   # Aeronautics' own filter terms for this task
            aero = item_id(books["Aeronautics"].quests[qid][1]["tasks"][ti]["item"])[len("filter:"):]
            terms = [re.fullmatch(r"or[(](.*)[)]", aero).group(1)]
        if f.startswith("filter:"):
            expr = f[len("filter:"):]
            m = re.fullmatch(r"or\((.*)\)", expr)
            new = "or(%s%s)" % (m.group(1) if m else expr, "".join(terms))
        else:
            new = "or(item(%s)%s)" % (f, "".join(terms))
        task["item"] = {"components": {"ftbfiltersystem:filter": new}, "count": snbt.Num("1"),
                        "id": "ftbfiltersystem:smart_filter"}
        if title:
            lang["task.%s.title" % task["id"]] = title
            lang.setdefault("quest.%s.title" % qid, title)
        c["dirty"] = True
        log.append("either     %-28s %s %s" % (c["file"], qid, new[:90]))

    # 3b. ids ATM10's book still uses that a mod renamed
    for c in chapters.values():
        for q in c["data"].get("quests", []):
            for task in q.get("tasks", []):
                it = task.get("item")
                f = item_id(it) or ""
                if not f.startswith("filter:") or not any(o in f for o in RENAMED):
                    continue
                expr = it["components"]["ftbfiltersystem:filter"]
                for old, new in RENAMED.items():
                    expr = expr.replace("item(%s)" % old, "item(%s)" % new if new else "")
                it["components"]["ftbfiltersystem:filter"] = expr
                c["dirty"] = True
                log.append("renamed    %-28s %s Eternal Starlight ids updated" % (c["file"], q["id"]))

    # 4. Chapter 5, the Aeronautic Core (Aeronautics' own ATM Star), and Chapter 6, the Extended
    #    ATM Star: every capstone fused. Chapter 3 keeps ATM10's own ATM Star; All the Mons'
    #    Master Ball quest moves from Chapter 3 into Chapter 6.
    core = aeronautic_core_chapter(lang, used, log)
    chapters[core["data"]["id"]] = core
    ch5 = extended_star_chapter(chapters, lang, used, log, core["data"]["quests"][0]["id"])
    chapters[ch5["data"]["id"]] = ch5
    main_questline(chapters, lang, used, log)

    # 5. Cobblemon's Getting Started opens from chapter 1's first quest
    _, root = find_quest(chapters, COBBLEMON_ROOT)
    root.setdefault("dependencies", []).append(WELCOME_QUEST)
    for c in chapters.values():
        if any(q is root for q in c["data"].get("quests", [])):
            c["dirty"] = True
    lang["quest.%s.quest_desc" % WELCOME_QUEST] = list(lang.get("quest.%s.quest_desc" % WELCOME_QUEST) or []) + [
        "", "&6ATM10E&r also has &cCobblemon&r and &bCreate Aeronautics&r. Completing this quest opens the "
        "&cCobblemon&r group; the airship chapters are in the &bCreate&r group."]

    lang["file.0000000000000001.title"] = "All The Mods 10 Extended"
    lang["chapter_group.52E24F4D0DDFF37E.title"] = "&cCobblemon"

    # 5b. welcome page: ATM10E's logo and welcome, the Extended ATM Star as its centrepiece
    extend_welcome(chapters, lang, used, log, ch5["data"]["quests"][0]["id"])

    # 6. groups and chapter placement
    groups = list(base.groups)
    for label in ("Aeronautics", "AllTheMons"):
        for g in books[label].groups:
            if g["id"] not in {x["id"] for x in groups}:
                groups.append(copy.deepcopy(g))
                origin.setdefault(g["id"], label)
    missing = [g["id"] for g in groups if g["id"] not in GROUP_ORDER]
    assert not missing, missing
    groups.sort(key=lambda g: GROUP_ORDER.index(g["id"]))
    for c in chapters.values():
        if c["file"] in PLACE:
            g, o = PLACE[c["file"]]
            c["data"]["group"], c["data"]["order_index"] = g, snbt.Num(str(o))
            c["dirty"] = True

    # 7. dependencies and quest links must point at quests that exist
    qids = {q["id"] for c in chapters.values() for q in c["data"].get("quests", [])}
    # a dependency may name a quest, a single task of one, or a whole chapter
    targets = qids | set(chapters) | {t["id"] for c in chapters.values()
                                       for q in c["data"].get("quests", []) for t in q.get("tasks", [])}
    for c in chapters.values():
        for q in c["data"].get("quests", []):
            deps = q.get("dependencies")
            if deps:
                bad = [d for d in deps if d not in targets]
                if bad:
                    q["dependencies"] = [d for d in deps if d in targets]
                    c["dirty"] = True
                    log.append("dep -      %-28s %s dropped missing %s" % (c["file"], q["id"], bad))
        links = c["data"].get("quest_links")
        if links:
            bad = [l for l in links if l.get("linked_quest") not in qids]
            if bad:
                c["data"]["quest_links"] = [l for l in links if l.get("linked_quest") in qids]
                c["dirty"] = True
                log.append("link -     %-28s dropped %d link(s) to missing quests" % (c["file"], len(bad)))

    # 8. reward tables every reward points at
    def rewards_of(obj, out):
        if isinstance(obj, dict):
            if "table_id" in obj:
                out.append(table_hex(obj["table_id"]))
            for x in obj.values():
                rewards_of(x, out)
        elif isinstance(obj, list):
            for x in obj:
                rewards_of(x, out)
        return out
    names = {t["file"] for t in tables.values()}
    for cid, c in chapters.items():
        for tid in rewards_of(c["data"], []):
            if tid in tables:
                continue
            src = next((L for L in (c["src"], "AllTheMons", "Aeronautics") if tid in books[L].tables), None)
            if not src:
                log.append("table !    %-28s reward table %s exists in no pack" % (c["file"], tid))
                continue
            t = copy.deepcopy(books[src].tables[tid])
            if t["file"] in names:
                t["file"] = "%s_%s" % (src.lower(), t["file"])
            names.add(t["file"])
            tables[tid] = dict(t, src=src)
            origin.setdefault(tid, src)
            for i in walk_ids(t["data"], []):
                origin.setdefault(i, src)
            log.append("table +    %-11s %s (%s)" % (src, tid, t["file"]))

    # 9. every id used once
    seen = {}
    for c in chapters.values():
        for i in walk_ids(c["data"], []):
            seen.setdefault(i, []).append(c["file"])
    for t in tables.values():
        for i in walk_ids(t["data"], []):
            seen.setdefault(i, []).append("table " + t["file"])
    dups = {i: w for i, w in seen.items() if len(w) > 1}
    for i, w in sorted(dups.items()):
        log.append("dup id !   %s in %s" % (i, w))

    # 10. lang: side-pack keys for the objects taken from that pack
    key_id = re.compile(r"^[a-z_]+\.([0-9A-F]{16})\.")
    added = 0
    for label in ("Aeronautics", "AllTheMons"):
        for k, v in books[label].lang.items():
            m = key_id.match(k)
            if m and origin.get(m.group(1)) == label and k not in lang:
                lang[k] = v
                added += 1
    log.append("lang       %d keys from the side packs; %d keys total" % (added, len(lang)))

    # 11. write
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for sub in ("chapters", "reward_tables", "lang"):
        os.makedirs(os.path.join(OUT, sub))
    for c in chapters.values():
        dst = os.path.join(OUT, "chapters", c["file"])
        if c["dirty"]:
            snbt.dump(c["data"], dst)
        else:
            shutil.copyfile(c["path"], dst)
    for t in tables.values():
        dst = os.path.join(OUT, "reward_tables", t["file"])
        if t["file"] == os.path.basename(t["path"]):
            shutil.copyfile(t["path"], dst)
        else:
            snbt.dump(t["data"], dst)
    snbt.dump({"chapter_groups": groups}, os.path.join(OUT, "chapter_groups.snbt"))
    shutil.copyfile(os.path.join(base.root, "data.snbt"), os.path.join(OUT, "data.snbt"))
    snbt.dump(dict(sorted(lang.items())), os.path.join(OUT, "lang", "en_us.snbt"))

    problems = validate(chapters, tables, books, log)
    with open(os.path.join(settings.ROOT, "docs", "questbook.md"), "w", encoding="utf-8") as f:
        f.write("# ATM10E quest book build\n\nGenerated by `run.bat quests`.\n\n")
        f.write("%d chapters, %d quests, %d reward tables, %d lang keys. %d problem(s).\n\n```\n%s\n```\n" % (
            len(chapters), len(qids), len(tables), len(lang), problems, "\n".join(log)))
    print("quests: %d chapters, %d quests, %d reward tables, %d dup ids, %d problems -> pack/overrides/%s"
          % (len(chapters), len(qids), len(tables), len(dups), problems, QDIR.replace(os.sep, "/")))
    return problems


# --------------------------------------------------------------- validate --
FILTER_ITEM = re.compile(r"item\(([a-z0-9_.-]+:[a-z0-9_./-]+)\)")
FILTER_MOD = re.compile(r"\bmod\(([a-z0-9_.-]+)\)")


def validate(chapters, tables, books, log):
    """Every item a task, reward, icon or reward table names must exist in the pack;
    every quest/task id the All the Mons scripts look up must still be in the book."""
    from . import items
    ids, mods = items.known()
    bad = []

    def check_item(where, it):
        iid = item_id(it)
        if not iid:
            return
        if iid.startswith("filter:"):
            for x in FILTER_ITEM.findall(iid):
                if x.split(":")[0] != "minecraft" and x not in ids:
                    bad.append((where, x))
            for m in FILTER_MOD.findall(iid):
                if m not in mods:
                    bad.append((where, "mod " + m))
            return
        if iid.split(":")[0] != "minecraft" and iid not in ids and iid != "ftbfiltersystem:smart_filter":
            bad.append((where, iid))

    def walk(obj, where):
        if isinstance(obj, dict):
            for k in ("item", "icon"):
                if k in obj and isinstance(obj[k], (dict, str)):
                    check_item(where, obj[k])
            for v in obj.values():
                walk(v, where)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, where)

    for c in chapters.values():
        for q in c["data"].get("quests", []):
            walk(q, "%s %s" % (c["file"], q["id"]))
        walk({k: v for k, v in c["data"].items() if k != "quests"}, c["file"])
    for t in tables.values():
        walk(t["data"], "table " + t["file"])

    # ids All the Mons' KubeJS looks up
    final = set()
    for c in chapters.values():
        walk_ids(c["data"], final_list := [])
        final.update(final_list)
    mons = books["AllTheMons"]
    mons_ids = set(walk_ids([c["data"] for c in mons.chapters.values()], []))
    refs = set()
    for p in glob.glob(os.path.join(settings.load()["sources"]["AllTheMons"], "kubejs", "**", "*.js"), recursive=True):
        with open(p, encoding="utf-8", errors="replace") as f:
            refs.update(x for x in re.findall(r"\b[0-9A-F]{16}\b", f.read()) if x in mons_ids)
    lost = sorted(refs - final)
    for x in lost:
        bad.append(("All the Mons KubeJS", "quest object %s not in the book" % x))

    for where, what in sorted(set(bad)):
        log.append("MISSING !  %-40s %s" % (where[:40], what))
    log.append("validate   %d item/mod references not in the pack; %d of %d KubeJS-referenced ids kept"
               % (len(set(bad)) - len(lost), len(refs) - len(lost), len(refs)))
    return len(set(bad))
