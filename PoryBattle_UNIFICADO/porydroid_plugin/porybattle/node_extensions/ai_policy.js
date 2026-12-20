"use strict";
/**
 * IA desacoplada de la dificultad de cláusulas.
 *
 * En tre_core (bridge.c):
 *   G_DEBUG_AI_FLAGS = 0x02000BA0 (u64 little-endian: lo + hi)
 *   Al start: W32(AI_FLAGS, tb_ai_flags(difficulty))
 *
 * Problema de producto:
 *   FFA/AU quieren potencia libre (sin cláusulas de Competitivo) pero IA fuerte.
 *   Competitivo aplica tb_validate_team (bans Smogon) al elegir esa dificultad.
 *
 * Solución:
 *   1. start(..., difficulty=cláusulas)  // p.ej. "dificil" o "normal"
 *   2. installAiPolicy / setAiFlags → escribe preset de IA (p.ej. "competitivo" o "imposible")
 *
 * Fuente de bits: bridge.c tb_ai_flags (VERIFICADO en código del kit).
 */
const G_DEBUG_AI_FLAGS = 0x02000BA0;
const ANCHORS = [0x020000A8, 0x020000AC, 0x02000BA0];

const F = (b) => 1n << BigInt(b);
const BITS = {
  CHECK_BAD_MOVE: 0,
  TRY_TO_FAINT: 1,
  CHECK_VIABILITY: 2,
  TRY_TO_2HKO: 5,
  HP_AWARE: 8,
  SMART_SWITCHING: 14,
  OMNISCIENT: 16,
  SMART_MON_CHOICES: 17,
  WEIGH_ABILITY_PREDICTION: 21,
  PREDICT_SWITCH: 23,
  PREDICT_INCOMING_MON: 24,
  PP_STALL_PREVENTION: 25,
  PREDICT_MOVE: 26,
  SMART_TERA: 27,
};

const BASIC =
  F(BITS.CHECK_BAD_MOVE) | F(BITS.TRY_TO_FAINT) | F(BITS.CHECK_VIABILITY);
const SMART =
  BASIC |
  F(BITS.OMNISCIENT) |
  F(BITS.SMART_SWITCHING) |
  F(BITS.SMART_MON_CHOICES) |
  F(BITS.PP_STALL_PREVENTION) |
  F(BITS.SMART_TERA);

/** Presets = mismo mapeo que tb_ai_flags en bridge.c */
const AI_PRESETS = {
  facil: F(BITS.CHECK_BAD_MOVE),
  normal: BASIC,
  dificil:
    BASIC | F(BITS.HP_AWARE) | F(BITS.TRY_TO_2HKO) | F(BITS.SMART_SWITCHING) | F(BITS.SMART_MON_CHOICES),
  competitivo: SMART | F(BITS.HP_AWARE) | F(BITS.WEIGH_ABILITY_PREDICTION),
  imposible:
    SMART |
    F(BITS.HP_AWARE) |
    F(BITS.TRY_TO_2HKO) |
    F(BITS.PREDICT_SWITCH) |
    F(BITS.PREDICT_INCOMING_MON) |
    F(BITS.PREDICT_MOVE),
};

/** Producto: subformato → difficulty de start (cláusulas) + preset IA */
const SUBFORMAT_POLICY = {
  // libre de cláusulas competitivas WASM, IA alta
  au: { startDifficulty: "dificil", ai: "competitivo" },
  ffa: { startDifficulty: "dificil", ai: "competitivo" },
  ubers: { startDifficulty: "dificil", ai: "competitivo" },
  ou: { startDifficulty: "competitivo", ai: "competitivo" },
  uu: { startDifficulty: "competitivo", ai: "competitivo" },
  // dificultades directas
  facil: { startDifficulty: "facil", ai: "facil" },
  normal: { startDifficulty: "normal", ai: "normal" },
  dificil: { startDifficulty: "dificil", ai: "dificil" },
  competitivo: { startDifficulty: "competitivo", ai: "competitivo" },
  imposible: { startDifficulty: "imposible", ai: "imposible" },
};

function aiFlagsFor(preset) {
  const key = String(preset || "normal").toLowerCase();
  if (AI_PRESETS[key] == null) throw new Error("preset IA desconocido: " + preset);
  return AI_PRESETS[key];
}

