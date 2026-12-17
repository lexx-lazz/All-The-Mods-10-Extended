// ATM10E — All The Mods 10 Extended. The Poke Ward and Mob Ward: recipes and spawn blocking.
//
// Like Torchmaster's Mega Torch, a ward only stops NATURAL spawns (and worldgen spawns for the
// Mob Ward) inside a 64-block cube around it. Spawners, eggs, rituals, summons and Pokemon sent
// out by players are never touched.
//
// Placed wards are kept in a list saved with the world (server persistent data), so a ward keeps
// working while its own chunk is unloaded, as the Mega Torch does. A ward that disappears without
// being mined (explosion, another mod) is dropped from the list the next time a spawn is checked
// near it on the server thread.

const $ATM10E_FinalizeSpawnEvent = Java.loadClass('net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent')
const $ATM10E_BuiltInRegistries = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
const $ATM10E_BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
const $ATM10E_ResourceLocation = Java.loadClass('net.minecraft.resources.ResourceLocation')

const ATM10E_WARD_RADIUS = 64
const ATM10E_WARD_KEY = 'atm10e_wards'
const ATM10E_WARD_BLOCKS = { poke: 'atm10e:poke_ward', mob: 'atm10e:mob_ward' }

ServerEvents.recipes(allthemods => {
  // Mega Torch layout: torches on top, a log core, gold blocks at the base.
  allthemods.shaped('atm10e:poke_ward', ['TPT', 'CLC', 'GLG'], {
    T: 'minecraft:torch',
    P: 'cobblemon:poke_ball',
    C: 'cobblemon:cleanse_tag',
    L: '#minecraft:logs',
    G: '#c:storage_blocks/gold'
  }).id('atm10e:poke_ward')

  allthemods.shaped('atm10e:mob_ward', ['THT', 'DLD', 'GEG'], {
    T: 'minecraft:torch',
    H: 'minecraft:hay_block',
    D: '#c:gems/diamond',
    L: '#minecraft:logs',
    G: '#c:storage_blocks/gold',
    E: 'minecraft:leather'
  }).id('atm10e:mob_ward')
})

// ---- the saved list of placed wards ---------------------------------------------------------

// This script's copy of the list; reset by /reload and read back from the world on first use.
let atm10eWards = null

function atm10eWardsLoad(server) {
  let wards = { poke: [], mob: [] }
  try {
    let raw = server.persistentData.getString(ATM10E_WARD_KEY)
    if (raw && String(raw).length > 0) {
      let parsed = JSON.parse(String(raw))
      wards.poke = parsed.poke || []
      wards.mob = parsed.mob || []
    }
  } catch (err) {
    console.error('[ATM10E] could not read the ward list: ' + err)
  }
  atm10eWards = wards
  console.info('[ATM10E] wards loaded: ' + wards.poke.length + ' Poke, ' + wards.mob.length + ' Mob')
}

function atm10eWardsSave(server) {
  server.persistentData.putString(ATM10E_WARD_KEY, JSON.stringify(atm10eWards))
}

function atm10eWardKind(blockId) {
  if (blockId == ATM10E_WARD_BLOCKS.poke) return 'poke'
  if (blockId == ATM10E_WARD_BLOCKS.mob) return 'mob'
  return null
}

// KubeJS hides Level.dimension(); its `dimension` property is the dimension id.
function atm10eWardDim(level) {
  let d = level.dimension
  if (d && typeof d.location === 'function') d = d.location()
  return String(d)
}

// Lists are replaced, never edited in place, so a spawn check on a worldgen thread always
// reads a complete list.
function atm10eWardAdd(server, kind, dim, x, y, z) {
  if (!atm10eWards) atm10eWardsLoad(server)
  let list = atm10eWards[kind].filter(w => !(w.d == dim && w.x == x && w.y == y && w.z == z))
  list.push({ d: dim, x: x, y: y, z: z })
  atm10eWards[kind] = list
  atm10eWardsSave(server)
}

function atm10eWardRemove(server, kind, dim, x, y, z) {
  if (!atm10eWards) atm10eWardsLoad(server)
  let before = atm10eWards[kind]
  let list = before.filter(w => !(w.d == dim && w.x == x && w.y == y && w.z == z))
  if (list.length != before.length) {
    atm10eWards[kind] = list
    atm10eWardsSave(server)
  }
}

ServerEvents.loaded(allthemods => atm10eWardsLoad(allthemods.server))

