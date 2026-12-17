"""Package ATM10E: the CurseForge import zip and the dedicated-server pack.

Both are built from pack/ (run `run.bat build` first). The server pack's mods are the
manifest's exact files, copied from the source instances where they are already on disk,
minus client-only mods: CurseForge tags the file Client and not Server, and the jar
registers no blocks or recipes (a content mod is never left off the server).

When the mod list is the same as an earlier release's, it also writes a patch zip: just the
override files that changed since the oldest release with that mod list, laid out to be
extracted straight into a CurseForge profile folder. Friends on any of those releases update
in seconds instead of re-importing.
"""
import html
import json
import os
import re
import shutil
import zipfile

from . import depscheck, settings
from .constants import APP_VERSION
from .manifest import LOADER

NEOFORGE = LOADER.split("-", 1)[1]
SERVER_TOPS = ("config", "defaultconfigs", "kubejs", "datapacks")


def extra_jar(x):
    """Local copy of a mod added for ATM10E (no source pack has it), fetched once from
    CurseForge's CDN into reference/extra-mods/."""
    p = os.path.join(settings.REFERENCE, "extra-mods", x["file"])
    if not os.path.exists(p):
        import urllib.request
        fid = str(x["fileID"])
        url = "https://edge.forgecdn.net/files/%s/%s/%s" % (fid[:4], fid[4:].lstrip("0") or "0", x["file"])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        print("package: downloading %s" % url)
        urllib.request.urlretrieve(url, p + ".part")
        zipfile.ZipFile(p + ".part").close()  # refuse anything that is not a jar
        os.replace(p + ".part", p)
    return p


NAME_MOD = "ATM10E.jar"   # fixed name: a patch can replace a file but never delete an old one
NAME_MOD_TOML = """modLoader="lowcodefml"
loaderVersion="[1,)"
license="All rights reserved"

[[mods]]
modId="atm10e"
version="%(ver)s"
displayName="ATM10E"
authors="lexx-lazz"
logoFile="atm10e_logo.png"
description='''All The Mods 10 Extended %(ver)s. Gives the pack's own blocks and items (the Poke Ward, Mob Ward,
Aeronautic Core, Extended ATM Star...) a mod name, so JEI and Jade show ATM10E. Holds no code: the content
itself comes from the pack's KubeJS scripts.'''

[[dependencies.atm10e]]
modId="neoforge"
type="required"
versionRange="[21.1,)"
ordering="NONE"
side="BOTH"
"""


def name_mod():
    """Write overrides/mods/ATM10E.jar, a code-free NeoForge mod whose only job is the display name
    ATM10E. KubeJS registers the atm10e: blocks and items, but with no mod behind that namespace
    JEI shows "Atm10e" and Jade "atm10e". Fixed timestamps, so the same version gives the same bytes."""
    out = os.path.join(settings.PACK, "overrides", "mods", NAME_MOD)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    logo = os.path.join(settings.PACK, "overlay", "kubejs", "assets", "atm10e", "textures", "logo.png")
    parts = [("META-INF/neoforge.mods.toml", (NAME_MOD_TOML % {"ver": APP_VERSION}).encode()),
             ("pack.mcmeta", b'{"pack": {"description": "ATM10E", "pack_format": 34}}\n')]
    with open(logo, "rb") as f:
        parts.append(("atm10e_logo.png", f.read()))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts:
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    print("package: %s (%d bytes)" % (os.path.relpath(out, settings.ROOT), os.path.getsize(out)))
    return out


