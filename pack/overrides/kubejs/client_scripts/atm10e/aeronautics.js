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
  allthemods.add(["atm10e:levitation_matrix"], [
    Text.of("§7Aeronautic Core component: §blift§7.")
  ])
  allthemods.add(["atm10e:stabilizer_array"], [
    Text.of("§7Aeronautic Core component: §bstability§7.")
  ])
  allthemods.add(["atm10e:ion_drive"], [
    Text.of("§7Aeronautic Core component: §bthrust§7.")
  ])
  allthemods.add(["atm10e:flight_computer"], [
    Text.of("§7Aeronautic Core component: §bguidance§7.")
  ])
  allthemods.add(["atm10e:power_plant"], [
    Text.of("§7Aeronautic Core component: §bpower§7.")
  ])
  allthemods.add(["atm10e:aeronautic_core"], [
    Text.of("§bAeronautics' capstone: lift, stability, thrust, guidance and power in one."),
    Text.of("§7A part of the §dExtended ATM Star§7.")
  ])
  allthemods.add(["atm10e:extended_atm_star"], [
    Text.of("§6All the Mods 10§7, §cAll the Mons§7 and §bAeronautics§7, fused into one."),
    Text.of("§7You have finished §dAll The Mods 10 Extended§7.")
  ])
})
