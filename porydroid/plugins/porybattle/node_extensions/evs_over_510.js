"use strict";
/**
 * EVs > 510 — el WASM valida suma ≤510 antes del start.
 *
 * Estrategia (opción documentada en 01_ESTADO_Y_PENDIENTES, sin verificar en ROM aquí):
 * 1. clampEvsForStart(evs) → EVs legales para pasar _host_validate / start
 * 2. calcStats(...) → stats finales con los EVs **reales** (Gen5+ / post-Gen3)
 * 3. Tras start, writeBattleStats en gBattleMons (+ party hp/maxhp) vía HEAPU8
 *
 * Uso:
 *   const { prepareTeam, installEvsOver510 } = require("./evs_over_510.js");
 *   const player = prepareTeam(rawPlayer); // adjunta _targetStats
 *   installEvsOver510(battle);
 *   battle.start(player, enemy, ...);
 */
const STATS = ["hp", "atk", "def", "spe", "spa", "spd"];
const MAX_SUM = 510;
const MAX_PER = 255;

// Direcciones TRE ES 3.1 (mismo driver)
const AD = {
  bm: 0x0200055C,
  bmSize: 0x68,
  playerParty: 0x020395C8,
  enemyParty: 0x02039370,
  partyStride: 100,
};
const PARTY_HP = 0x56;
const PARTY_MAXHP = 0x58;
const PARTY_LEVEL = 0x54;
const BM_OFF = { atk: 2, def: 4, spe: 6, spa: 8, spd: 10, hp: 0x2a, maxhp: 0x2e, level: 0x2c };
const ANCHORS = [0x020000A8, 0x020000AC, 0x02000BA0];

/** Naturalezas: plus/minus por id pokeemerald (0–24). Neutral si plus===minus. */
const NATURES = [
  ["atk", "atk"], ["atk", "def"], ["atk", "spe"], ["atk", "spa"], ["atk", "spd"],
  ["def", "atk"], ["def", "def"], ["def", "spe"], ["def", "spa"], ["def", "spd"],
  ["spe", "atk"], ["spe", "def"], ["spe", "spe"], ["spe", "spa"], ["spe", "spd"],
  ["spa", "atk"], ["spa", "def"], ["spa", "spe"], ["spa", "spa"], ["spa", "spd"],
  ["spd", "atk"], ["spd", "def"], ["spd", "spe"], ["spd", "spa"], ["spd", "spd"],
];

function sumEvs(evs) {
  let s = 0;
  for (const k of STATS) s += Math.max(0, Number((evs && evs[k]) || 0) | 0);
  return s;
}

function clampEvsForStart(evs, maxSum = MAX_SUM) {
  const raw = {};
  for (const k of STATS) raw[k] = Math.min(MAX_PER, Math.max(0, Number((evs && evs[k]) || 0) | 0));
  let total = sumEvs(raw);
  if (total <= maxSum) return { ...raw };
  // Recortar de la stat más alta primero hasta ≤ maxSum
  const out = { ...raw };
  while (sumEvs(out) > maxSum) {
    let best = null,
      bestV = -1;
    for (const k of STATS) {
      if (out[k] > bestV) {
        bestV = out[k];
        best = k;
      }
    }
    if (!best || bestV <= 0) break;
    out[best]--;
  }
  return out;
}

function natureMod(natureId, stat) {
  if (stat === "hp") return 1.0;
  const n = NATURES[natureId | 0] || ["atk", "atk"];
  if (n[0] === n[1]) return 1.0;
  if (n[0] === stat) return 1.1;
  if (n[1] === stat) return 0.9;
  return 1.0;
}

/**
 * Fórmula post-Gen3 / Gen5+ (misma estructura que Ranker motor_e2).
 * baseStats: {hp,atk,def,spe,spa,spd}
 */
function calcStats({ baseStats, level, ivs, evs, nature }) {
  const lv = Math.max(1, Math.min(150, Number(level) || 100));
  const nat = nature == null ? 0 : Number(nature) | 0;
  const out = {};
  for (const k of STATS) {
    const base = Number((baseStats && baseStats[k]) || 0) | 0;
    const iv = Number((ivs && ivs[k]) != null ? ivs[k] : 31) | 0;
    const ev = Number((evs && evs[k]) || 0) | 0;
    if (k === "hp") {
      if (base === 1) out.hp = 1;
      else out.hp = Math.floor(((2 * base + iv + Math.floor(ev / 4)) * lv) / 100) + lv + 10;
    } else {
      out[k] = Math.floor(
        (Math.floor(((2 * base + iv + Math.floor(ev / 4)) * lv) / 100) + 5) * natureMod(nat, k)
      );
    }
  }
  return out;
}

function needsOver510(evs) {
  return sumEvs(evs) > MAX_SUM;
}

/**
 * Prepara un mon para start: EVs clamp + _targetStats / _desiredEvs.
 * baseStats opcional; si falta, _targetStats debe calcularse fuera o se omite el write de stats.
 */
