// ATM10E — All The Mods 10 Extended. Items added by ATM10E.
// Adapted from AllTheMods packs (All Rights Reserved): private use only, never redistribute.

StartupEvents.registry('item', allthemods => {
  // The Aeronautic Core's five components (Chapter 5), each from the airship mods' late-game parts
  allthemods.create('atm10e:levitation_matrix')
    .displayName('Levitation Matrix')
    .rarity('rare')
    .maxStackSize(16)
  allthemods.create('atm10e:stabilizer_array')
    .displayName('Gyro Stabilizer Array')
    .rarity('rare')
    .maxStackSize(16)
  allthemods.create('atm10e:ion_drive')
    .displayName('Ion Drive')
    .rarity('rare')
    .maxStackSize(16)
  allthemods.create('atm10e:flight_computer')
    .displayName('Flight Computer')
    .rarity('rare')
    .maxStackSize(16)
  allthemods.create('atm10e:power_plant')
    .displayName('Power Plant')
    .rarity('rare')
    .maxStackSize(16)

  // The Aeronautic Core: Aeronautics' capstone (Chapter 5) and a part of the Extended ATM Star
  allthemods.create('atm10e:aeronautic_core')
    .displayName('Aeronautic Core')
    .rarity('epic')
    .glow(true)
    .maxStackSize(16)

  // The Extended ATM Star: ATM10E's finale, fused from all three packs' capstones (Chapter 6)
  allthemods.create('atm10e:extended_atm_star')
    .displayName('Extended ATM Star')
    .rarity('epic')
    .glow(true)
    .maxStackSize(1)
    .fireResistant()
})

// From All the Mons: every regional Pika Star in its creative tab
StartupEvents.modifyCreativeTab('allthemons:allthemons', allthemods => {
  let regions = ["kantonian", "johtonian", "hoennian", "sinnohan", "unovan",
                 "kalosian", "alolan", "galarian", "hisuian", "paldean"]
  regions.forEach(region => {
    allthemods.add(`allthemons:pika_star[allthemons:region='${region}']`)
  })
})
