"use strict";
/**
 * Bloquea la ganancia de experiencia en combates ROM (TRE ES / pokeemerald_expansion).
 *
 * Evidencia previa:
 * - A nivel de party ≥100 el mensaje es "0 puntos de experiencia…".
 * - Forzar solo el BattleMon NO basta; el cálculo lee el **party**.
 *
 * v2 (línea pendiente "sin alterar nivel de combate"):
 * - Por defecto SOLO se fuerza el byte de nivel en **gPlayerParty** (EXP).
 * - **gBattleMons** (nivel de combate) NO se toca → stats/moves por nivel del set se mantienen.
 * - Se guardan los niveles originales del party y se pueden restaurar al detach/end.
 *
 * Escritura: HEAPU8 vía anclas EWRAM (no hay host_write32 estable).
 *
 * Verificación: requiere TRE_ROM en Codespace (`tests/test_block_exp.js`).
 */
const G_PLAYER_PARTY = 0x020395C8;
const PARTY_STRIDE = 100;
const PARTY_LEVEL_OFF = 0x54; // VERIFICADO: byte de nivel en mon de party
const BM = 0x0200055C;
const BM_STRIDE = 0x68;
const BM_LEVEL_OFF = 44; // VERIFICADO — solo si opts.alsoBattleMons
const ANCHORS = [0x020000A8, 0x020000AC, 0x02000BA0];

function findEwramBase(battle) {
  const heap = battle.e.M.HEAPU8;
  const vals = ANCHORS.map((a) => battle.r32(a) >>> 0);
  const a0 = vals[0];
  const b0 = a0 & 0xff,
    b1 = (a0 >> 8) & 0xff,
    b2 = (a0 >> 16) & 0xff,
    b3 = (a0 >> 24) & 0xff;
  for (let i = 0; i < heap.length - 0xC00; i++) {
    if (heap[i] !== b0 || heap[i + 1] !== b1 || heap[i + 2] !== b2 || heap[i + 3] !== b3) continue;
    const base = i - 0xa8;
    if (base < 0) continue;
    let ok = true;
    for (let k = 0; k < ANCHORS.length; k++) {
      const p = base + (ANCHORS[k] - 0x02000000);
      const v = heap[p] | (heap[p + 1] << 8) | (heap[p + 2] << 16) | (heap[p + 3] << 24);
      if ((v >>> 0) !== vals[k]) {
        ok = false;
        break;
      }
    }
    if (ok) return base;
  }
  return null;
}

/**
 * @param {object} battle  RomBattle
 * @param {object} [opts]
 * @param {number} [opts.minLevel=100]  nivel de party forzado para 0 EXP
 * @param {boolean} [opts.alsoBattleMons=false]  legacy: también forzar gBattleMons (altera nivel de combate)
 * @param {boolean} [opts.restoreOnDetach=true]  restaurar niveles de party al detach
 */
function installBlockExp(battle, opts = {}) {
  const minLevel = opts.minLevel ?? 100;
  const alsoBattleMons = opts.alsoBattleMons === true;
  const restoreOnDetach = opts.restoreOnDetach !== false;
  let base = null;
  let armed = false;
  /** @type {number[]} niveles party originales (0 = vacío / no capturado) */
  const savedParty = [0, 0, 0, 0, 0, 0];
  let saved = false;

  const partyLevelPtr = (i) => base + (G_PLAYER_PARTY + i * PARTY_STRIDE + PARTY_LEVEL_OFF - 0x02000000);
  const bmLevelPtr = (bi) => base + (BM + bi * BM_STRIDE + BM_LEVEL_OFF - 0x02000000);

  const snapshotParty = () => {
    if (base == null || saved) return;
    const heap = battle.e.M.HEAPU8;
    for (let i = 0; i < 6; i++) {
      savedParty[i] = heap[partyLevelPtr(i)];
    }
    saved = true;
  };

  const force = () => {
    if (!battle.started) return;
    if (base == null) {
      base = findEwramBase(battle);
      if (base == null) return;
      armed = true;
    }
    snapshotParty();
    const heap = battle.e.M.HEAPU8;
    // Solo party → EXP; no tocar batallador salvo legacy
    for (let i = 0; i < 6; i++) {
      const p = partyLevelPtr(i);
      const cur = heap[p];
      if (cur >= 1 && cur < minLevel) heap[p] = minLevel;
    }
    if (alsoBattleMons) {
      for (const bi of [0, 2]) {
        const p = bmLevelPtr(bi);
        const cur = heap[p];
        if (cur >= 1 && cur < minLevel) heap[p] = minLevel;
      }
    }
  };

  const restoreParty = () => {
    if (!restoreOnDetach || !saved || base == null) return;
    const heap = battle.e.M.HEAPU8;
    for (let i = 0; i < 6; i++) {
      if (savedParty[i] >= 1) heap[partyLevelPtr(i)] = savedParty[i];
    }
  };

  battle.on("step", force);
  battle.on("tick", force);
  const origStart = battle.start.bind(battle);
  battle.start = function (...args) {
    base = null;
    armed = false;
    saved = false;
    savedParty.fill(0);
    const ret = origStart(...args);
    force();
    return ret;
  };

  return {
    minLevel,
    alsoBattleMons,
    get armed() {
      return armed;
    },
    get ewramBase() {
      return base;
    },
    get savedPartyLevels() {
      return savedParty.slice();
    },
    force,
    restoreParty,
    detach() {
      restoreParty();
      for (const [ev, fn] of [
        ["step", force],
        ["tick", force],
      ]) {
        const i = battle.hooks[ev].indexOf(fn);
        if (i >= 0) battle.hooks[ev].splice(i, 1);
      }
      battle.start = origStart;
    },
  };
}

module.exports = {
  installBlockExp,
  findEwramBase,
  G_PLAYER_PARTY,
  PARTY_LEVEL_OFF,
  BM_LEVEL_OFF,
};
