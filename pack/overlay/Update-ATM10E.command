#!/bin/bash
# ATM10E updater for macOS: gets the newest version from GitHub and installs it into your
# CurseForge ATM10E profile. To run it: open Terminal, type   bash   and a space, drag this file
# into the Terminal window, press Return.
repo="${ATM10E_REPO:-lexx-lazz/All-The-Mods-10-Extended}"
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
