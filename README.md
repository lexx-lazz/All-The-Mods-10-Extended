# ATM10E — All The Mods 10 Extended

Three great modpacks, one world. **All the Mods 10**, **ATM10 Aeronautics** and **All the
Mons** are all built on the same ATM10 foundation, but each one adds things the others
lack — flying machines in one, Cobblemon in another — and each ships its own quest book.
Playing all of them means three separate worlds. ATM10E combines them into a single pack.

## What it is

- **Every mod from all three packs**, about 560, on Minecraft 1.21.1 / NeoForge, using
  the newest version of any mod that appears in more than one, except where the newest one
  crashes another mod (Regions Unexplored and Ars Nouveau use an older version). Seven
  furniture and decoration mods were voted out by the players: together they added about
  22,000 near-duplicate blocks and slowed loading for no gameplay.
- **Joining a server works**: the merged pack's registry data is larger than Minecraft's
  packet limit, so ATM10E adds Packet Fixer.
- **Pre-generated worlds**: Chunky is included, so a server can generate the land ahead of
  time (`/chunky radius 3000`, `/chunky start`) and exploring loads chunks instead of
  generating them, without the lag spikes that ~400 biomes and 1,000 structures cause.
- **Animals still spawn**: Pokémon share the passive mob cap with cows and sheep, so ATM10E
  spawns the overworld's normal animals separately, and Pokémon spawn a little less densely.
- **World generation that works with all of them**: Terralith and Oh The Biomes We've Gone
  had never shared a pack, and their biomes clashed on the first chunk. ATM10E re-orders
  the few biomes that disagree.
- **One quest book** that covers all of it: ATM10's progression, the Aeronautics and Excessive
  Utilities chapters, and All the Mons' Cobblemon, Legendaries and Series Trainers chapters.
  Every quest's rewards point at items that exist in the pack.
- **An extended ATM Star**: ATM10's recipe plus a Master Ball and a new Aeronautic Core,
  20 items in the Star Altar. All the Mons' Pika Star stays as a separate capstone.
- Where ATM10 Aeronautics swapped an ATM10 item for an Excessive Utilities one, quests and
  star parts accept either.

ATM10E is a private pack for playing with friends. It contains All Rights Reserved content
from the AllTheMods team and must not be redistributed publicly.

## Installing

> **Use the zip under Releases, not Code → Download ZIP.** The green Code button downloads
> the source files inside an extra folder, which CurseForge can't import ("missing
> manifest.json"). The release zip has `manifest.json` at its top level.

1. Download `ATM10E-<version>.zip` from the latest release on this repository (or build it
   with `run.bat package`).
2. In CurseForge, open **Minecraft → Create Custom Profile → Import**, and pick the zip.
   CurseForge downloads every mod itself; the zip holds the mod list and the pack's files.
3. Give it 10–12 GB of RAM in the profile's settings. More than that makes it slower.
4. Optional: give the profile the ATM10E picture. CurseForge keeps profile pictures in its own
   app folder, so a pack can't set one; `ATM10E-icon.png` comes in the profile folder to pick
   from CurseForge's change-picture option.

### Updating

Close Minecraft, then run the updater in your ATM10E profile folder (in CurseForge,
right-click the profile and choose **Open Folder**). It gets the newest release from this page
and installs it. Settings, keybinds and maps stay.

- **Windows:** double-click **`Update-ATM10E.bat`**.
- **Mac:** open Terminal, type `bash` and a space, drag **`Update-ATM10E.command`** into the
  Terminal window, and press Return. (Double-clicking it doesn't work: macOS blocks downloaded
  scripts.)

- **No updater in your profile?** Profiles from before 1.0.1 don't have one. Download
  `Update-ATM10E.bat` (Windows) or `Update-ATM10E.command` (Mac) from the latest release and
  run it once from wherever it downloaded to. It updates you and puts both in your profile for
  next time.
- **"It has to be imported fresh"?** That release adds or changes mods, which CurseForge only
  takes from a new import. The updater opens the download page: import the new
  `ATM10E-<version>.zip` as a new profile. To keep your settings, copy `options.txt`,
  `servers.dat` and the `journeymap` folder over from the old profile's folder.
- **Windows says "Windows protected your PC"?** It does that for any downloaded .bat. Click
  **More info**, then **Run anyway**.

The `ATM10E-<version>-patch-extract-into-profile.zip` on each release is what the updater
downloads. You don't need to touch it.

The server pack, `ATM10E-<version>-server.zip` from `run.bat package`, unpacks into a folder with
start scripts for Windows and Linux. The first run installs NeoForge; see its
`README-server.txt`. Players need the client zip of the same version.

## Working on the pack

Requires Windows and Python 3.12. `run.bat` is the single entry point:

```
run.bat analyse    re-read the three source packs and rebuild the comparison workbook
run.bat check      check every mod's required dependencies against the merged mod list
run.bat build      build pack/: mod manifest, overrides, worldgen fix, quest book, checks
run.bat package    write the CurseForge zip and the server pack into dist/
run.bat merges     list shared files that still need a hand-merged copy in pack/overlay
run.bat quests     rebuild only the quest book (report in docs/questbook.md)
run.bat ids        check every item id and the syntax of the ATM10E scripts
run.bat worldgen   find and fix biome feature-order clashes (report in docs/worldgen.md)
```

Copy `config/settings.example.toml` to `config/settings.toml` and point it at your
CurseForge `Instances` folder first.

The pack itself lives in `pack/`: `manifest.json` lists every mod by CurseForge ID, and
`overrides/` holds the configs, KubeJS scripts and quest book that go into the instance.
`overrides/` is generated: ATM10's files, what only the other two packs ship, and
`pack/overlay/`, which holds everything written for ATM10E. Edit the overlay, never
`overrides/`. Both are committed, so the repository alone is enough to build the import
zip. `run.bat cut` applies the list of removed mods to the manifest from the installed
ATM10E profile when the three source packs are not installed. `docs/` lists every mod (`mods.md`), every source file left out and why
(`overrides-skipped.md`), what the quest book build changed (`questbook.md`) and which
biomes were re-ordered (`worldgen.md`).