def chosen_files():
    """projectID -> addon record of the file the manifest names, from the source instances."""
    s = settings.load()
    with open(os.path.join(settings.PACK, "manifest.json"), encoding="utf-8") as f:
        want = {x["projectID"]: x["fileID"] for x in json.load(f)["files"]}
    out = {}
    insts = [p for p in s["sources"].values() if os.path.exists(os.path.join(p, "minecraftinstance.json"))]
    if s.get("installed_instance"):
        from .manifest import installed_instance
        insts.append(installed_instance())
    for inst in insts:
        with open(os.path.join(inst, "minecraftinstance.json"), encoding="utf-8") as f:
            for a in json.load(f)["installedAddons"]:
                if want.get(a["addonID"]) == a["installedFile"]["id"] and a["addonID"] not in out:
                    out[a["addonID"]] = dict(a, _path=os.path.join(inst, "mods", a["installedFile"]["fileNameOnDisk"]))
    for pid, x in list(depscheck.EXTRA.items()) + list(depscheck.REPLACE.items()):
        if want.get(pid) == x["fileID"] and pid not in out:
            out[pid] = dict(addonID=pid, name=x["name"], webSiteURL=x["url"], _path=extra_jar(x),
                            installedFile=dict(id=x["fileID"], fileNameOnDisk=x["file"],
                                               gameVersion=x.get("sides", ["Client", "Server"])))
    missing = set(want) - set(out)
    if missing:
        raise SystemExit("package: no local copy of %d manifest files: %s" % (len(missing), sorted(missing)[:10]))
    return out


def has_content(jar):
    with zipfile.ZipFile(jar) as z:
        return any("/blockstates/" in n or (n.startswith("data/") and "/recipe" in n) for n in z.namelist())


def client_only(a):
    gv = a["installedFile"].get("gameVersion") or []
    return "Client" in gv and "Server" not in gv and not has_content(a["_path"])


def modlist_html(files):
    rows = "".join('<li><a href="%s">%s</a></li>\n' % (html.escape(a.get("webSiteURL") or ""), html.escape(a["name"]))
                   for a in sorted(files.values(), key=lambda a: a["name"].lower()))
    return "<ul>\n%s</ul>\n" % rows


def zip_dir(z, root, prefix, tops=None):
    n = 0
    for dp, _, fns in os.walk(root):
        rel_dir = os.path.relpath(dp, root).replace(os.sep, "/")
        if tops and rel_dir != "." and rel_dir.split("/")[0] not in tops:
            continue
        for fn in fns:
            if tops and rel_dir == ".":
                continue
            p = os.path.join(dp, fn)
            z.write(p, prefix + os.path.relpath(p, root).replace(os.sep, "/"))
            n += 1
    return n


def curseforge_zip(files):
    os.makedirs(settings.DIST, exist_ok=True)
    out = os.path.join(settings.DIST, "ATM10E-%s.zip" % APP_VERSION)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(os.path.join(settings.PACK, "manifest.json"), "manifest.json")
        z.writestr("modlist.html", modlist_html(files))
        n = zip_dir(z, os.path.join(settings.PACK, "overrides"), "overrides/")
    print("package: %s (%d override files, %.0f MB)" % (os.path.relpath(out, settings.ROOT), n,
                                                         os.path.getsize(out) / 2 ** 20))
    return out


START_BAT = r"""@echo off
rem ATM10E dedicated server. First run installs NeoForge %(nf)s, then starts the server.
cd /d "%%~dp0"
if not exist "libraries\net\neoforged\neoforge\%(nf)s" (
    if not exist neoforge-%(nf)s-installer.jar (
        echo Downloading the NeoForge %(nf)s installer...
        powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://maven.neoforged.net/releases/net/neoforged/neoforge/%(nf)s/neoforge-%(nf)s-installer.jar' -OutFile 'neoforge-%(nf)s-installer.jar'"
    )
    java -jar neoforge-%(nf)s-installer.jar --installServer || goto :fail
)
java @user_jvm_args.txt @libraries/net/neoforged/neoforge/%(nf)s/win_args.txt nogui %%*
goto :eof
:fail
echo NeoForge install failed. Is Java 21 on PATH?
pause
"""

