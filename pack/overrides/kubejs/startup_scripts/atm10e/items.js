// ATM10E — All The Mods 10 Extended. Items added by ATM10E.
// Adapted from AllTheMods packs (All Rights Reserved): private use only, never redistribute.

StartupEvents.registry('item', allthemods => {
  // Aeronautics' contribution to the Extended ATM Star
  allthemods.create('atm10e:aeronautic_core')
    .displayName('Aeronautic Core')
    .rarity('epic')
    .glow(true)
    .maxStackSize(16)
})

// From All the Mons: every regional Pika Star in its creative tab
StartupEvents.modifyCreativeTab('allthemons:allthemons', allthemods => {
  let regions = ["kantonian", "johtonian", "hoennian", "sinnohan", "unovan",
                 "kalosian", "alolan", "galarian", "hisuian", "paldean"]
  regions.forEach(region => {
    allthemods.add(`allthemons:pika_star[allthemons:region='${region}']`)
  })
})
