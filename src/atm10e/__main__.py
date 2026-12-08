"""Entry point: python -m atm10e <command>

  analyse   re-extract the three source packs and rebuild the comparison workbook
  check     dependency check of the merged mod set
"""
import os
import sys

from . import compare, depscheck, extract, settings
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


COMMANDS = {"analyse": analyse, "check": check}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in COMMANDS:
        print("ATM10E tools v%s\n%s" % (APP_VERSION, __doc__))
        return 0 if not cmd else 2
    COMMANDS[cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
