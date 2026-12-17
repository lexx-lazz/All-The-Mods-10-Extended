"""Build a one-file Windows updater from a patch zip.

The result, dist/Update-ATM10E-<version>.bat, is the only thing a friend downloads: double-click it
and it finds every ATM10E profile in CurseForge by itself, writes the patch's files into each one,
then reads them back to prove they landed. Nobody unzips anything or picks a folder, which is the
step that went wrong every time a patch was installed by hand.

The patch zip rides inside the .bat as base64 after a marker line; the batch part hands over to
PowerShell, which reads the file back and does the work.

    python tools/make_updater.py [version]
"""
import base64
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from atm10e.constants import APP_VERSION  # noqa: E402

MARKER = "::ATM10E-PATCH-DATA::"

BAT = r"""@echo off
title ATM10E updater __VERSION__
echo.
echo   ATM10E updater - installs version __VERSION__
echo   ------------------------------------------
echo.
set "ATM10E_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:ATM10E_SELF -Raw) -split '#PS-START#')[2]"
echo.
pause
exit /b
#PS-START#
$ErrorActionPreference = 'Stop'
$version = '__VERSION__'
$minimum = '0.1.4'
$self = $env:ATM10E_SELF
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Say($text, $colour = 'Gray') { Write-Host ('  ' + $text) -ForegroundColor $colour }

# Minecraft must be closed: a running game holds files open and would not load new blocks anyway.
$java = Get-Process javaw, java -ErrorAction SilentlyContinue
if ($java -and -not $env:ATM10E_UPDATER_TEST) {
  Say 'Minecraft (or another Java program) is still running.' Yellow
  Say 'Close Minecraft completely, then double-click this updater again.' Yellow
  return
}

# Every place CurseForge keeps profiles: its default folder, plus any "...\minecraft\Instances"
# up to three folders deep on each drive (a custom location set in CurseForge's settings).
$roots = New-Object System.Collections.Generic.List[string]
if ($env:ATM10E_INSTANCES) { $roots.Add($env:ATM10E_INSTANCES) }
else {
  $roots.Add((Join-Path $env:USERPROFILE 'curseforge\minecraft\Instances'))
  foreach ($drive in Get-PSDrive -PSProvider FileSystem) {
    $top = $drive.Root
    if (-not (Test-Path -LiteralPath $top)) { continue }
    foreach ($a in Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue) {
      foreach ($b in @($a) + @(Get-ChildItem -LiteralPath $a.FullName -Directory -ErrorAction SilentlyContinue)) {
        $candidate = Join-Path $b.FullName 'minecraft\Instances'
        if (Test-Path -LiteralPath $candidate) { $roots.Add($candidate) }
      }
    }
  }
}

$profiles = @()
foreach ($root in ($roots | Select-Object -Unique)) {
  if (-not (Test-Path -LiteralPath $root)) { continue }
  foreach ($dir in Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue) {
    $bcc = Join-Path $dir.FullName 'config\bcc-common.toml'
    if (-not (Test-Path -LiteralPath $bcc)) { continue }
    if ((Get-Content -LiteralPath $bcc -Raw) -notmatch 'modpackName\s*=\s*"All The Mods 10 Extended"') { continue }
    $profiles += $dir.FullName
  }
}

if ($env:ATM10E_UPDATER_LIST) { $profiles | ForEach-Object { Say ('found: ' + $_) }; return }
if (-not $profiles) {
  Say 'No ATM10E profile was found in CurseForge.' Red
  Say 'Import ATM10E-__VERSION__.zip in CurseForge (Create Custom Profile > Import) instead.' Red
  return
}

# The patch, carried at the end of this file after the marker line.
$text = Get-Content -LiteralPath $self -Raw
$data = [Convert]::FromBase64String((($text -split '__MARKER__')[2]).Trim())
$zip = New-Object System.IO.Compression.ZipArchive((New-Object System.IO.MemoryStream(,$data)))
$entries = @($zip.Entries | Where-Object { $_.Name -and $_.FullName -notlike '*-patch.txt' })

$ok = 0
foreach ($prof in $profiles) {
  $name = Split-Path $prof -Leaf
  $bcc = Get-Content -LiteralPath (Join-Path $prof 'config\bcc-common.toml') -Raw
  $have = if ($bcc -match 'modpackVersion\s*=\s*"([^"]+)"') { $Matches[1] } else { '0.0.0' }
  if ([version]$have -lt [version]$minimum) {
    Say ('"' + $name + '" is on ' + $have + ', too old for this update.') Yellow
    Say ('Import ATM10E-' + $version + '.zip in CurseForge instead (your progress is on the server).') Yellow
    continue
  }
  Say ('Updating "' + $name + '" from ' + $have + ' to ' + $version + ' ...')
  $bad = 0
  foreach ($entry in $entries) {
    $target = Join-Path $prof ($entry.FullName -replace '/', '\')
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    $in = $entry.Open(); $buffer = New-Object System.IO.MemoryStream; $in.CopyTo($buffer); $in.Close()
    $bytes = $buffer.ToArray()
    [System.IO.File]::WriteAllBytes($target, $bytes)
    $back = [System.IO.File]::ReadAllBytes($target)
    if ($back.Length -ne $bytes.Length -or [Convert]::ToBase64String($back) -ne [Convert]::ToBase64String($bytes)) { $bad++ }
  }
  if ($bad -eq 0) {
    Say ('Done: "' + $name + '" is now ATM10E ' + $version + ' (' + $entries.Count + ' files checked).') Green
    $ok++
  } else {
    Say ('"' + $name + '": ' + $bad + ' file(s) did not write correctly. Close Minecraft and run this again.') Red
  }
}
if ($ok) { Say ('Start Minecraft. The title bar should say ' + $version + '.') Green }
return
#PS-START#
"""


