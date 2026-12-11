// ATM10E — All The Mods 10 Extended. Aeronautics content carried onto the ATM10 base:
// tags, alternative recipes and creative recipes for mods only ATM10 Aeronautics had.
// Adapted from AllTheMods packs (All Rights Reserved): private use only, never redistribute.

ServerEvents.tags('block', allthemods => {
  // the Quantum Quarry already runs at its own speed; accelerating it breaks it
  allthemods.add('allthemods:tick_acceleration_blacklist', ['excessive_utilities:quantum_quarry'])
  allthemods.add('justdirethings:tick_speed_deny', ['excessive_utilities:quantum_quarry'])
  allthemods.add('tiab:un_acceleratable', ['excessive_utilities:quantum_quarry'])
})

ServerEvents.recipes(allthemods => {

  // Entangled Block: ATM10 asks for an 8x Ender Generator, Aeronautics an Ender Lily.
  // Both work here; this is the Ender Lily version under its own id.
  allthemods.shaped('entangled:block', ['UEU', 'FCG', 'UHU'], {
    U: '#c:ingots/unobtainium',
    E: 'excessive_utilities:ender_lily',
    F: 'alltheores:enderium_block',
    G: 'allthecompressed:ender_pearl_block_2x',
    H: 'productivebees:configurable_comb[productivebees:bee_type="productivebees:enderium"]',
    C: 'mekanism:quantum_entangloporter'
  }).id('atm10e:entangled/block_ender_lily')

  // Flight upgrade from the Unstable Table, alongside Just Dire Things' own recipe
  allthemods.custom({
    "type": "excessive_utilities:shaped_unstable",
    "pattern": {
      "key": {
        "I": { "item": "excessive_utilities:unstable_ingot" },
        "L": { "item": "minecraft:phantom_membrane" },
        "F": { "tag": "c:feathers" },
        "B": { "item": "justdirethings:upgrade_blank" }
      },
      "pattern": ["LIL", "FBF", "LIL"]
    },
    "result": { "count": 1, "id": "justdirethings:upgrade_flight" }
  }).id('atm10e:justdirethings/upgrade_flight_unstable')

  // ---- Aeronautic Core: Aeronautics' capstone (Chapter 5), five components then the Core ----
  // Levitation Matrix (lift): pearlescent levitite and gyroscopic propeller bearings round Allthemodium
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "L": { "item": "aeronautics:pearlescent_levitite" },
      "B": { "item": "aeronautics:gyroscopic_propeller_bearing" },
      "P": { "tag": "c:plates/allthemodium" },
      "A": { "tag": "c:storage_blocks/allthemodium" }
    },
    "pattern": [
      " L L ",
      "LBPBL",
      " PAP ",
      "LBPBL",
      " L L "
    ],
    "result": { "count": 1, "id": "atm10e:levitation_matrix" },
    "show_notification": true
  }).id('atm10e:levitation_matrix')

  // Gyro Stabilizer Array (stability): gyroscopes, stepper servos and gimbal sensors round Vibranium
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "G": { "item": "simulated:gyroscopic_mechanism" },
      "Y": { "item": "aeroworks:gyroscope" },
      "R": { "item": "aeroworks:stepper_servo" },
      "S": { "item": "simulated:gimbal_sensor" },
      "V": { "tag": "c:plates/vibranium" }
    },
    "pattern": [
      " GYG ",
      "GRSRG",
      "YSVSY",
      "GRSRG",
      " GYG "
    ],
    "result": { "count": 1, "id": "atm10e:stabilizer_array" },
    "show_notification": true
  }).id('atm10e:stabilizer_array')

  // Ion Drive (thrust): ion and RCS thrusters, vector thrusters and Tier 4 propulsion round Unobtainium
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "I": { "item": "createpropulsion:ion_thruster" },
      "T": { "item": "createthrusters:rcs_thruster" },
      "U": { "item": "createthrusters:propulsion_upgrade_t4" },
      "X": { "item": "createpropulsion:vector_thruster" },
      "K": { "item": "createpropulsion:platinum_sheet" },
      "N": { "tag": "c:plates/unobtainium" }
    },
    "pattern": [
      " KIK ",
      "KXUXK",
      "ITNTI",
      "KXUXK",
      " KIK "
    ],
    "result": { "count": 1, "id": "atm10e:ion_drive" },
    "show_notification": true
  }).id('atm10e:ion_drive')

  // Flight Computer (guidance): computation mechanisms, advanced navigation tables and sensors
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "C": { "item": "createthrusters:computation_mechanism" },
      "N": { "item": "createthrusters:advanced_navigation_table" },
      "A": { "item": "simulated:altitude_sensor" },
      "V": { "item": "simulated:velocity_sensor" },
      "L": { "item": "simulated:laser_sensor" },
      "D": { "item": "aeroworks:control_desk" },
      "P": { "item": "allthemodium:vibranium_allthemodium_alloy_ingot" }
    },
    "pattern": [
      " CAC ",
      "CLNLC",
      "VDPDV",
      "CLNLC",
      " CAC "
    ],
    "result": { "count": 1, "id": "atm10e:flight_computer" },
    "show_notification": true
  }).id('atm10e:flight_computer')

  // Power Plant (power): engine assemblies, industrial motors, alternators and burners
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "S": { "item": "createpropulsion:stirling_engine" },
      "E": { "item": "simulated:engine_assembly" },
      "M": { "item": "createthrusters:industrial_motor" },
      "A": { "item": "createthrusters:alternator" },
      "B": { "item": "aeronautics:adjustable_burner" },
      "O": { "item": "createthrusters:fuel_oxidizer" },
      "U": { "item": "allthemodium:unobtainium_allthemodium_alloy_ingot" }
    },
    "pattern": [
      " SES ",
      "SMAMS",
      "BOUOB",
      "SMAMS",
      " SES "
    ],
    "result": { "count": 1, "id": "atm10e:power_plant" },
    "show_notification": true
  }).id('atm10e:power_plant')

  // The Aeronautic Core: all five components round an Unobtainium-Vibranium heart
  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "L": { "item": "atm10e:levitation_matrix" },
      "G": { "item": "atm10e:stabilizer_array" },
      "I": { "item": "atm10e:ion_drive" },
      "F": { "item": "atm10e:flight_computer" },
      "P": { "item": "atm10e:power_plant" },
      "W": { "item": "aeronautics:smart_propeller" },
      "X": { "item": "allthemodium:unobtainium_vibranium_alloy_ingot" }
    },
    "pattern": [
      "  L  ",
      " WXW ",
      "GXPXI",
      " WXW ",
      "  F  "
    ],
    "result": { "count": 1, "id": "atm10e:aeronautic_core" },
    "show_notification": true
  }).id('atm10e:aeronautic_core')

  // ---- Creative items, all gated behind the ATM Star (from ATM10 Aeronautics) ----

  allthemods.custom({
    "type": "create:mechanical_crafting",
    "accept_mirrored": false,
    "category": "misc",
    "key": {
      "P": { "item": "allthemodium:unobtainium_plate" },
      "W": { "item": "createaddition:electrum_spool" },
      "V": { "item": "allthemodium:vibranium_allthemodium_alloy_ingot" },
      "R": { "item": "allthemodium:vibranium_rod" },
      "C": { "item": "allthetweaks:atm_star" }
    },
    "pattern": ["  V  ", " PWP ", "PWRWP", " PCP "],
    "result": { "count": 1, "id": "create:creative_motor" },
    "show_notification": false
  }).id('allthemods:create/creative_motor')

  allthemods.recipes.kubejs.shaped('createpropulsion:creative_thruster', ['UPU', 'NSN', 'UVU'], {
    U: '#c:plates/unobtainium',
    S: 'allthetweaks:atm_star_shard',
    P: 'excessive_utilities:transfer_pipe',
    N: 'excessive_utilities:energy_transfer_node',
    V: '#c:plates/vibranium'
  }).id('allthemods:createpropulsion/creative_thruster')

  allthemods.recipes.kubejs.shaped('createpropulsion:creative_vector_thruster', ['UTU', 'NGN'], {
    U: '#c:plates/unobtainium',
    T: 'createpropulsion:creative_thruster',
    G: 'simulated:gimbal_sensor',
    N: '#c:nuggets/unobtainium'
  }).id('allthemods:createpropulsion/creative_vector_thruster')

  allthemods.recipes.kubejs.shaped('create_enchantment_industry:creative_bookshelf', ['BGB', 'PTP', 'BPB'], {
    B: 'create_enchantment_industry:brass_bookshelf',
    G: 'apotheosis:gem[apotheosis:gem="apotheosis:overworld/royalty",apotheosis:purity="perfect"]',
    P: 'apotheosis:god_fused_pearl',
    T: 'apothic_enchanting:treasure_shelf'
  }).id('allthemods:create_enchantment_industry/creative_bookshelf')

  // Thrusters burn oxidized creative blaze cake; ATM10's own creative blaze cake recipe stays
  allthemods.custom({
    "type": "mekanism:injecting",
    "chemical_input": { "amount": 1, "chemical": "mekanism:oxygen" },
    "item_input": { "count": 1, "item": "create:creative_blaze_cake" },
    "output": { "count": 1, "id": "createthrusters:oxidized_creative_blaze_cake" },
    "per_tick_usage": true
  }).id('allthemods:create/oxidized_creative_blaze_cake')

  allthemods.custom({
    "type": "create:sandpaper_polishing",
    "ingredients": [{ "item": "createthrusters:oxidized_creative_blaze_cake" }],
    "results": [{ "id": "create:creative_blaze_cake" }]
  }).id('allthemods:create/unoxidize_creative_blaze_cake')

  allthemods.recipes.kubejs.shaped('excessive_utilities:creative_mill', ['MWP', 'LSF', 'VIE'], {
    M: 'excessive_utilities:manual_mill',
    W: 'excessive_utilities:water_mill',
    P: 'excessive_utilities:solar_panel',
    L: 'excessive_utilities:lunar_panel',
    F: 'excessive_utilities:fire_mill',
    V: 'excessive_utilities:lava_mill',
    I: 'excessive_utilities:wind_mill',
    E: 'excessive_utilities:dragon_egg_mill',
    S: 'allthetweaks:atm_star'
  }).id('allthemods:excessive_utilities/creative_mill')

  allthemods.recipes.kubejs.shaped('tempad:creative_chronometer', ['PAP', 'SCS', 'PTP'], {
    S: 'productivelib:upgrade_time_2',
    A: 'allthemodium:unobtainium_vibranium_alloy_ingot',
    P: '#c:plates/allthemodium',
    T: 'justdirethings:time_crystal',
    C: 'tempad:chronometer'
  }).id('allthemods:tempad/creative_chronometer')
})
