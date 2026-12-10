"""The ATM10E download page on the Optiplex: http://<optiplex>/atm10e/, behind one shared password.

  setup              one-time, interactive: makes the folder, asks for the friends' password and
                     adds /atm10e/ to the port-80 nginx site (asks for the Optiplex sudo password)
  setup --password   the same, but always asks for a new friends' password
  publish            upload the newest dist/ATM10E-<version>.zip plus a generated index.html

The Optiplex's ssh login comes from `optiplex` in config/settings.toml. Neither password ever
passes through this script: sudo and openssl read them on the Optiplex's own terminal.
"""
import glob
import html
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from atm10e import settings  # noqa: E402

WEB = "/var/www/sites/atm10e"
SSH = ["-o", "ConnectTimeout=8"]

# Runs as root on the Optiplex. Safe to run again: it rewrites the same snippet, keeps the
# existing password unless asked, and only adds the include line once.
SETUP = r"""#!/bin/bash
set -eu
SITE=$(readlink -f /etc/nginx/sites-enabled/default)
WEB=/var/www/sites/atm10e
SNIP=/etc/nginx/snippets/atm10e.conf
PW=/etc/nginx/atm10e.htpasswd
OWNER=${SUDO_USER:-lexx}

install -d -o "$OWNER" -g "$OWNER" -m 755 "$WEB"

cat > "$SNIP" <<'EOF'
# ATM10E pack download, private play only. ATM10E's `run.bat download publish` fills the folder.
location = /atm10e { return 301 /atm10e/; }
location ^~ /atm10e/ {
    alias /var/www/sites/atm10e/;
    index index.html;
    autoindex off;
    auth_basic "ATM10E";
    auth_basic_user_file /etc/nginx/atm10e.htpasswd;
    add_header X-Robots-Tag "noindex, nofollow" always;
}
EOF
chmod 644 "$SNIP"

if [ ! -s "$PW" ] || [ "${1:-}" = "--password" ]; then
    echo
    read -rp "Username your friends will type [atm10e]: " U
    U=${U:-atm10e}
    echo "Now the password your friends will type (asked twice, not shown):"
    H=$(openssl passwd -apr1)
    printf '%s:%s\n' "$U" "$H" > "$PW.new"
    chown root:www-data "$PW.new"
    chmod 640 "$PW.new"
    mv "$PW.new" "$PW"
fi

BACKUP=""
if ! grep -q "snippets/atm10e.conf" "$SITE"; then
    BACKUP="/root/nginx-default.before-atm10e.$(date +%Y%m%d%H%M%S)"
    cp -p "$SITE" "$BACKUP"
    sed -i '0,/^\s*server_name _;/s//&\n\tinclude snippets\/atm10e.conf;/' "$SITE"
    if ! grep -q "snippets/atm10e.conf" "$SITE"; then
        cp -p "$BACKUP" "$SITE"
        echo "No 'server_name _;' line in $SITE, so nothing was changed."
        exit 1
    fi
fi

if nginx -t; then
    systemctl reload nginx
    echo "ATM10E download is set up at /atm10e/."
else
    [ -n "$BACKUP" ] && cp -p "$BACKUP" "$SITE"
    rm -f "$SNIP"
    echo "nginx rejected the change; the site file was put back."
    exit 1
fi
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>ATM10E {version}</title>
<style>
  body {{ margin: 0; background: #14161c; color: #e4e6ec; font: 16px/1.6 "Segoe UI", system-ui, sans-serif; }}
  main {{ max-width: 680px; margin: 0 auto; padding: 40px 20px 64px; }}
  h1 {{ margin: 0; font-size: 32px; }}
  h2 {{ margin: 36px 0 8px; font-size: 19px; }}
  .sub {{ color: #9aa0ae; margin: 4px 0 28px; }}
  a.get {{ display: inline-block; padding: 12px 20px; border-radius: 10px; background: #e8a33d; color: #14161c;
           font-weight: 700; text-decoration: none; }}
  .meta {{ color: #9aa0ae; font-size: 14px; margin-top: 8px; }}
  li {{ margin: 6px 0; }}
  b {{ color: #fff; }}
  code {{ background: #232733; padding: 1px 6px; border-radius: 5px; }}
</style>
</head>
<body>
<main>
  <h1>All The Mods 10 Extended</h1>
  <p class="sub">Version {version} &middot; built {date} &middot; private pack for our server</p>

  <a class="get" href="{zip}" download>Download {zip}</a>
  <p class="meta">{size} &middot; CurseForge import zip. CurseForge downloads the mods itself.</p>

  <h2>Install</h2>
  <ol>
    <li>Open the <b>CurseForge</b> app and go to <b>Minecraft</b>.</li>
    <li>Click <b>Create Custom Profile</b>, then <b>Import</b> (top right) and pick the zip you downloaded.</li>
    <li>Wait while CurseForge downloads every mod. The first time takes a while.</li>
    <li>Give it about <b>10&ndash;12 GB</b> of memory: right-click the profile &rarr; <b>Profile Options</b> &rarr;
        <b>Allocated Memory</b>. More than that makes it slower, not faster.</li>
    <li>Press <b>Play</b> and join the server.</li>
  </ol>

  <h2>Updating</h2>
  <p>When a new version is posted, download it here and import it again. Your worlds and settings in the
     old profile stay where they are.</p>
</main>
</body>
</html>
"""


