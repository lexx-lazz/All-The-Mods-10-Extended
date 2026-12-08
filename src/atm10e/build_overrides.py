"""Assemble pack/overrides from the three source packs plus pack/overlay.

Layers, later wins:
 1. every file ATM10 shipped (the base)
 2. files only Aeronautics ships: all its KubeJS files, configs of its own mods,
    its resource packs (minus EXCLUDE)
 3. files only All the Mons ships: all its KubeJS files, configs of its own mods,
    its datapack and resource packs (minus EXCLUDE)
 4. pack/overlay — files written for ATM10E, including hand-merged versions of shared
    files whose Aeronautics / All the Mons changes carry their own content
For a file both base and a source pack ship with different content, ATM10's wins unless
the overlay holds a merged version: the rest is version drift of the same ATM10 file.
The FTB quest book is not copied here; questbook.py builds it.
"""
import json
import os
import re
import shutil

from . import hunks, overrides, settings

OVERLAY = os.path.join(settings.PACK, "overlay")
OUT = os.path.join(settings.PACK, "overrides")

# Source-pack files never copied, with the reason
EXCLUDE = {
    # pack branding: window icons and crash-assistant theme of the source pack
    "kubejs/assets/allthetweaks/textures/icons/": "source-pack window icon",
    "config/crash_assistant/": "source-pack crash support details",
    "config/fancymenu/": "ATM10's menu layout is used",
    # balance tweaks that change ATM10 recipes or behaviour, not content
    "kubejs/client_scripts/tooltip_changes.js": "Aeronautics balance tooltips",
    "kubejs/server_scripts/mods/Railcraft Reborn/Recipes.js": "Aeronautics cheaper turbine",
    "kubejs/server_scripts/mods/ars_nouveau/no_starbuncle_plush.js": "dropped by newer ATM10",
    "kubejs/server_scripts/Tweaks/no_starbuncle_plush.js": "dropped by newer ATM10",
    "kubejs/server_scripts/mods/Occultism/Recipes.js": "All the Mons recipe removal",
    "kubejs/server_scripts/mods/farmersdelight/recipes.js": "All the Mons recipe removal",
    "kubejs/server_scripts/mods/framedblocks/recipes.js": "All the Mons recipe removal",
    "kubejs/server_scripts/mods/functionalstorage/recipes.js": "All the Mons recipe removal",
    "kubejs/server_scripts/mods/securitycraft/recipes.js": "All the Mons recipe tweak",
    "kubejs/client_scripts/the_other_sky.js": "empty file",
    "kubejs/server_scripts/modpack/commands.js": "/wits fallback; ATM10 ships the Wits mod",
}

# Configs that belong to mods only the source pack has (ATM10 has none of these mods)
EXTRA_CONFIG = {
    "Aeronautics": ["config/excessive_utilities-server.toml", "config/sable-common.toml",
                    "resourcepacks/"],
    "AllTheMons": ["config/apokinetics-server.toml", "config/cobblemon/", "config/cobblemon_battle_tower/",
                   "config/cobblemon_safari/", "config/fightorflight_visual_effect.json5",
                   "config/productivefarming-startup.toml", "config/rctmod-server.toml",
                   "config/summoningrituals-common.toml", "config/ultra_wormholes.json",
                   "config/defaultoptions/", "config/global_packs.toml", "config/terralith.json",
                   "config/farmingforblockheads-common.toml",
                   "datapacks/All-the-Moves-1.2.0.zip",
                   "resourcepacks/RCT Trainers+ [1.7] v2.2.zip",
                   "resourcepacks/Maxi's-JM+CM_Pixel-U11.zip"],
}


# Shared files whose source-pack changes were reviewed: carried by an ATM10E file, or
# drift where ATM10's copy is right. pending_merges() leaves these out.
REVIEWED = {
    ("Aeronautics", "kubejs/client_scripts/att_rpc.js"): "header comment only; ATM10 wins",
    ("Aeronautics", "kubejs/client_scripts/tooltips.js"): "client_scripts/atm10e/aeronautics.js",
    ("Aeronautics", "kubejs/server_scripts/Tweaks/recipes_fix.js"): "aeronautics guard already in ATM10's copy",
    ("Aeronautics", "kubejs/server_scripts/Tweaks/tags.js"): "server_scripts/atm10e/aeronautics.js",
    ("Aeronautics", "kubejs/server_scripts/modpack/atm_star_creative.js"):
        "server_scripts/atm10e/aeronautics.js; ATM10's creative blaze cake and spell book kept",
    ("Aeronautics", "kubejs/server_scripts/mods/Entangled/Recipes.js"):
        "server_scripts/atm10e/aeronautics.js, as an alternative recipe",
    ("Aeronautics", "kubejs/server_scripts/mods/JustDireThings/Recipes.js"):
        "server_scripts/atm10e/aeronautics.js, as an alternative recipe",
    ("AllTheMons", "kubejs/client_scripts/RecipeViewer.js"): "client_scripts/atm10e/allthemons.js",
    ("AllTheMons", "kubejs/client_scripts/tooltips.js"): "client_scripts/atm10e/allthemons.js",
    ("AllTheMons", "kubejs/server_scripts/Tweaks/recipes_fix.js"):
        "berry pouch fix in server_scripts/atm10e/allthemons.js; rest is drift",
    ("AllTheMons", "kubejs/server_scripts/Tweaks/tags.js"): "server_scripts/atm10e/allthemons.js",
    ("AllTheMons", "kubejs/server_scripts/modpack/atm_star.js"):
        "Extended ATM Star in star_altar.js; Patrick Star in server_scripts/atm10e/allthemons.js",
    ("AllTheMons", "kubejs/server_scripts/mods/Oritech/recipes.js"):
        "Zygarde Cube in server_scripts/atm10e/allthemons.js; rest is drift",
    ("AllTheMons", "kubejs/server_scripts/mods/Productive Bees/Tags.js"): "server_scripts/atm10e/allthemons.js",
    ("AllTheMons", "kubejs/server_scripts/mods/mekmm/recipes.js"): "recipe id rename only; ATM10 wins",
    ("AllTheMons", "kubejs/startup_scripts/CustomAdditions.js"): "startup_scripts/atm10e/items.js",
}

