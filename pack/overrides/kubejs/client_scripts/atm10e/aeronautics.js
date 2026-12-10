// ATM10E — All The Mods 10 Extended. Aeronautics client additions.
// Adapted from AllTheMods packs (All Rights Reserved): private use only, never redistribute.

ItemEvents.modifyTooltips(allthemods => {
  allthemods.add(["excessive_utilities:angel_ring"], [
    Text.of("Any angel ring can have its appearance change in the crafting table.")
  ])
  allthemods.add(["excessive_utilities:sun_crystal"], [
    Text.of("§cNOTICE: Must be fully charged before use."),
    Text.of("Drop on the ground to charge. Needs to be day time and direct access to the sky.")
  ])
  allthemods.add(["atm10e:aeronautic_core"], [
    Text.of("§bThe Aeronautics piece of the Extended ATM Star.")
  ])
})