def host():
    h = settings.load().get("optiplex", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+@[A-Za-z0-9.-]+", h):
        raise SystemExit("Set optiplex = \"user@address\" in config/settings.toml first.")
    return h


def run(args):
    print("  > " + " ".join(a for a in args if not a.startswith("ConnectTimeout")))
    return subprocess.run(args).returncode


def setup(force_password):
    h = host()
    fd, local = tempfile.mkstemp(suffix=".sh")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(SETUP)
    try:
        if run(["scp", *SSH, local, h + ":/tmp/atm10e-setup.sh"]):
            raise SystemExit("Could not copy the setup script to the Optiplex.")
    finally:
        os.remove(local)
    arg = " --password" if force_password else ""
    print("\nThe Optiplex will ask for its sudo password, then (first time) the friends' password.\n")
    code = run(["ssh", "-t", *SSH, h, "sudo bash /tmp/atm10e-setup.sh%s; s=$?; rm -f /tmp/atm10e-setup.sh; exit $s" % arg])
    if code:
        raise SystemExit("Setup failed (exit %d); see the messages above." % code)
    check(h)


def newest_zip():
    zips = [p for p in glob.glob(os.path.join(settings.DIST, "ATM10E-*.zip")) if not p.endswith("-server.zip")]
    if not zips:
        raise SystemExit("No dist/ATM10E-<version>.zip yet: run `run.bat package` first.")
    return max(zips, key=os.path.getmtime)


def publish():
    from atm10e.constants import APP_VERSION, BUILD_DATE
    h = host()
    z = newest_zip()
    name = os.path.basename(z)
    if name != "ATM10E-%s.zip" % APP_VERSION:
        raise SystemExit("%s does not match version %s: run `run.bat package` again." % (name, APP_VERSION))
    page = PAGE.format(version=html.escape(APP_VERSION), date=html.escape(BUILD_DATE), zip=html.escape(name),
                       size="%.0f MB" % (os.path.getsize(z) / 1e6))
    fd, local = tempfile.mkstemp(suffix=".html")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    try:
        # Upload under temporary names, then swap them in, so nobody downloads half a zip.
        if run(["scp", *SSH, z, "%s:%s/.%s.part" % (h, WEB, name)]) or \
           run(["scp", *SSH, local, "%s:%s/.index.html.part" % (h, WEB)]):
            raise SystemExit("Upload failed. Has `run.bat download setup` been run?")
    finally:
        os.remove(local)
    swap = ("cd {w} && mv -f .{n}.part {n} && mv -f .index.html.part index.html && chmod 644 {n} index.html"
            " && find . -maxdepth 1 -name 'ATM10E-*.zip' ! -name {n} -delete && ls -la").format(w=WEB, n=name)
    if run(["ssh", *SSH, h, swap]):
        raise SystemExit("Could not put the new files in place.")
    check(h)
    print("\nPublished %s. Friends open http://<your public address>/atm10e/ and type the shared password." % name)


def check(h):
    """Without the password the page must answer 401, never 200 or 404."""
    url = "http://%s/atm10e/" % h.split("@", 1)[1]
    try:
        urllib.request.urlopen(url, timeout=8)
        raise SystemExit("%s opened WITHOUT a password - stop and check the nginx snippet." % url)
    except urllib.error.HTTPError as e:
        if e.code != 401:
            raise SystemExit("%s answered %d; expected 401 (password required)." % (url, e.code))
    print("check: %s asks for the password (401) - good." % url)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "setup":
        setup("--password" in sys.argv[2:])
    elif cmd == "publish":
        publish()
    elif cmd == "check":
        check(host())
    else:
        print(__doc__)
        sys.exit(1 if cmd else 0)


if __name__ == "__main__":
    main()