START_SH = """#!/usr/bin/env sh
# ATM10E dedicated server. First run installs NeoForge %(nf)s, then starts the server.
cd "$(dirname "$0")"
if [ ! -d "libraries/net/neoforged/neoforge/%(nf)s" ]; then
    [ -f neoforge-%(nf)s-installer.jar ] || curl -fLo neoforge-%(nf)s-installer.jar \\
        "https://maven.neoforged.net/releases/net/neoforged/neoforge/%(nf)s/neoforge-%(nf)s-installer.jar"
    java -jar neoforge-%(nf)s-installer.jar --installServer || exit 1
fi
exec java @user_jvm_args.txt @libraries/net/neoforged/neoforge/%(nf)s/unix_args.txt nogui "$@"
"""

JVM_ARGS = """# Memory for the ATM10E server. 10 GB suits a few players; raise -Xmx for more.
-Xms6G
-Xmx10G
"""

SERVER_README = """All The Mods 10 Extended (ATM10E) %(ver)s, dedicated server
================================================================

Needs Java 21 on PATH.

1. Run startserver.bat (Windows) or startserver.sh (Linux). The first run downloads and
   installs NeoForge %(nf)s, then the server stops and asks you to accept the Minecraft
   EULA: read it and set eula=true in eula.txt yourself.
2. Run the start script again.

Memory is set in user_jvm_args.txt. Players install the matching client from the
ATM10E CurseForge import zip of the same version.

%(n)d mods. Client-only mods left out of this pack:
%(left)s
"""