function decodeAiFlags(flags) {
  const f = typeof flags === "bigint" ? flags : BigInt(flags >>> 0);
  const on = [];
  for (const [name, bit] of Object.entries(BITS)) {
    if (f & F(bit)) on.push(name);
  }
  return on;
}

function policyForSubformat(sub) {
  const key = String(sub || "normal").toLowerCase();
  return SUBFORMAT_POLICY[key] || { startDifficulty: "normal", ai: "normal" };
}

function findEwramBase(battle) {
  if (!battle || !battle.r32 || !battle.e || !battle.e.M || !battle.e.M.HEAPU8) return null;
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

function w32(heap, ptr, val) {
  val = val >>> 0;
  heap[ptr] = val & 0xff;
  heap[ptr + 1] = (val >>> 8) & 0xff;
  heap[ptr + 2] = (val >>> 16) & 0xff;
  heap[ptr + 3] = (val >>> 24) & 0xff;
}

function writeAiFlags(battle, flagsBig) {
  const f = typeof flagsBig === "bigint" ? flagsBig : BigInt(flagsBig);
  const lo = Number(f & 0xffffffffn);
  const hi = Number((f >> 32n) & 0xffffffffn);
  // Preferir host_read path: escribir vía HEAP mapeado a EWRAM
  const ew = findEwramBase(battle);
  if (ew == null) {
    // Fallback: si el engine expone escritura por dirección GBA (no estándar)
    if (battle.e.M._host_write32) {
      battle.e.M._host_write32(G_DEBUG_AI_FLAGS, lo);
      battle.e.M._host_write32(G_DEBUG_AI_FLAGS + 4, hi);
      return true;
    }
    return false;
  }
  const heap = battle.e.M.HEAPU8;
  const p = ew + (G_DEBUG_AI_FLAGS - 0x02000000);
  w32(heap, p, lo);
  w32(heap, p + 4, hi);
  return true;
}

function readAiFlags(battle) {
  const lo = battle.r32(G_DEBUG_AI_FLAGS) >>> 0;
  const hi = battle.r32(G_DEBUG_AI_FLAGS + 4) >>> 0;
  return (BigInt(hi) << 32n) | BigInt(lo);
}

/**
 * Tras cada start, aplica preset de IA (desacoplado de difficulty del start).
 * @param {object} battle
 * @param {object} opts
 * @param {string} [opts.ai] preset: facil|normal|dificil|competitivo|imposible
 * @param {string} [opts.subformat] usa SUBFORMAT_POLICY si no hay opts.ai
 * @param {boolean} [opts.everyStep=false] reescribir en cada step (por si el juego pisa flags)
 */
function installAiPolicy(battle, opts = {}) {
  let preset =
    opts.ai ||
    (opts.subformat ? policyForSubformat(opts.subformat).ai : null) ||
    "dificil";
  const everyStep = opts.everyStep === true;
  let lastOk = false;

  const apply = () => {
    if (!battle.started) return false;
    const flags = aiFlagsFor(preset);
    lastOk = writeAiFlags(battle, flags);
    battle._aiPolicy = {
      preset,
      flags: flags.toString(16),
      bits: decodeAiFlags(flags),
      written: lastOk,
    };
    return lastOk;
  };

  const onStep = () => {
    if (everyStep) apply();
  };
  battle.on("step", onStep);

  const origStart = battle.start.bind(battle);
  battle.start = function (...args) {
    const ret = origStart(...args);
    apply();
    return ret;
  };

  return {
    apply,
    setPreset(p) {
      preset = p;
      return apply();
    },
    get preset() {
      return preset;
    },
    get lastOk() {
      return lastOk;
    },
    detach() {
      const i = battle.hooks.step.indexOf(onStep);
      if (i >= 0) battle.hooks.step.splice(i, 1);
      battle.start = origStart;
    },
  };
}

module.exports = {
  G_DEBUG_AI_FLAGS,
  BITS,
  AI_PRESETS,
  SUBFORMAT_POLICY,
  BASIC,
  SMART,
  aiFlagsFor,
  decodeAiFlags,
  policyForSubformat,
  writeAiFlags,
  readAiFlags,
  installAiPolicy,
  findEwramBase,
};
