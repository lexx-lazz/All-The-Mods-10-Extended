// ATM10E — All The Mods 10 Extended. All the Mons content carried onto the ATM10 base:
// Cobblemon-related tags, the Zygarde Cube recipe and a berry pouch fix.
// Adapted from AllTheMods packs (All Rights Reserved): private use only, never redistribute.

ServerEvents.tags('block', allthemods => {
  // the Pasture block must not be tick-accelerated
  allthemods.add('justdirethings:tick_speed_deny', ['cobblemon:pasture'])
  allthemods.add('tiab:un_acceleratable', ['cobblemon:pasture'])
  allthemods.add('industrialforegoingsouls:cant_accelerate', ['cobblemon:pasture'])

  allthemods.add('c:relocation_not_supported', [
    'cobblemon:campfire_pot_black', 'cobblemon:campfire_pot_blue', 'cobblemon:campfire_pot_green',
    'cobblemon:campfire_pot_pink', 'cobblemon:campfire_pot_red', 'cobblemon:campfire_pot_white',
    'cobblemon:campfire_pot_yellow', 'cobblemon:pc', 'cobblemon:healing_machine', 'cobblemon:display_case'])
  allthemods.add('constructionstick:non_placable', [
    'cobblemon:black_apricorn', 'cobblemon:blue_apricorn', 'cobblemon:green_apricorn', 'cobblemon:pink_apricorn',
    'cobblemon:red_apricorn', 'cobblemon:white_apricorn', 'cobblemon:yellow_apricorn'])
  allthemods.add('legendarymonuments:cosmic_dust_spawnable_blocks', [
    'minecraft:basalt', 'minecraft:smooth_basalt', 'minecraft:blackstone', 'minecraft:dead_tube_coral_block',
    'minecraft:dead_fire_coral_block', 'minecraft:dead_horn_coral_block', 'minecraft:dead_bubble_coral_block'])
})

ServerEvents.tags('item', allthemods => {
  allthemods.add('ftbchunks:right_click_whitelist', ['#cobblemon:poke_balls'])
  allthemods.add('zamega:mega_stone', ['zamega:darkranite', 'zamega:heatranite', 'zamega:magearnite',
    'zamega:tatsugirinite', 'zamega:zeraorite', 'zamega:zygardite'])
  allthemods.remove('minecraft:head_armor', ['pkgbadges:alians_scraf_helmet'])
  allthemods.add('minecraft:head_armor', ['pkgbadges:alians_scraf'])
  allthemods.add('cobblemon:recipe_filters/bait_seasoning', [
    'allthemodium:allthemodium_apple', 'allthemodium:allthemodium_carrot', 'allthemons:mythical_pecha_berry'])
  allthemods.add('cobblemon:recipe_filters/flavour_seasoning', ['allthemons:mythical_pecha_berry'])
  // Dream String counts as String until Legendary Monuments tags it upstream
  allthemods.add('c:strings', ['legendarymonuments:dream_string'])
})

ServerEvents.tags('entity_type', allthemods => {
  // Pokémon and trainers must not be captured, duplicated or moved by machines
  allthemods.add('allthemods:jank_blacklist', ['@cobblemon', '@rctmod'])
  allthemods.add('ars_nouveau:jar_blacklist', ['@cobblemon'])
  allthemods.add('justdirethings:creature_catcher_deny', ['@cobblemon', '@rctmod'])
  allthemods.add('justdirethings:polymorphic_target_deny', ['@cobblemon', '@rctmod', '@cobbleloots'])
  allthemods.add('c:capturing_not_supported', ['@cobblemon', '@rctmod'])
  allthemods.add('occultism:trinity_gem_deny_list', '#c:capturing_not_supported')
  allthemods.add('ftbchunks:entity_interact_whitelist', ['rctmod:trainer', 'rctmod:trainer_association'])
})

ServerEvents.tags('raid:boss', allthemods => {
  allthemods.remove('cobblemonraiddens:avalugg_hisuian', ['cobblemonraiddens:avalugg_hisuian'])
  allthemods.remove('cobblemonraiddens:arcanine_hisuian', ['cobblemonraiddens:arcanine_hisuian'])
  allthemods.remove('cobblemonraiddens:growlithe_hisuian', ['cobblemonraiddens:growlithe_hisuian'])
})

ServerEvents.generateData('last', allthemons => {
  allthemons.json('industrialforegoing:tags/entity_type/mob_imprisonment_tool_blacklist.json', {
    "values": ["#c:capturing_not_supported"],
    "remove": ["cobblemon:pokemon"]
  })
})

ServerEvents.tags('item', event => {
  // Productive Farming's wither rose feeds wither bees like the vanilla one
  event.add('productivebees:flowers/wither', 'productivefarming:wither_rose')
})
ServerEvents.tags('block', event => {
  event.add('productivebees:flowers/wither', 'productivefarming:wither_rose')
})

ServerEvents.recipes(allthemods => {
  // Zygarde Cube for Mega Showdown, made in the Oritech Assembler
  allthemods.custom({
    "type": "oritech:assembler",
    "fluidInput": { "amount": 0, "fluid": "minecraft:empty" },
    "ingredients": [
      { "item": "powah:crystal_spirited" },
      { "item": "justdirethings:time_crystal" },
      { "item": "justdirethings:time_crystal" },
      { "item": "powah:crystal_spirited" }
    ],
    "results": [{ "count": 1, "id": "mega_showdown:zygarde_cube" }],
    "time": 120
  }).id('mega_showdown:zygarde_cube')
})

KubeJSTweaks.beforeRecipes(event => {
  // the 30-slot berry pouch recipe only loads when its result exists
  event.getEntry('berrypouch:berry_pouch_30').forEach(entry => {
    entry.addConditionsFromKey('result')
  })
})

// Patrick Star: ingredient of the Pika Star summoning ritual. ATM10's atm_star.js has the
// normal Create recipe; All the Mons also has its mirrored layout, added here.
ServerEvents.recipes(allthemods => {
  allthemods
    .custom({
      type: "create:mechanical_crafting",
      accept_mirrored: false,
      category: "misc",
      key: {
        A: {
          item: "minecraft:magenta_concrete",
        },
        B: {
          item: "minecraft:pink_concrete",
        },
        C: {
          item: "minecraft:pink_concrete_powder",
        },
        D: {
          item: "minecraft:green_concrete",
        },
        E: {
          item: "minecraft:green_concrete_powder",
        },
        F: {
          item: "minecraft:lime_concrete",
        },
        F: {
          item: "minecraft:lime_concrete",
        },
        F: {
          item: "minecraft:lime_concrete",
        },
        G: {
          item: "minecraft:magenta_concrete_powder",
        },
      },
      pattern: [
        "AAA   AAA",
        "BEDD DDEB",
        " EFEDEFE ",
        "  EDDDE  ",
        " AAGGGBA ",
        "ACGCGGGCA",
        "BBBGCABBB",
        "   BCA   ",
        "    B    ",
      ],
      result: {
        count: 1,
        id: "allthetweaks:patrick_star",
      },
      show_notification: false,
    })
    .id("allthetweaks:allthetweaks/patrick_star_rotated");
})