# Shared lang files are merged key by key (ATM10's text wins on a clash)
LANG = re.compile(r"^kubejs/assets/[^/]+/lang/[a-z_]+\.json$")


def merge_lang(base_path, other_path, dst):
    """Write base's lang JSON plus the keys only other has. Returns keys added."""
    with open(base_path, encoding="utf-8-sig") as f:
        base = json.load(f)
    with open(other_path, encoding="utf-8-sig") as f:
        other = json.load(f)
    extra = {k: v for k, v in other.items() if k not in base}
    if extra:
        base.update(extra)
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            json.dump(base, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return len(extra)


def excluded(rel):
    return next((why for p, why in EXCLUDE.items() if rel == p or (p.endswith("/") and rel.startswith(p))), None)


def wanted_extra(label, rel):
    if rel.startswith("kubejs/"):
        return True
    return any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in EXTRA_CONFIG.get(label, []))


def script_key(path):
    """A KubeJS script's content with whitespace and semicolons dropped: two packs' copies
    of one script differ only in formatting, sometimes under a renamed folder."""
    with open(path, encoding="utf-8", errors="replace") as f:
        return re.sub(r"[\s;]+", "", f.read())


def copy(src_root, rel, dst_root):
    dst = os.path.join(dst_root, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(os.path.join(src_root, rel), dst)


def build():
    s = settings.load()
    src = s["sources"]
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    base = overrides.shipped_files(src["ATM10"])
    for rel in base:
        copy(src["ATM10"], rel, OUT)
    report = {"ATM10": len(base)}
    owner = dict.fromkeys(base, "ATM10")

    atm_scripts = {script_key(os.path.join(src["ATM10"], r)): r for r in base
                   if r.startswith("kubejs/") and r.endswith(".js")}
    skipped = []
    for label in ("Aeronautics", "AllTheMons"):
        files = overrides.shipped_files(src[label])
        n = 0
        for rel in sorted(set(files) - set(base)):
            why = excluded(rel)
            if why:
                skipped.append((label, rel, why))
                continue
            if not wanted_extra(label, rel):
                continue
            same = rel.endswith(".js") and atm_scripts.get(script_key(os.path.join(src[label], rel)))
            if same:  # ATM10's script under another folder name: loading both duplicates its recipes
                skipped.append((label, rel, "same script as ATM10's `%s`" % same))
                continue
            if rel in owner:  # both extra packs ship it; first one wins, overlay can merge
                skipped.append((label, rel, "also shipped by " + owner[rel]))
                continue
            copy(src[label], rel, OUT)
            owner[rel] = label
            n += 1
        report[label] = n
        # lang files both ship: add this pack's extra keys to the copy in pack/overrides
        keys = 0
        for rel in sorted(set(files) & set(base)):
            if LANG.match(rel) and files[rel] != base[rel]:
                keys += merge_lang(os.path.join(OUT, rel), os.path.join(src[label], rel), os.path.join(OUT, rel))
        report[label + " lang keys"] = keys

    n = 0
    for dp, _, fns in os.walk(OVERLAY):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), OVERLAY).replace(os.sep, "/")
            copy(OVERLAY, rel, OUT)
            n += 1
    report["overlay"] = n

    with open(os.path.join(settings.ROOT, "docs", "overrides-skipped.md"), "w", encoding="utf-8") as f:
        f.write("# Source-pack files not copied into ATM10E\n\nGenerated by `run.bat overrides`.\n\n")
        f.write("| Pack | File | Why |\n|---|---|---|\n")
        for label, rel, why in skipped:
            f.write("| %s | `%s` | %s |\n" % (label, rel, why))
    print("overrides: %s -> pack/overrides (%d skipped, see docs/overrides-skipped.md)" % (
        ", ".join("%s %d" % kv for kv in report.items()), len(skipped)))


def pending_merges():
    """Shared files whose source-pack changes carry that pack's own content, and
    which the overlay does not yet hold a merged version of."""
    s = settings.load()
    out = []
    for label, ns in (("Aeronautics", hunks.AERO_NS), ("AllTheMons", hunks.MONS_NS)):
        for rel, kind, add, rem, hits in hunks.classify(s["sources"]["ATM10"], s["sources"][label], ns):
            if (kind == "own-content" and not excluded(rel) and (label, rel) not in REVIEWED
                    and not LANG.match(rel) and not os.path.exists(os.path.join(OVERLAY, rel))):
                out.append((label, rel, add, rem, hits))
    return out
