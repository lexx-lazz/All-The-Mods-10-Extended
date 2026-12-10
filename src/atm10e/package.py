"""Package ATM10E: the CurseForge import zip and the dedicated-server pack.

Both are built from pack/ (run `run.bat build` first). The server pack's mods are the
manifest's exact files, copied from the source instances where they are already on disk,
minus client-only mods: CurseForge tags the file Client and not Server, and the jar
registers no blocks or recipes (a content mod is never left off the server).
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
    for top in SERVER_TOPS:
        if os.path.isdir(os.path.join(ov, top)):
            shutil.copytree(os.path.join(ov, top), os.path.join(root, top))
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


def build():
    stamp_version()
    files = chosen_files()
    curseforge_zip(files)
    _, left = server_pack(files)
    print("package: client-only, not on the server: " + ", ".join(left))
