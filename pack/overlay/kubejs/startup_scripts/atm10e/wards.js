// ATM10E — All The Mods 10 Extended. The two spawn wards, Mega Torch siblings.
// The spawn blocking itself lives in server_scripts/atm10e/wards.js.

StartupEvents.registry('block', allthemods => {
  // Stops wild Pokemon spawning naturally within 64 blocks; vanilla animals still spawn.
  allthemods.create('atm10e:poke_ward')
    .displayName('Poké Ward')
    .parentModel('torchmaster:block/megatorch')
    .textures({
      torch: 'atm10e:block/poke_ward',
      torch_top: 'atm10e:block/poke_ward_top',
      particle: 'atm10e:block/poke_ward',
      // .box() makes KubeJS add its own element to the model, textured #north..#down; without
      // these the placed ward shows the missing texture.
      north: 'atm10e:block/poke_ward',
      south: 'atm10e:block/poke_ward',
      east: 'atm10e:block/poke_ward',
      west: 'atm10e:block/poke_ward',
      up: 'atm10e:block/poke_ward_top',
      down: 'atm10e:block/poke_ward'
    })
    .box(6, 0, 6, 10, 16, 10)
    .notSolid()
    .defaultCutout()
    .lightLevel(1.0)
    .hardness(1.0)
    .woodSoundType()
    .tagBlock('minecraft:mineable/axe')

  // Stops vanilla (non-Pokemon) passive mobs spawning naturally within 64 blocks.
  allthemods.create('atm10e:mob_ward')
    .displayName('Mob Ward')
    .parentModel('torchmaster:block/megatorch')
    .textures({
      torch: 'atm10e:block/mob_ward',
      torch_top: 'atm10e:block/mob_ward_top',
      particle: 'atm10e:block/mob_ward',
      // .box() makes KubeJS add its own element to the model, textured #north..#down; without
      // these the placed ward shows the missing texture.
      north: 'atm10e:block/mob_ward',
      south: 'atm10e:block/mob_ward',
      east: 'atm10e:block/mob_ward',
      west: 'atm10e:block/mob_ward',
      up: 'atm10e:block/mob_ward_top',
      down: 'atm10e:block/mob_ward'
    })
    .box(6, 0, 6, 10, 16, 10)
    .notSolid()
    .defaultCutout()
    .lightLevel(1.0)
    .hardness(1.0)
    .woodSoundType()
    .tagBlock('minecraft:mineable/axe')
})

// Shared with server_scripts/atm10e/wards.js. Server scripts may not assign to `global`, but they
// may set fields on this object. The Cobblemon spawn hook is made here, once per game, and calls
// whichever check the server script last installed (so /reload swaps it cleanly).
global.atm10eWardState = { pokeCheck: null }

// A failure here only disables the Poke Ward; it must never stop the game from loading.
try {
  let $ATM10E_CobblemonEvents = Java.loadClass('com.cobblemon.mod.common.api.events.CobblemonEvents')
  let $ATM10E_Priority = Java.loadClass('com.cobblemon.mod.common.api.Priority')
  // subscribe is overloaded; name the (Priority, Function1) version explicitly.
  $ATM10E_CobblemonEvents.POKEMON_ENTITY_SPAWN['subscribe(com.cobblemon.mod.common.api.Priority,kotlin.jvm.functions.Function1)'](
    $ATM10E_Priority.NORMAL,
    spawnEvent => {
      try {
        let check = global.atm10eWardState.pokeCheck
        if (check) check(spawnEvent)
      } catch (err) {
        console.error('[ATM10E] Poke Ward check failed: ' + err)
      }
    })
  console.info('[ATM10E] Poke Ward hooked into Cobblemon spawns')
} catch (err) {
  console.error('[ATM10E] Poke Ward could not hook Cobblemon spawns: ' + err)
}
