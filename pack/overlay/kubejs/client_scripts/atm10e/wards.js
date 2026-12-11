// ATM10E — All The Mods 10 Extended. Tooltips for the two spawn wards.

ItemEvents.modifyTooltips(allthemods => {
  allthemods.add(["atm10e:poke_ward"], [
    Text.of("§7Stops §cwild Pokémon§7 spawning naturally within §e64 blocks§7."),
    Text.of("§7Vanilla animals still spawn. Rituals, eggs and sent-out Pokémon are unaffected.")
  ])
  allthemods.add(["atm10e:mob_ward"], [
    Text.of("§7Stops §avanilla animals§7 and other passive mobs spawning naturally within §e64 blocks§7."),
    Text.of("§7Only Pokémon spawn around it. Hostile mobs are left to the Mega Torch.")
  ])
})