def build(version=APP_VERSION):
    dist = os.path.join(ROOT, "dist")
    patch = os.path.join(dist, "ATM10E-%s-patch-extract-into-profile.zip" % version)
    data = base64.b64encode(open(patch, "rb").read()).decode("ascii")
    lines = [data[i:i + 76] for i in range(0, len(data), 76)]
    body = BAT.replace("__VERSION__", version).replace("__MARKER__", MARKER)
    text = body + "\r\n" + MARKER + "\r\n" + "\r\n".join(lines) + "\r\n"
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    out = os.path.join(dist, "Update-ATM10E-%s.bat" % version)
    with open(out, "w", encoding="ascii", newline="") as fh:
        fh.write(text)
    print("updater: %s (%d KB)" % (out, os.path.getsize(out) // 1024))
    return out


# ---- the self-updating updater ----------------------------------------------------------------
# "Update-ATM10E.bat" ships in every profile (pack/overlay -> overrides) and on every release page. Double-clicked, it asks
# GitHub for the newest release, downloads that release's patch and installs it, so nobody has to
# download anything by hand. The batch part keeps everything after PowerShell on ONE line: cmd
# reads a .bat as it runs, and the patch may replace this very file.
REPO = "lexx-lazz/All-The-Mods-10-Extended"
ONLINE_NAME = "Update-ATM10E.bat"   # the same name on the release page and in the profile

ONLINE = r"""@echo off
title ATM10E updater
echo.
echo   ATM10E updater - gets the newest version from GitHub
echo   ----------------------------------------------------
echo.
set "ATM10E_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content -LiteralPath $env:ATM10E_SELF -Raw) -split '#PS-START#')[2]" & echo. & pause & exit /b
#PS-START#
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads crawl in Windows PowerShell
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$repo = if ($env:ATM10E_REPO) { $env:ATM10E_REPO } else { '__REPO__' }
$self = $env:ATM10E_SELF
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Say($text, $colour = 'Gray') { Write-Host ('  ' + $text) -ForegroundColor $colour }

$java = Get-Process javaw, java -ErrorAction SilentlyContinue
if ($java -and -not $env:ATM10E_UPDATER_TEST) {
  Say 'Minecraft (or another Java program) is still running.' Yellow
  Say 'Close Minecraft completely, then double-click this updater again.' Yellow
  return
}

# The newest release on GitHub.
try {
  $rel = Invoke-RestMethod -UseBasicParsing -Headers @{ 'User-Agent' = 'ATM10E-updater' } -Uri ('https://api.github.com/repos/' + $repo + '/releases/latest')
} catch {
  Say ('Could not reach GitHub: ' + $_.Exception.Message) Red
  Say 'Check your internet connection and try again.' Red
  return
}
$latest = $rel.tag_name -replace '^v', ''
Say ('Newest ATM10E on GitHub: ' + $latest)

# The profiles to update: the one this file sits in, else every ATM10E profile CurseForge has.
function Get-PackVersion($dir) {
  $bcc = Join-Path $dir 'config\bcc-common.toml'
  if (-not (Test-Path -LiteralPath $bcc)) { return $null }
  $t = Get-Content -LiteralPath $bcc -Raw
  if ($t -notmatch 'modpackName\s*=\s*"All The Mods 10 Extended"') { return $null }
  if ($t -match 'modpackVersion\s*=\s*"([^"]+)"') { return $Matches[1] } else { return '0.0.0' }
}
$profiles = @()
$here = Split-Path $self -Parent
if ((Get-PackVersion $here) -and -not $env:ATM10E_INSTANCES) { $profiles = @($here) }
else {
  $roots = New-Object System.Collections.Generic.List[string]
  if ($env:ATM10E_INSTANCES) { $roots.Add($env:ATM10E_INSTANCES) }
  else {
    $roots.Add((Join-Path $env:USERPROFILE 'curseforge\minecraft\Instances'))
    foreach ($drive in Get-PSDrive -PSProvider FileSystem) {
      $top = $drive.Root
      if (-not (Test-Path -LiteralPath $top)) { continue }
      foreach ($a in Get-ChildItem -LiteralPath $top -Directory -ErrorAction SilentlyContinue) {
        foreach ($b in @($a) + @(Get-ChildItem -LiteralPath $a.FullName -Directory -ErrorAction SilentlyContinue)) {
          $candidate = Join-Path $b.FullName 'minecraft\Instances'
          if (Test-Path -LiteralPath $candidate) { $roots.Add($candidate) }
        }
      }
    }
  }
  foreach ($root in ($roots | Select-Object -Unique)) {
    if (-not (Test-Path -LiteralPath $root)) { continue }
    foreach ($dir in Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue) {
      if (Get-PackVersion $dir.FullName) { $profiles += $dir.FullName }
    }
  }
}
if (-not $profiles) {
  Say 'No ATM10E profile was found in CurseForge.' Red
  Say ('Import ATM10E-' + $latest + '.zip from the release page instead (Create Custom Profile > Import).') Red
  if (-not $env:ATM10E_UPDATER_TEST) { Start-Process $rel.html_url }
  return
}
$todo = @($profiles | Where-Object { [version](Get-PackVersion $_) -lt [version]$latest })
foreach ($p in $profiles) { if ($todo -notcontains $p) { Say ('"' + (Split-Path $p -Leaf) + '" is already on ' + (Get-PackVersion $p) + '.') Green } }
if (-not $todo) { return }

# That release's patch. Its readme names the oldest version it can update and any files to delete.
$asset = $rel.assets | Where-Object { $_.name -like '*-patch-extract-into-profile.zip' } | Select-Object -First 1
$data = $null; $minimum = $latest; $gone = @()
if ($asset) {
  Say ('Downloading the ' + $latest + ' update (' + [math]::Round($asset.size / 1MB, 1) + ' MB) ...')
  $tmp = Join-Path $env:TEMP ('atm10e-' + $latest + '-patch.zip')
  Invoke-WebRequest -UseBasicParsing -Headers @{ 'User-Agent' = 'ATM10E-updater' } -Uri $asset.browser_download_url -OutFile $tmp
  $data = [System.IO.File]::ReadAllBytes($tmp); Remove-Item -LiteralPath $tmp -Force
  if ($data.Length -ne $asset.size) { Say 'The download was incomplete. Run this again.' Red; return }
  $zip = New-Object System.IO.Compression.ZipArchive((New-Object System.IO.MemoryStream(,$data)))
  $readme = $zip.Entries | Where-Object { $_.FullName -like '*-patch.txt' } | Select-Object -First 1
  if ($readme) {
    $r = New-Object System.IO.StreamReader($readme.Open()); $note = $r.ReadToEnd(); $r.Close()
    if ($note -match 'for a profile on ATM10E (\d+\.\d+\.\d+) or later') { $minimum = $Matches[1] }
    if ($note -match '(?s)Also delete these files from the profile folder:(.*)$') {
      $gone = @($Matches[1] -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    }
  }
  $entries = @($zip.Entries | Where-Object { $_.Name -and $_.FullName -notlike '*-patch.txt' })
}

$ok = 0
foreach ($prof in $todo) {
  $name = Split-Path $prof -Leaf
  $have = Get-PackVersion $prof
  if (-not $data -or [version]$have -lt [version]$minimum) {
    if (-not $data) { Say ('"' + $name + '": ' + $latest + ' adds or changes mods, so it has to be imported fresh.') Yellow }
    else { Say ('"' + $name + '" is on ' + $have + ', too old to update to ' + $latest + ' in place.') Yellow }
    Say ('Import ATM10E-' + $latest + '.zip in CurseForge (opening the download page now). Your progress is on the server.') Yellow
    if (-not $env:ATM10E_UPDATER_TEST) { Start-Process $rel.html_url }
    continue
  }
  Say ('Updating "' + $name + '" from ' + $have + ' to ' + $latest + ' ...')
  $bad = 0
  foreach ($entry in $entries) {
    $target = Join-Path $prof ($entry.FullName -replace '/', '\')
    New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
    $in = $entry.Open(); $buffer = New-Object System.IO.MemoryStream; $in.CopyTo($buffer); $in.Close()
    $bytes = $buffer.ToArray()
    [System.IO.File]::WriteAllBytes($target, $bytes)
    $back = [System.IO.File]::ReadAllBytes($target)
    if ($back.Length -ne $bytes.Length -or [Convert]::ToBase64String($back) -ne [Convert]::ToBase64String($bytes)) { $bad++ }
  }
  foreach ($g in $gone) {
    $target = Join-Path $prof ($g -replace '/', '\')
    if (Test-Path -LiteralPath $target -PathType Leaf) { Remove-Item -LiteralPath $target -Force }
  }
  if ($bad -eq 0) {
    Say ('Done: "' + $name + '" is now ATM10E ' + $latest + ' (' + $entries.Count + ' files checked).') Green
    $ok++
  } else {
    Say ('"' + $name + '": ' + $bad + ' file(s) did not write correctly. Close Minecraft and run this again.') Red
  }
}
if ($ok) { Say ('Start Minecraft. The title bar should say ' + $latest + '.') Green }
return
#PS-START#
"""


# ---- the Mac updater ----------------------------------------------------------------------------
# The same job for macOS. Written for the bash 3.2 and BSD tools every Mac has (curl, unzip, cmp):
# no jq, no python, no bash 4 features. A downloaded file loses its execute bit, so players run it
# with `bash`, which also keeps Gatekeeper out of the way.
MAC_NAME = "Update-ATM10E.command"

MAC = r"""#!/bin/bash
# ATM10E updater for macOS: gets the newest version from GitHub and installs it into your
# CurseForge ATM10E profile. To run it: open Terminal, type   bash   and a space, drag this file
# into the Terminal window, press Return.
repo="${ATM10E_REPO:-__REPO__}"
say() { printf '  %s\n' "$*"; }
finish() { echo; [ -z "$ATM10E_UPDATER_TEST" ] && read -r -p "  Press Return to close." _; exit "${1:-0}"; }
vnum() { echo "$1" | awk -F. '{ printf "%05d%05d%05d", $1, $2, $3 }'; }   # 1.10.2 -> sortable

echo; say "ATM10E updater - gets the newest version from GitHub"; say "----------------------------------------------------"; echo

if [ -z "$ATM10E_UPDATER_TEST" ] && pgrep -x java >/dev/null ; then
  say "Minecraft (or another Java program) is still running."
  say "Quit Minecraft completely, then run this updater again."; finish 1
fi

json=$(curl -fsSL -H 'User-Agent: ATM10E-updater' "https://api.github.com/repos/$repo/releases/latest") || {
  say "Could not reach GitHub. Check your internet connection and try again."; finish 1; }
latest=$(printf '%s' "$json" | grep -o '"tag_name": *"[^"]*"' | head -1 | sed 's/.*"v\{0,1\}\([^"]*\)"$/\1/')
page=$(printf '%s' "$json" | grep -o '"html_url": *"[^"]*/releases/tag/[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
patch_url=$(printf '%s' "$json" | grep -o '"browser_download_url": *"[^"]*-patch-extract-into-profile\.zip"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
[ -n "$latest" ] || { say "GitHub's answer made no sense. Try again later."; finish 1; }
say "Newest ATM10E on GitHub: $latest"

packver() {   # prints the profile's ATM10E version, or nothing if it is not an ATM10E profile
  f="$1/config/bcc-common.toml"; [ -f "$f" ] || return
  grep -q 'modpackName *= *"All The Mods 10 Extended"' "$f" || return
  v=$(grep -o 'modpackVersion *= *"[^"]*"' "$f" | sed 's/.*"\([^"]*\)"$/\1/'); echo "${v:-0.0.0}"
}

here=$(cd "$(dirname "$0")" && pwd)
profiles=()
if [ -z "$ATM10E_INSTANCES" ] && [ -n "$(packver "$here")" ]; then profiles=("$here")
else
  for root in "${ATM10E_INSTANCES:-$HOME/Documents/curseforge/minecraft/Instances}" "$HOME/curseforge/minecraft/Instances"; do
    [ -d "$root" ] || continue
    for d in "$root"/*/; do d="${d%/}"; [ -n "$(packver "$d")" ] && profiles+=("$d"); done
    [ -n "$ATM10E_INSTANCES" ] && break
  done
fi
if [ ${#profiles[@]} -eq 0 ]; then
  say "No ATM10E profile was found in CurseForge."
  say "Import ATM10E-$latest.zip in CurseForge instead (opening the download page)."
  [ -z "$ATM10E_UPDATER_TEST" ] && [ -n "$page" ] && open "$page"; finish 1
fi

tmp=$(mktemp -d "${TMPDIR:-/tmp}/atm10e.XXXXXX"); trap 'rm -rf "$tmp"' EXIT
minimum="$latest"; have_patch=""
if [ -n "$patch_url" ]; then
  needs=""; for p in "${profiles[@]}"; do [ "$(vnum "$(packver "$p")")" \< "$(vnum "$latest")" ] && needs=1; done
  if [ -n "$needs" ]; then
    say "Downloading the $latest update ..."
    curl -fsSL -H 'User-Agent: ATM10E-updater' -o "$tmp/patch.zip" "$patch_url" && unzip -qo "$tmp/patch.zip" -d "$tmp/files" || {
      say "The download failed. Run this again."; finish 1; }
    note=$(ls "$tmp/files"/*-patch.txt 2>/dev/null | head -1)
    if [ -n "$note" ]; then
      m=$(tr -d '\r' < "$note" | grep -o 'for a profile on ATM10E [0-9.]* or later' | awk '{print $6}')
      [ -n "$m" ] && minimum="$m"
      tr -d '\r' < "$note" | sed -n '/Also delete these files/,$p' | tail -n +2 | sed 's/^ *//' | grep -v '^$' > "$tmp/gone.txt"
      rm -f "$note"
    fi
    have_patch=1
  fi
fi

ok=0
for prof in "${profiles[@]}"; do
  name=$(basename "$prof"); have=$(packver "$prof")
  if [ ! "$(vnum "$have")" \< "$(vnum "$latest")" ]; then say "\"$name\" is already on $have."; continue; fi
  if [ -z "$have_patch" ] || [ "$(vnum "$have")" \< "$(vnum "$minimum")" ]; then
    if [ -z "$patch_url" ]; then say "\"$name\": $latest adds or changes mods, so it has to be imported fresh."
    else say "\"$name\" is on $have, too old to update to $latest in place."; fi
    say "Import ATM10E-$latest.zip in CurseForge (opening the download page now). Your progress is on the server."
    [ -z "$ATM10E_UPDATER_TEST" ] && [ -n "$page" ] && open "$page"; continue
  fi
  say "Updating \"$name\" from $have to $latest ..."
  bad=0; n=0
  while IFS= read -r f; do
    rel="${f#$tmp/files/}"; mkdir -p "$prof/$(dirname "$rel")"
    cp -f "$f" "$prof/$rel" && cmp -s "$f" "$prof/$rel" || bad=$((bad+1)); n=$((n+1))
  done < <(find "$tmp/files" -type f)
  [ -f "$tmp/gone.txt" ] && while IFS= read -r g; do [ -f "$prof/$g" ] && rm -f "$prof/$g"; done < "$tmp/gone.txt"
  if [ $bad -eq 0 ]; then say "Done: \"$name\" is now ATM10E $latest ($n files checked)."; ok=$((ok+1))
  else say "\"$name\": $bad file(s) did not write correctly. Quit Minecraft and run this again."; fi
done
[ $ok -gt 0 ] && say "Start Minecraft. The title bar should say $latest."
finish 0
"""


def build_online():
    """Write Update-ATM10E.bat into pack/overlay, pack/overrides and dist (CRLF)."""
    text = ONLINE.replace("__REPO__", REPO).replace("\r\n", "\n").replace("\n", "\r\n")
    out = []
    for path in (os.path.join(ROOT, "pack", "overlay", ONLINE_NAME), os.path.join(ROOT, "pack", "overrides", ONLINE_NAME),
                 os.path.join(ROOT, "dist", ONLINE_NAME)):
        with open(path, "w", encoding="ascii", newline="") as fh:
            fh.write(text)
        out.append(path)
    mac_text = MAC.replace("__REPO__", REPO).replace("\r\n", "\n")
    for path in (os.path.join(ROOT, "pack", "overlay", MAC_NAME), os.path.join(ROOT, "pack", "overrides", MAC_NAME),
                 os.path.join(ROOT, "dist", MAC_NAME)):
        with open(path, "w", encoding="ascii", newline="\n") as fh:
            fh.write(mac_text)
        out.append(path)
    print("updater: %s and %s (in every profile and on the release page)" % (ONLINE_NAME, MAC_NAME))
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["online"]:
        build_online()
    else:
        build(*sys.argv[1:2])
