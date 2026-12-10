"""Entry point: python -m atm10e <command>

  analyse   re-extract the three source packs and rebuild the comparison workbook
  check     dependency check of the merged mod set
  manifest  build pack/manifest.json and docs/mods.md
  overrides build pack/overrides from the source packs + pack/overlay
  merges    list shared files still needing a hand merge into pack/overlay
  ids       check that every item id in pack/overlay scripts exists in the pack
  quests    build the merged FTB quest book into pack/overrides (after overrides)
  worldgen  break biome feature-order cycles of the merged mods (after overrides)
  build     manifest + overrides + worldgen + quests + ids, stopping on any problem
  package   CurseForge import zip and server pack into dist/ (after build)
  cut       apply the CUT list and added mods to pack/manifest.json from the installed
            ATM10E profile, for when the three source packs are not installed
"""
import os
import sys

from . import build_overrides, compare, depscheck, extract, items, manifest, package, questbook, settings, worldgen
from .constants import APP_VERSION


def analyse():
    s = settings.load()
    out = os.path.join(settings.REFERENCE, "extracted")
    for label, path in s["sources"].items():
        sys.argv = ["extract", path, label, out]
        extract.main()
    sys.argv = ["compare", os.path.join(settings.REFERENCE, "Modpack Comparison.xlsx")] + [
        "%s=%s" % (label, os.path.join(out, label + ".json")) for label in s["sources"]]
    compare.main()


def check():
    s = settings.load()
    sys.argv = ["check"] + list(s["sources"].values())
    depscheck.main()


def merges():
    rows = build_overrides.pending_merges()
    for label, rel, add, rem, hits in rows:
        print("%-12s %-70s +%d -%d  %s" % (label, rel, add, rem, hits[:1]))
    print("%d file(s) need a merged version in pack/overlay" % len(rows))


def build():
    manifest.build()
    build_overrides.build()
    if build_overrides.pending_merges():
        raise SystemExit("build: shared files still need a merge, see run.bat merges")
    if worldgen.build():
        raise SystemExit("build: a biome feature-order cycle is left, see docs/worldgen.md")
    if questbook.build():
        raise SystemExit("build: quest book problems, see docs/questbook.md")
    if items.check_overlay():
        raise SystemExit("build: unknown item ids in overlay scripts")
    print("build: pack/ is complete")


COMMANDS = {"analyse": analyse, "check": check, "manifest": manifest.build,
            "overrides": build_overrides.build, "merges": merges,
            "ids": items.check_overlay, "quests": questbook.build, "worldgen": worldgen.build, "build": build,
            "package": package.build, "cut": manifest.cut}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in COMMANDS:
        print("ATM10E tools v%s\n%s" % (APP_VERSION, __doc__))
        return 0 if not cmd else 2
    COMMANDS[cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