function prepareMon(mon, baseStats) {
  if (!mon || typeof mon !== "object") return mon;
  const desired = { ...(mon.evs || {}) };
  for (const k of STATS) desired[k] = Number(desired[k] || 0) | 0;
  const legal = clampEvsForStart(desired);
  const out = { ...mon, evs: legal };
  out._desiredEvs = desired;
  out._evsClamped = needsOver510(desired);
  if (baseStats) {
    out._targetStats = calcStats({
      baseStats,
      level: mon.level,
      ivs: mon.ivs,
      evs: desired,
      nature: mon.nature,
    });
  } else if (mon._targetStats) {
    out._targetStats = mon._targetStats;
  }
  return out;
}

function prepareTeam(team, baseStatsBySpeciesId) {
  return (team || []).map((m) => {
    let base;
    if (baseStatsBySpeciesId && m && m.species != null) {
      base = baseStatsBySpeciesId.get
        ? baseStatsBySpeciesId.get(m.species)
        : baseStatsBySpeciesId[m.species];
    }
    return prepareMon(m, base);
  });
}

function findEwramBase(battle) {
  if (!battle || !battle.e || !battle.e.M || !battle.e.M.HEAPU8) return null;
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

function w16(heap, ptr, val) {
  val = val & 0xffff;
  heap[ptr] = val & 0xff;
  heap[ptr + 1] = (val >> 8) & 0xff;
}

function writeMonBattleStats(heap, base, battlerIndex, stats) {
  const b = base + (AD.bm + AD.bmSize * battlerIndex - 0x02000000);
  if (stats.atk != null) w16(heap, b + BM_OFF.atk, stats.atk);
  if (stats.def != null) w16(heap, b + BM_OFF.def, stats.def);
  if (stats.spe != null) w16(heap, b + BM_OFF.spe, stats.spe);
  if (stats.spa != null) w16(heap, b + BM_OFF.spa, stats.spa);
  if (stats.spd != null) w16(heap, b + BM_OFF.spd, stats.spd);
  if (stats.hp != null) {
    w16(heap, b + BM_OFF.maxhp, stats.hp);
    w16(heap, b + BM_OFF.hp, stats.hp); // full HP al aplicar techo
  }
}

function writePartyHp(heap, base, partyAddr, slot, maxhp) {
  const p = base + (partyAddr + slot * AD.partyStride - 0x02000000);
  w16(heap, p + PARTY_MAXHP, maxhp);
  w16(heap, p + PARTY_HP, maxhp);
}

/**
 * Aplica _targetStats de los specs guardados en battle.spec tras el start.
 * player battlers 0 (y 2 en dobles); enemy 1 (y 3).
 */
function applyTargetStats(battle) {
  if (!battle.started || !battle.spec) return false;
  const ew = findEwramBase(battle);
  if (ew == null) return false;
  const heap = battle.e.M.HEAPU8;
  const player = battle.spec.player || [];
  const enemy = battle.spec.enemy || [];
  const isDouble = !!battle.double || !!battle.spec.double;

  const map = [
    { team: player, slot: 0, battler: 0, party: AD.playerParty },
    { team: enemy, slot: 0, battler: 1, party: AD.enemyParty },
  ];
  if (isDouble) {
    map.push(
      { team: player, slot: 1, battler: 2, party: AD.playerParty },
      { team: enemy, slot: 1, battler: 3, party: AD.enemyParty }
    );
  }
  for (const m of map) {
    const mon = m.team[m.slot];
    if (!mon || !mon._targetStats) continue;
    writeMonBattleStats(heap, ew, m.battler, mon._targetStats);
    if (mon._targetStats.hp != null) writePartyHp(heap, ew, m.party, m.slot, mon._targetStats.hp);
  }
  return true;
}

function installEvsOver510(battle, opts = {}) {
  const everyStep = opts.everyStep === true; // reaplicar si el juego recalcula (agresivo)
  let applied = false;

  const tryApply = () => {
    if (!battle.started) return;
    if (applied && !everyStep) return;
    if (applyTargetStats(battle)) applied = true;
  };

  battle.on("step", tryApply);
  const origStart = battle.start.bind(battle);
  battle.start = function (player, enemy, difficulty, idleFrames, isDouble) {
    applied = false;
    const ret = origStart(player, enemy, difficulty, idleFrames, isDouble);
    tryApply();
    return ret;
  };

  return {
    apply: tryApply,
    get applied() {
      return applied;
    },
    detach() {
      const i = battle.hooks.step.indexOf(tryApply);
      if (i >= 0) battle.hooks.step.splice(i, 1);
      battle.start = origStart;
    },
  };
}

module.exports = {
  STATS,
  MAX_SUM,
  sumEvs,
  clampEvsForStart,
  needsOver510,
  calcStats,
  natureMod,
  prepareMon,
  prepareTeam,
  applyTargetStats,
  installEvsOver510,
  findEwramBase,
};