def server_pack(files):
    root = os.path.join(settings.DIST, "ATM10E-%s-server" % APP_VERSION)
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "mods"))
    kept, left = 0, []
    for a in sorted(files.values(), key=lambda a: a["name"].lower()):
        if client_only(a):
            left.append(a["name"])
            continue
        shutil.copy2(a["_path"], os.path.join(root, "mods", a["installedFile"]["fileNameOnDisk"]))
        kept += 1
    ov = os.path.join(settings.PACK, "overrides")
    for fn in sorted(os.listdir(os.path.join(ov, "mods"))) if os.path.isdir(os.path.join(ov, "mods")) else []:
        if fn.endswith(".jar"):   # ATM10E's own jars (the name mod), not on CurseForge
            shutil.copy2(os.path.join(ov, "mods", fn), os.path.join(root, "mods", fn))
            kept += 1
    for top in SERVER_TOPS:
        if os.path.isdir(os.path.join(ov, top)):
            shutil.copytree(os.path.join(ov, top), os.path.join(root, top))
    if os.path.isfile(os.path.join(ov, "server-icon.png")):   # the server list icon
        shutil.copy2(os.path.join(ov, "server-icon.png"), os.path.join(root, "server-icon.png"))
    fill = {"nf": NEOFORGE, "ver": APP_VERSION, "n": kept, "left": "\n".join("  - " + x for x in left)}
    with open(os.path.join(root, "startserver.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(START_BAT % fill)
    with open(os.path.join(root, "startserver.sh"), "w", encoding="ascii", newline="\n") as f:
        f.write(START_SH % fill)
    with open(os.path.join(root, "user_jvm_args.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write(JVM_ARGS)
    with open(os.path.join(root, "README-server.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(SERVER_README % fill)
    out = root + ".zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dp, _, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                info = zipfile.ZipInfo.from_file(p, os.path.relpath(p, root).replace(os.sep, "/"))
                if fn.endswith(".sh"):
                    info.external_attr = 0o755 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with open(p, "rb") as f:
                    z.writestr(info, f.read())
    print("package: %s (%d mods, %d client-only left out, %.0f MB)" % (
        os.path.relpath(out, settings.ROOT), kept, len(left), os.path.getsize(out) / 2 ** 20))
    return out, left


def stamp_version():
    """Better Compatibility Checker shows the pack name and version in the title bar, the menu
    and the server list, and warns on a client/server mismatch: keep it equal to APP_VERSION."""
    for rel in ("overlay", "overrides"):
        p = os.path.join(settings.PACK, rel, "config", "bcc-common.toml")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                t = f.read()
            t2 = re.sub(r'(?m)^(\s*modpackVersion\s*=\s*)".*"', r'\g<1>"%s"' % APP_VERSION, t)
            if t2 != t:
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(t2)


PATCH_NAME = "ATM10E-%s-patch-extract-into-profile.zip"


def _vkey(v):
    return tuple(int(x) for x in v.split("."))


def _mods(z):
    return sorted((f["projectID"], f["fileID"]) for f in json.loads(z.read("manifest.json"))["files"])


def patch_zip():
    """Patch from the oldest earlier release with the same mods to this one, or None.

    A patch can add and replace files but not delete them, so files gone since the baseline
    are listed in the readme for removing by hand."""
    cur_path = os.path.join(settings.DIST, "ATM10E-%s.zip" % APP_VERSION)
    pat = re.compile(r"^ATM10E-(\d+\.\d+\.\d+)\.zip$")
    older = sorted((m.group(1) for m in map(pat.match, os.listdir(settings.DIST))
                    if m and _vkey(m.group(1)) < _vkey(APP_VERSION)), key=_vkey, reverse=True)
    with zipfile.ZipFile(cur_path) as cur:
        mods = _mods(cur)
        base = None
        for v in older:   # newest first; walk back while the mod list stays the same
            with zipfile.ZipFile(os.path.join(settings.DIST, "ATM10E-%s.zip" % v)) as z:
                if _mods(z) != mods:
                    break
            base = v
        if not base:
            print("package: no patch zip: the mods changed since %s, so friends re-import the full zip"
                  % (older[0] if older else "the last release"))
            return None
        with zipfile.ZipFile(os.path.join(settings.DIST, "ATM10E-%s.zip" % base)) as old:
            def files(z):
                return {i.filename[len("overrides/"):]: i for i in z.infolist()
                        if i.filename.startswith("overrides/") and not i.is_dir()}
            new_f, old_f = files(cur), files(old)
            changed = sorted(n for n, i in new_f.items()
                             if n not in old_f or old_f[n].CRC != i.CRC or old_f[n].file_size != i.file_size
                             or cur.read(i) != old.read(old_f[n]))
            gone = sorted(set(old_f) - set(new_f))
            # named so nobody mistakes it for the importable zip: it has no manifest.json
            out = os.path.join(settings.DIST, PATCH_NAME % APP_VERSION)
            readme = "ATM10E-%s-patch.txt" % APP_VERSION
            note = [
                "ATM10E %s patch, for a profile on ATM10E %s or later." % (APP_VERSION, base),
                "",
                "Do not import this zip in CurseForge: it only updates a profile you already have.",
                "",
                "1. In CurseForge, right-click the ATM10E profile and choose Open Folder.",
                "2. Extract this zip into that folder. Replace the files when asked.",
                "3. Start the game. The title bar should say %s." % APP_VERSION,
                "",
                "On a version older than %s? Import the full ATM10E-%s.zip instead." % (base, APP_VERSION),
            ]
            if gone:
                note += ["", "Also delete these files from the profile folder:"] + ["  " + g for g in gone]
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for n in changed:
                    z.writestr(n, cur.read(new_f[n]))
                z.writestr(readme, "\r\n".join(note) + "\r\n")
    print("package: %s (%d changed file(s), %d to delete, from %s, %d KB)"
          % (os.path.relpath(out, settings.ROOT), len(changed), len(gone), base, os.path.getsize(out) // 1024))
    return out


def _make_updater():
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_updater", os.path.join(settings.ROOT, "tools", "make_updater.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod



def build():
    stamp_version()
    name_mod()
    _make_updater().build_online()   # Update-ATM10E.bat: in every profile and on the release page
    files = chosen_files()
    curseforge_zip(files)
    patch_zip()   # Update-ATM10E.bat downloads this from the release
    _, left = server_pack(files)
    print("package: client-only, not on the server: " + ", ".join(left))
