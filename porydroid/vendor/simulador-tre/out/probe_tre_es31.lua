-- probe_tre_es31.lua  (Fase 1.1)  -- SOLO LECTURA
-- Sonda para Pokémon TRE ES 3.1 (SHA-1 32d9e438ab791a0477fffe9f1cca750cab5a4a80)
-- Requiere mGBA 0.10 o superior: Herramientas > Scripting > Archivo > Cargar script.
--
-- Qué comprueba:
--   1. Que gPlayerParty / gEnemyParty se descifran con checksum válido usando el
--      layout de TRE (especie:11, objeto:11, EXP:24) y que la EXP cuadra con el nivel.
--   2. En combate: que gBattleMons tiene registros de 0x68 bytes y que sus campos
--      (especie, nivel, PS, personalidad) coinciden con los del equipo.
--   3. Estado de gBattleTypeFlags, gBattleOutcome y gBattleMainFunc.
--   4. aiFlags de cada combatiente (gAiThinkingStruct + 0x14, u64).
-- Pega la salida de la consola de scripting en el chat para cerrar la Fase 1.

local A = {
  gBattleTypeFlags = 0x020000A8,
  gBattleStruct    = 0x020000B0,
  gBattleOutcome   = 0x02000122,
  gBattleResources = 0x020002A8,
  gBattleMons      = 0x0200055C,
  gEnemyParty      = 0x02039370,
  gPlayerParty     = 0x020395C8,
  gBattleMainFunc  = 0x03002EC0,
  gExperienceTables = 0x08A2A84C,
  gSpeciesInfo     = 0x089758C0,
  sSubstructOffsets = 0x08975588,
}
local SPECIES_STRIDE, BATTLE_MON, PARTY_MON = 0xA8, 0x68, 100
local EXP_STRIDE = 151 * 4

local function r8(a) return emu:read8(a) end
local function r16(a) return emu:read16(a) end
local function r32(a) return emu:read32(a) end
local function hex(v, w) return string.format("0x%0" .. (w or 8) .. "X", v) end
local function log(s) console:log(s) end

-- Charset GBA mínimo para nombres (A-Z a-z 0-9 y espacio)
local function gbachar(b)
  if b >= 0xBB and b <= 0xD4 then return string.char(65 + b - 0xBB) end
  if b >= 0xD5 and b <= 0xEE then return string.char(97 + b - 0xD5) end
  if b >= 0xA1 and b <= 0xAA then return string.char(48 + b - 0xA1) end
  if b == 0x00 then return " " end
  return "?"
end
local function rdname(a, n)
  local s = ""
  for i = 0, n - 1 do
    local b = r8(a + i)
    if b == 0xFF then break end
    s = s .. gbachar(b)
  end
  return s
end

local function speciesName(sp)
  if sp == 0 or sp > 2047 then return "-" end
  return rdname(A.gSpeciesInfo + sp * SPECIES_STRIDE + 0x2C, 13)
end

-- Descifra un Pokémon de equipo (100 B) con el layout de TRE
local function decodeMon(base)
  local pid, otid = r32(base), r32(base + 4)
  if pid == 0 and otid == 0 then return nil end
  local key = pid ~ otid
  local w = {}
  local sum = 0
  for i = 0, 11 do
    local v = r32(base + 0x20 + i * 4) ~ key
    w[i] = v
    sum = sum + (v & 0xFFFF) + (v >> 16)
  end
  sum = sum & 0xFFFF
  local stored = r16(base + 0x1C)
  local m = pid % 24
  local function sub(t) return r8(A.sSubstructOffsets + t * 24 + m) end
  local s0, s1, s3 = sub(0), sub(1), sub(3)
  local w00 = w[s0 * 3]          -- species:11 tera:5 | heldItem:11 unused:5
  local w01 = w[s0 * 3 + 1]      -- experience:24 nickname11:8
  local species = w00 & 0x7FF
  local heldItem = (w00 >> 16) & 0x7FF
  local exp24 = w01 & 0xFFFFFF
  local exp21 = w01 & 0x1FFFFF
  local move1 = w[s1 * 3] & 0x7FF
  local ivw = w[s3 * 3 + 1]
  return {
    pid = pid, otid = otid, checksumOk = (sum == stored), species = species,
    heldItem = heldItem, exp24 = exp24, exp21 = exp21, move1 = move1,
    hpIV = ivw & 0x1F, abilityNum = (w[s3 * 3 + 2] >> 29) & 3,
    flags13 = r8(base + 0x13),
    status = r32(base + 0x50), level = r8(base + 0x54), hp = r16(base + 0x56),
    maxHP = r16(base + 0x58), atk = r16(base + 0x5A), spe = r16(base + 0x5E),
  }
