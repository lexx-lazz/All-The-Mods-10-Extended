"""Pack-shipped override files of a CurseForge instance, and diffs between packs.

An instance mixes files the modpack shipped with files the game generated on launch.
The shipped ones were created when CurseForge installed the pack, before the first
launch, so anything created after the oldest file in logs/ is treated as generated.
"""
import collections
import hashlib
import os

TOPS = ("config", "defaultconfigs", "kubejs", "resourcepacks", "shaderpacks", "datapacks", "local")


def first_launch(inst):
    logs = os.path.join(inst, "logs")
    if not os.path.isdir(logs) or not os.listdir(logs):
        return None
    return min(os.stat(os.path.join(logs, f)).st_ctime for f in os.listdir(logs))


def shipped_files(inst, skip_quests=True):
    """Map relative path -> sha1 for every file the pack shipped."""
    cut = first_launch(inst)
    out = {}
    for top in TOPS:
        for dp, _, fns in os.walk(os.path.join(inst, top)):
            for fn in fns:
                p = os.path.join(dp, fn)
                if cut and os.stat(p).st_ctime >= cut - 1:
                    continue
                rel = os.path.relpath(p, inst).replace(os.sep, "/")
                if skip_quests and rel.startswith("config/ftbquests/"):
                    continue
                with open(p, "rb") as f:
                    out[rel] = hashlib.sha1(f.read()).hexdigest()
    return out


def groups(paths, depth=3):
    return collections.Counter("/".join(p.split("/")[:depth]) for p in paths).most_common()


def report(base, others):
    """Print what each other pack adds or changes relative to base."""
    a = shipped_files(base)
    print("shipped files: %s %d" % (os.path.basename(base), len(a)))
    for inst in others:
        x = shipped_files(inst)
        only = sorted(set(x) - set(a))
        diff = sorted(p for p in set(x) & set(a) if x[p] != a[p])
        print("\n######## %s: %d files | only here %d | differs %d | same %d | base files absent here %d" % (
            os.path.basename(inst), len(x), len(only), len(diff), len(set(x) & set(a)) - len(diff), len(set(a) - set(x))))
        print("-- only, by folder:", groups(only))
        print("-- differs, by folder:", groups(diff))
        print("-- only, scripts:", [p for p in only if "_scripts/" in p])
        print("-- differs, scripts:", [p for p in diff if "_scripts/" in p])
        print("-- only, non-kubejs:", [p for p in only if not p.startswith("kubejs")])
        print("-- differs, non-kubejs:", [p for p in diff if not p.startswith("kubejs")])