BlockEvents.placed(allthemods => {
  let kind = atm10eWardKind(String(allthemods.block.id))
  if (!kind || allthemods.level.clientSide) return
  let pos = allthemods.block.pos
  atm10eWardAdd(allthemods.level.server, kind, atm10eWardDim(allthemods.level), pos.x, pos.y, pos.z)
})

BlockEvents.broken(allthemods => {
  let kind = atm10eWardKind(String(allthemods.block.id))
  if (!kind || allthemods.level.clientSide) return
  let pos = allthemods.block.pos
  atm10eWardRemove(allthemods.level.server, kind, atm10eWardDim(allthemods.level), pos.x, pos.y, pos.z)
})

// ---- the spawn check --------------------------------------------------------------------------

// True when a ward of this kind covers the position. `level` must be the ServerLevel.
function atm10eWardCovers(kind, level, x, y, z) {
  if (!atm10eWards) atm10eWardsLoad(level.getServer())
  let wards = atm10eWards
  let list = wards[kind]
  if (!list || list.length == 0) return false
  let dim = atm10eWardDim(level)
  let onServerThread = level.getServer().isSameThread()
  for (let w of list) {
    if (w.d != dim) continue
    if (Math.abs(w.x + 0.5 - x) > ATM10E_WARD_RADIUS) continue
    if (Math.abs(w.y + 0.5 - y) > ATM10E_WARD_RADIUS) continue
    if (Math.abs(w.z + 0.5 - z) > ATM10E_WARD_RADIUS) continue
    if (onServerThread) {
      let pos = new $ATM10E_BlockPos(w.x, w.y, w.z)
      if (level.isLoaded(pos)) {
        let here = String($ATM10E_BuiltInRegistries.BLOCK.getKey(level.getBlockState(pos).getBlock()))
        if (here != ATM10E_WARD_BLOCKS[kind]) {
          atm10eWardRemove(level.getServer(), kind, w.d, w.x, w.y, w.z)
          continue
        }
      }
    }
    return true
  }
  return false
}

// Mob Ward: vanilla and other non-Pokemon passive mobs, natural and worldgen spawns.
// KubeJS replaces Entity.getType() with the type's id string, so the EntityType (for its
// category) is looked up from the registry by that id. Any error lets the spawn go ahead:
// this handler runs inside the server tick, where a throw crashes the whole server.
NativeEvents.onEvent($ATM10E_FinalizeSpawnEvent, event => {
  try {
    let type = String(event.getSpawnType().name())
    if (type != 'NATURAL' && type != 'CHUNK_GENERATION') return
    let entity = event.getEntity()
    let id = String(entity.getType())
    if (id == 'cobblemon:pokemon') return
    let entityType = $ATM10E_BuiltInRegistries.ENTITY_TYPE.get($ATM10E_ResourceLocation.parse(id))
    let category = String(entityType.getCategory().name())
    if (category == 'MONSTER' || category == 'MISC') return
    let level = event.getLevel().getLevel()
    if (atm10eWardCovers('mob', level, event.getX(), event.getY(), event.getZ())) {
      event.setSpawnCancelled(true)
    }
  } catch (err) {
    console.error('[ATM10E] Mob Ward check failed: ' + err)
  }
})

// Poke Ward: Cobblemon's own spawn event, as Torchmaster's Cobblemon compat uses it. The hook
// itself is made once in startup_scripts/atm10e/wards.js; this installs the check it calls.
// The hook in startup_scripts logs every failure, so a broken check must not throw: it logs once
// a minute at most and lets the spawn go ahead.
let atm10ePokeErrorAt = 0
global.atm10eWardState.pokeCheck = spawnEvent => {
  try {
    if (atm10eWards && atm10eWards.poke.length == 0) return   // no Poke Ward anywhere
    let entity = spawnEvent.getEntity()
    if (!entity.getPokemon().isWild()) return
    // KubeJS hides Entity.level(); its getLevel() (property `level`) returns the same Level.
    let level = entity.getLevel()
    if (atm10eWardCovers('poke', level, entity.getX(), entity.getY(), entity.getZ())) {
      spawnEvent.cancel()
    }
  } catch (err) {
    let now = Date.now()
    if (now - atm10ePokeErrorAt > 60000) {
      atm10ePokeErrorAt = now
      console.error('[ATM10E] Poke Ward check failed (repeats hidden for a minute): ' + err)
    }
  }
}