end

local function levelFromExp(species, exp)
  local growth = r8(A.gSpeciesInfo + species * SPECIES_STRIDE + 0x15)
  if growth > 5 then return -1 end
  local tbl = A.gExperienceTables + growth * EXP_STRIDE
  local lv = 1
  while lv < 150 and r32(tbl + (lv + 1) * 4) <= exp do lv = lv + 1 end
  return lv
end

local function dumpParty(label, base)
  log("== " .. label .. " @ " .. hex(base))
  local okAll, n = true, 0
  for i = 0, 5 do
    local mon = decodeMon(base + i * PARTY_MON)
    if mon then
      n = n + 1
      local lv24 = levelFromExp(mon.species, mon.exp24)
      local lv21 = levelFromExp(mon.species, mon.exp21)
      local verdict = (mon.checksumOk and lv24 == mon.level) and "OK" or "REVISAR"
      if verdict ~= "OK" then okAll = false end
      log(string.format(
        "  [%d] %-12s sp=%d nv=%d (exp24->%d, exp21->%d) obj=%d mov1=%d PS=%d/%d chk=%s hasSpecies=%d %s",
        i, speciesName(mon.species), mon.species, mon.level, lv24, lv21,
        mon.heldItem, mon.move1, mon.hp, mon.maxHP, tostring(mon.checksumOk),
        (mon.flags13 >> 1) & 1, verdict))
    end
  end
  if n > 0 then log("  Layout TRE (EXP 24 bits, objeto 11 bits): " .. (okAll and "CONFIRMADO" or "NO CUADRA")) end
  return n
end

-- BattlePokemon (0x68) según el layout 1.14.4 alineado
local function dumpBattleMons()
  log("== gBattleMons @ " .. hex(A.gBattleMons) .. " (stride 0x68)")
  for b = 0, 3 do
    local a = A.gBattleMons + b * BATTLE_MON
    local sp = r16(a)
    if sp ~= 0 then
      log(string.format("  battler %d: %-12s sp=%d nv=%d PS=%d/%d obj=%d hab=%d pid=%s mov=%d,%d,%d,%d",
        b, speciesName(sp), sp, r8(a + 0x2C), r16(a + 0x2A), r16(a + 0x2E), r16(a + 0x30),
        r16(a + 0x20), hex(r32(a + 0x4C)), r16(a + 0x0C), r16(a + 0x0E), r16(a + 0x10), r16(a + 0x12)))
    end
  end
end

-- aiFlags: gAiThinkingStruct (puntero en 0x02000434), u64 por combatiente en +0x14
local function dumpAiFlags()
  local p = r32(0x02000434)
  log("== gAiThinkingStruct -> " .. hex(p))
  if p < 0x02000000 or p >= 0x02040000 then return end
  for b = 0, 3 do
    log(string.format("  aiFlags[%d] = %s%08X", b, hex(r32(p + 0x18 + 8 * b)), r32(p + 0x14 + 8 * b)))
  end
end

local lastOutcome, lastFlags, inBattleLogged, frame = -1, -1, false, 0

local function tick()
  frame = frame + 1
  if frame % 30 ~= 0 then return end
  local flags = r32(A.gBattleTypeFlags)
  local outcome = r8(A.gBattleOutcome)
  if flags ~= lastFlags or outcome ~= lastOutcome then
    log(string.format("[f%d] gBattleTypeFlags=%s gBattleOutcome=%d gBattleMainFunc=%s gBattleResources=%s gBattleStruct=%s",
      frame, hex(flags), outcome, hex(r32(A.gBattleMainFunc)), hex(r32(A.gBattleResources)), hex(r32(A.gBattleStruct))))
    lastFlags, lastOutcome = flags, outcome
  end
  local inBattle = flags ~= 0 and r16(A.gBattleMons) ~= 0
  if inBattle and not inBattleLogged and frame > 120 then
    inBattleLogged = true
    log("---------------- COMBATE DETECTADO ----------------")
    dumpParty("gPlayerParty", A.gPlayerParty)
    dumpParty("gEnemyParty", A.gEnemyParty)
    dumpBattleMons()
    dumpAiFlags()
    log("Pulsa en un ataque y vuelve a cargar el script si quieres repetir el volcado.")
  elseif not inBattle then
    inBattleLogged = false
  end
end

log("probe_tre_es31: juego = " .. tostring(emu:getGameTitle()) .. " (" .. tostring(emu:getGameCode()) .. ")")
log("Volcado inicial del equipo (fuera de combate):")
dumpParty("gPlayerParty", A.gPlayerParty)
callbacks:add("frame", tick)
log("Sonda activa. Entra en un combate contra entrenador.")
