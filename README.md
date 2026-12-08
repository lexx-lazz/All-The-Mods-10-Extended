# ATM10E — All The Mods 10 Extended

Three great modpacks, one world. **All the Mods 10**, **ATM10 Aeronautics** and **All the
Mons** are all built on the same ATM10 foundation, but each one adds things the others
lack — flying machines in one, Cobblemon in another — and each ships its own quest book.
Playing all of them means three separate worlds. ATM10E combines them into a single pack.

## What it is

- **Every mod from all three packs** — about 570 — on Minecraft 1.21.1 / NeoForge, using
  the newest version of any mod that appears in more than one.
- **One quest book** that covers all of it: ATM10's progression, the Aeronautics and Excessive
  Utilities chapters, and All the Mons' Cobblemon, Legendaries and Series Trainers chapters.
  Every quest's rewards point at items that exist in the pack.
- **An extended ATM Star** whose recipe draws on all three packs, plus All the Mons' Pika
  Star as a separate capstone.

ATM10E is a private pack for playing with friends. It contains All Rights Reserved content
from the AllTheMods team and must not be redistributed publicly.

## Installing

1. In CurseForge, open **Minecraft → Create Custom Profile → Import**, and pick the
   `ATM10E-<version>.zip` from `dist/`.
2. Give it at least 10 GB of RAM in the profile's settings.

The server pack, also in `dist/`, unpacks into a folder with start scripts for Windows and
Linux.

## Working on the pack

Requires Windows and Python 3.12. `run.bat` is the single entry point:

```
run.bat analyse    re-read the three source packs and rebuild the comparison workbook
run.bat check      check every mod's required dependencies against the merged mod list
```

Copy `config/settings.example.toml` to `config/settings.toml` and point it at your
CurseForge `Instances` folder first.

The pack itself lives in `pack/`: `manifest.json` lists every mod by CurseForge ID, and
`overrides/` holds the configs, KubeJS scripts and quest book that go into the instance.
