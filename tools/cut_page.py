"""Build the mod-cut review page: every content mod no quest needs, grouped, with a
short verdict and Keep/Cut buttons. Input is tools/cut_candidates.py's JSON.
usage: python tools/cut_page.py <candidates.json> <out.html>
"""
import json
import os
import sys

# group, lean (cut / call / keep), note. Mods missing here go to "Small tools".
NOTES = {
    # block bloat
    "Bibliowoods Legacy": ("bloat", "cut", "Bibliocraft furniture in every modded wood: 10,800 entries, the biggest mod in the pack."),
    "Bibliobiomes Legacy": ("bloat", "cut", "Same again for biome-mod woods: 9,600 entries. Also the reason Regions Unexplored is pinned old."),
    "Bibliocraft Legacy": ("bloat", "call", "Bookcases, shelves, desks. Handcrafted, MrCrayfish and Macaw's furniture already cover it."),
    "Xtones Reworked": ("bloat", "cut", "546 patterned stone blocks. Chipped, Rechiseled and Chisel already do this."),
    "Dyenamics and Friends": ("bloat", "cut", "Every other mod's blocks in 16 extra dye colours: ~2,000 entries."),
    "XyCraft: Override": ("bloat", "call", "Alternative textures for vanilla blocks; 132 decorative blocks."),
    "Rechiseled: Create": ("bloat", "call", "Chisel variants of Create blocks."),
    "Factory Blocks [Forge/Fabric/NeoForge]": ("bloat", "call", "50 industrial-look decor blocks for Chisel/Chipped."),
    "Chroma Carvings": ("bloat", "cut", "Coloured pumpkins and snowmen. Pure filler."),
    "Macaw's Bridges": ("bloat", "call", "151 bridge blocks. The Macaw's mods quests use stay."),
    "Macaw's Stairs": ("bloat", "call", "224 stair and balcony blocks."),
    "Cloud Glass": ("bloat", "call", "Walk-through decorative glass."),
    "Crystalix": ("bloat", "call", "Coloured glass with special properties. Overlaps Glassential and Connected Glass."),
    # worldgen
    "Terralith": ("world", "cut", "130 overworld biomes from All the Mons, piled on Biomes We've Gone and Regions Unexplored. Clashes with BWG."),
    "MVS - Moog's Voyager Structures": ("world", "cut", "130 small overworld structures. The biggest structure mod in the pack."),
    "MNS - Moog's Nether Structures": ("world", "call", "52 nether ruins and camps."),
    "MSS - Moog's Soaring Structures": ("world", "call", "35 floating sky structures."),
    "MES - Moog's End Structures": ("world", "call", "25 end structures."),
    "Repurposed Structures (Neoforge/Forge)": ("world", "call", "107 re-skins of vanilla structures in other biomes."),
    "ChoiceTheorem's Overhauled Village": ("world", "call", "77 village and outpost variants. Overlaps Towns & Towers."),
    "Towns and Towers": ("world", "call", "60 villages, outposts and ships. Overlaps CTOV."),
    "When Dungeons Arise - Forge!": ("world", "call", "40 huge structures. Slow to generate, lots of mobs."),
    "Formations Overworld": ("world", "call", "30 small overworld ruins."),
    "Formations Nether": ("world", "call", "21 nether ruins."),
    "Explorify – Dungeons & Structures": ("world", "call", "23 vanilla-style structures."),
    "Mo' Structures (NeoForge/Fabric)": ("world", "call", "21 mini-dungeons."),
    "Structory": ("world", "call", "15 atmospheric ruins."),
    "Structory: Towers": ("world", "call", "21 biome-themed towers."),
    "Dungeon Crawl": ("world", "call", "One big roguelike dungeon type."),
    "Illager Warship": ("world", "call", "One illager warship."),
    "Nether Trials & Chambers": ("world", "call", "Trial chambers in the nether."),
    "Underground Villages": ("world", "call", "Villages in caves."),
    "Villages&Pillages": ("world", "call", "Raided and hostile villages."),
    "Nullscape": ("world", "keep", "Alien End terrain. One of the few things that makes the End worth visiting."),
    "YUNG's Better Mineshafts (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces vanilla mineshafts, adds nothing extra."),
    "YUNG's Better Dungeons (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces vanilla dungeons."),
    "YUNG's Better Strongholds (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces the stronghold."),
    "YUNG's Better Desert Temples (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces desert temples."),
    "YUNG's Better Jungle Temples (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces jungle temples."),
    "YUNG's Better Ocean Monuments (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces ocean monuments."),
    "YUNG's Better Nether Fortresses (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces nether fortresses."),
    "YUNG's Better Witch Huts (NeoForge) [1.20.4 - 1.21.1 ONLY]": ("world", "keep", "Replaces witch huts."),
    # food
    "Pam's HarvestCraft 2 - Food Extended": ("food", "cut", "871 extra foods nobody cooks. Farmer's Delight and Pam's Food Core stay."),
    "Pam's HarvestCraft 2 - Crops": ("food", "call", "~100 crops. Food Core and Trees stay because quests use them."),
    "Mama's Herbs and Harvest": ("food", "call", "330 herbs and dishes. Overlaps Farmer's Delight and Pam's."),
    "Mama's Merrymaking - A Minecraft Christmas and Winter Holiday Mod": ("food", "cut", "Christmas decorations and food: 466 entries, seasonal."),
    "Spice of Life: Carrot Edition": ("food", "keep", "Extra hearts for eating varied food. Tiny."),
    "Tree Tap": ("food", "keep", "Tap trees for sap and resin. Tiny."),
    "Botany Pots": ("food", "keep", "Crop pots. Takes Botany Trees and the Mystical Agriculture compat with it."),
    # duplicates
    "Epitaphs": ("dupe", "cut", "A second grave mod. Corail Tombstone already makes graves."),
    "Ender Storage 1.8.+": ("dupe", "call", "Colour-coded shared chests. DimStorage, which quests use, does the same."),
    "Ender Storage - Energy": ("dupe", "cut", "Ender Storage add-on; goes if Ender Storage goes."),
    "Tempad": ("dupe", "call", "Portable portals. Waystones already covers teleporting."),
    "Silent's Gems": ("dupe", "call", "Gems and ores. All the Ores and Silent Gear already cover them."),
    "SolarGeneration": ("dupe", "call", "Solar panels. Powah and Generator Galore already have them."),
    "EnderDrives": ("dupe", "call", "A third storage network on top of AE2 and Refined Storage."),
    "ExtraStorage": ("dupe", "call", "Bigger Refined Storage disks and crafters."),
    "Step Crafter": ("dupe", "call", "Refined Storage crafting add-on."),
    "Refined Fluid Substitution": ("dupe", "call", "Refined Storage pattern add-on."),
    "Refined Wireless Upgrades": ("dupe", "call", "Refined Storage wireless add-on."),
    "XNet": ("dupe", "call", "Cable logistics. Overlaps Pipez, LaserIO, Modular Routers and SFM."),
    "Logistics Network": ("dupe", "call", "Another logistics network mod."),
    "Super Factory Manager ( SFM )": ("dupe", "call", "Programmable logistics. Takes SFM Retro with it."),
    "Mekanistic Routers": ("dupe", "call", "Modular Routers add-on for Mekanism."),
    "Pipe Connector": ("dupe", "call", "Run pipes through blocks."),
    "LivingThings": ("dupe", "call", "21 assorted new mobs."),
    "Modular Force Field Systems (MFFS)": ("dupe", "call", "Force fields and defensive machines."),
    "Astral Sorcery": ("dupe", "call", "Star magic. One of ~10 magic mods, and no quests use it."),
    "Ad Astra": ("dupe", "call", "Rockets and planets: a whole dimension mod with no quests. Takes the Giselle add-on with it."),
    "Ad Astra: Giselle Addon": ("dupe", "call", "Ad Astra add-on."),
    "Oritech Things": ("dupe", "call", "Oritech add-on."),
    # cobblemon
    "Cobblemon Safari": ("mons", "call", "Safari Zone dimension: 22 biomes, 33 structures."),
    "Cobblemon Raid Dens": ("mons", "keep", "Raid dens to fight in with friends."),
    "Cobblemon Battle Tower": ("mons", "keep", "Endgame battle tower."),
    "Cobbleloots: Loot Balls and More!": ("mons", "keep", "Loot balls on the ground, like the games."),
    "Cobblemon Fight or Flight Reborn": ("mons", "call", "Wild Pokémon flee or attack when hit."),
    "Cobblemon Firework Capsules": ("mons", "call", "Send-out effects with fireworks."),
    "Lootrmon: Lootr & Cobblemon Gilded Chest Compatibility": ("mons", "keep", "Per-player loot in Cobblemon chests."),
    "Radical Gyms & Structures [Cobblemon]": ("mons", "keep", "Gym buildings for the trainer battles."),
    "Berry Pouch [Cobblemon]": ("mons", "keep", "Berry bag. Tiny."),
    # create
    "Create: Copycats+": ("create", "keep", "Copycat shapes for building."),
    "Create: Hypertubes": ("create", "call", "Tube transport for players."),
    "Create: Numismatics": ("create", "call", "Create currency and shops."),
    "Create: Apokinetics": ("create", "call", "Create machines for Apotheosis."),
    "Create Stock Bridge": ("create", "call", "Links Create stock to AE2."),
    "Create Aeronautics: Delivery Required": ("create", "call", "Delivery contracts for airships."),
    # small tools that need a word
    "FTB Ultimine (NeoForge)": ("small", "keep", "Vein-mining. Everyone uses it."),
    "Lootr (Forge & NeoForge)": ("small", "keep", "Every player gets their own chest loot. Essential in multiplayer."),
    "Time in a Bottle": ("small", "keep", "Speeds up blocks. Used in 3 scripts."),
    "CC Tweaked Compat": ("small", "call", "ComputerCraft computers. Takes Advanced Peripherals with it."),
    "RFTools Builder": ("small", "call", "Quarry and builder."),
    "RFTools Utility": ("small", "call", "Assorted RFTools machines."),
    "RFTools Storage": ("small", "call", "RFTools storage scanner."),
    "Little Big Redstone": ("small", "call", "Compact redstone circuits."),
    "MmmMmmMmmMmm (Target Dummy)": ("small", "keep", "Damage-test dummy."),
}
SKIP = {"Invasive Optimizations", "LDLib", "Pipez Lag Fix", "ATM: Compat", "Oritech Sable Compat",
        "Shiny! Mobs"}  # libraries / performance / already decided keep
