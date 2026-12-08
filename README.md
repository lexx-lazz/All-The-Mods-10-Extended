# ATM10E — All The Mods 10 Extended

Three great modpacks, one world. **All the Mods 10**, **ATM10 Aeronautics** and **All the
Mons** are all built on the same ATM10 foundation, but each one adds things the others
lack — flying machines in one, Cobblemon in another — and each ships its own quest book.
Playing all of them means three separate worlds. ATM10E combines them into a single pack.

## What it is

- **Every mod from all three packs** — about 570 — on Minecraft 1.21.1 / NeoForge, using
  the newest version of any mod that appears in more than one, except where the newest one
  crashes another mod (Regions Unexplored and Ars Nouveau use an older version).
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

1. In CurseForge, open **Minecraft → Create Custom Profile → Import**, and pick the
   `ATM10E-<version>.zip` from `dist/`.
2. Give it at least 10 GB of RAM in the profile's settings.

The server pack, `ATM10E-<version>-server.zip` in `dist/`, unpacks into a folder with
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
`overrides/`. `docs/` lists every mod (`mods.md`), every source file left out and why
(`overrides-skipped.md`), what the quest book build changed (`questbook.md`) and which
biomes were re-ordered (`worldgen.md`).
