"""One-off: bring pack/overrides' quest book from 0.1.6 to 0.1.7 without a full rebuild.

`run.bat quests` rebuilds the book from the three source packs, which are not installed right
now. This applies the same 0.1.7 steps from questbook.py to the committed book instead:

- Chapter 3 goes back to ATM10's own ATM Star (the Aeronautic Core quest and the Master Ball
  dependency leave it; the Master Ball quest moves on to Chapter 6).
- Chapter 5, the Aeronautic Core, and Chapter 6, the Extended ATM Star, are added; Pika Star
  becomes Chapter 4, Creative Chapter 7. The Core quest keeps its id in Chapter 5.
- The welcome page gets the levelled logo and links the Extended ATM Star as its centrepiece;
  0.1.5's separate intro quest goes.

Run once from the project root:  .venv\\Scripts\\python tools\\migrate_questbook_017.py
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from atm10e import questbook as qb, snbt  # noqa: E402

Q = os.path.join(ROOT, "pack", "overrides", "config", "ftbquests", "quests")
OLD_CORE = "0F6B710CA546F993"      # 0.1.6's Aeronautic Core quest in Chapter 3
OLD_INTRO = "645B9646A9323949"     # 0.1.5's "The Extended ATM Star" quest on the welcome page
STAR_PREFIX = 2                    # 0.1.6 put two ATM10E lines before ATM10's star text


def drop_lang(lang, qid):
    for k in [k for k in lang if k.startswith("quest.%s." % qid)]:
        del lang[k]


def main():
    lang_path = os.path.join(Q, "lang", "en_us.snbt")
    lang = snbt.load(lang_path)
    chapters = {}
    for p in glob.glob(os.path.join(Q, "chapters", "*.snbt")):
        d = snbt.load(p)
        chapters[d["id"]] = {"data": d, "dirty": False, "file": os.path.basename(p), "path": p}
    if any(c["file"] == "chapter_5_aeronautic_core.snbt" for c in chapters.values()):
        sys.exit("already migrated: chapter_5_aeronautic_core.snbt exists")

    # undo 0.1.6's Chapter 3 additions
    sc, star = qb.find_quest(chapters, qb.STAR_QUEST)
    sc["data"]["quests"] = [q for q in sc["data"]["quests"] if q["id"] != OLD_CORE]
    star["dependencies"] = [d for d in star["dependencies"] if d not in (OLD_CORE, qb.MASTER_BALL_QUEST)]
    desc = lang["quest.%s.quest_desc" % qb.STAR_QUEST]
    assert desc[0].startswith("&6ATM10E&r"), desc[0]
    lang["quest.%s.quest_desc" % qb.STAR_QUEST] = desc[STAR_PREFIX:]
    sc["dirty"] = True
    drop_lang(lang, OLD_CORE)

    # 0.1.5's intro quest
    wc = chapters[qb.WELCOME_CHAPTER]
    wc["data"]["quests"] = [q for q in wc["data"]["quests"] if q["id"] != OLD_INTRO]
    drop_lang(lang, OLD_INTRO)

    # every id still in the book, so the new ones are the same ones `run.bat quests` makes
    used = set(qb.walk_ids([c["data"] for c in chapters.values()], []))
    for p in glob.glob(os.path.join(Q, "reward_tables", "*.snbt")):
        qb.walk_ids(snbt.load(p), out := [])
        used.update(out)

    log = []
    core = qb.aeronautic_core_chapter(lang, used, log)
    chapters[core["data"]["id"]] = core
    ch5 = qb.extended_star_chapter(chapters, lang, used, log, core["data"]["quests"][0]["id"])
    chapters[ch5["data"]["id"]] = ch5
    qb.main_questline(chapters, lang, used, log)
    qb.extend_welcome(chapters, lang, used, log, ch5["data"]["quests"][0]["id"])

    for c in chapters.values():
        if c["dirty"]:
            snbt.dump(c["data"], os.path.join(Q, "chapters", c["file"]))
    snbt.dump(dict(sorted(lang.items())), lang_path)
    print("\n".join(log))
    print("written: %s" % ", ".join(sorted(c["file"] for c in chapters.values() if c["dirty"])))


if __name__ == "__main__":
    main()