GROUPS = [
    ("bloat", "Block bloat", "Decoration mods that add thousands of blocks. They're the main reason the join packet is too big, and they slow loading and JEI."),
    ("world", "Structures and biomes", "These cost time every time a new chunk generates. Several overlap each other."),
    ("food", "Food and farming", "Food mods on top of Farmer's Delight and Pam's Food Core, which quests use."),
    ("dupe", "Does what another mod already does", "A second graves mod, a third storage network, a fourth logistics system."),
    ("mons", "Cobblemon extras", "Cobblemon add-ons that no quest uses."),
    ("create", "Create extras", "Create add-ons that no quest uses."),
    ("small", "Small tools", "Each one costs almost nothing. Cut one only if you dislike it."),
]
PACKS = {"T": "ATM10", "A": "Aeronautics", "M": "All the Mons"}


def review_rows(mods):
    """The mods up for review (content, no quest needs them, not skipped), annotated."""
    rows = []
    for m in mods:
        if m["keep"] or not m["content"] or m["name"] in SKIP:
            continue
        g, lean, note = NOTES.get(m["name"], ("small", "keep", m["desc"][:110]))
        rows.append(dict(
            id=m["jar"], name=m["name"], url=m["url"], g=g, lean=lean, note=note,
            packs=", ".join(PACKS[c] for c in m["packs"]),
            entries=m["blocks"] + m["items"], st=m["structures"], bio=m["biomes"], ent=m["entities"],
            js=m["scripts"], takes=[n for n in m["required_by"]]))
    return rows


def main():
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        mods = json.load(f)
    rows = review_rows(mods)
    total = sum(m["blocks"] + m["items"] for m in mods)
    data = dict(rows=rows, groups=[dict(k=k, t=t, d=d) for k, t, d in GROUPS],
                total=total, mods=len(mods), keep=sum(1 for m in mods if m["keep"]),
                structures=sum(m["structures"] for m in mods), biomes=sum(m["biomes"] for m in mods))
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cut_page.html"), encoding="utf-8").read()
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(tpl.replace("/*DATA*/null", blob))
    print("rows", len(rows), "->", out)


if __name__ == "__main__":
    main()
