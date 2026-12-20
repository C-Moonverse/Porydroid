"use strict";
/**
 * snapshot() / restore() para búsqueda con ramas (conductor ROM).
 *
 * Realidad del kit tre_core.wasm:
 * - host_make_base usa retro_serialize solo al boot; NO hay host_snapshot/host_restore exportados.
 * - El combate es determinista con Date.now congelado + log de acciones (driver.replay).
 *
 * Estrategia v1 (VERIFICABLE sin recompilar WASM):
 *   snapshot = { log: battle.log(), meta }
 *   restore  = battle.replay(log)  // reinicia desde base + mismas acciones
 *
 * Opcional: captura EWRAM (256 KiB) vía host_read32 para diagnóstico; restore EWRAM
 * solo si findEwramBase funciona (no sustituye serialize completo de mGBA).
 *
 * Coste: restore re-ejecuta el combate desde el start → O(n acciones).
 * Aceptable para minimax poco profundo; para profundidad alta hace falta export WASM.
 */
const G_EWRAM = 0x02000000;
const EWRAM_SIZE = 0x40000;
const ANCHORS = [0x020000A8, 0x020000AC, 0x02000BA0];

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

function dumpEwramViaRead32(battle) {
  const buf = new Uint8Array(EWRAM_SIZE);
  // leer de 4 en 4
  for (let off = 0; off < EWRAM_SIZE; off += 4) {
    const v = battle.r32(G_EWRAM + off) >>> 0;
    buf[off] = v & 0xff;
    buf[off + 1] = (v >>> 8) & 0xff;
    buf[off + 2] = (v >>> 16) & 0xff;
    buf[off + 3] = (v >>> 24) & 0xff;
  }
  return buf;
}

function dumpEwramViaHeap(battle) {
  const base = findEwramBase(battle);
  if (base == null) return null;
  return battle.e.M.HEAPU8.slice(base, base + EWRAM_SIZE);
}

function restoreEwramViaHeap(battle, buf) {
  const base = findEwramBase(battle);
  if (base == null || !buf || buf.length < EWRAM_SIZE) return false;
  battle.e.M.HEAPU8.set(buf.subarray(0, EWRAM_SIZE), base);
  return true;
}

/**
 * Snapshot del combate actual (JS log + meta).
 * @param {object} battle RomBattle
 * @param {object} [opts]
 * @param {boolean} [opts.ewram=false] incluir volcado EWRAM (lento si via read32)
 * @param {boolean} [opts.ewramFast=true] preferir HEAP slice
 */
function snapshot(battle, opts = {}) {
  if (!battle || !battle.started) {
    return { version: 1, kind: "empty", started: false };
  }
  const log = typeof battle.log === "function" ? battle.log() : null;
  const snap = {
    version: 1,
    kind: "porybattle_rom_log",
    started: true,
    log,
    meta: {
      frames: battle.frames,
      phase: typeof battle.phase === "function" ? battle.phase() : null,
      double: !!battle.double,
      difficulty: battle.difficulty,
      actions: (battle.actions && battle.actions.length) || 0,
    },
  };
  if (opts.ewram) {
    const fast = opts.ewramFast !== false;
    const buf = fast ? dumpEwramViaHeap(battle) : dumpEwramViaRead32(battle);
    if (buf) {
      snap.ewram = buf;
      snap.ewram_source = fast ? "heap" : "read32";
    }
  }
  return snap;
}

/**
 * Restaura un snapshot.
 * Preferido: replay del log (determinista, sin export WASM).
 * Si opts.preferEwram y hay buffer, intenta solo EWRAM (experimental; no restaura CPU mGBA).
 */
function restore(battle, snap, opts = {}) {
  if (!snap || snap.kind === "empty" || !snap.started) {
    throw new Error("snapshot vacío o combate no iniciado");
  }
  if (opts.preferEwram && snap.ewram) {
    const ok = restoreEwramViaHeap(battle, snap.ewram);
    if (!ok) throw new Error("no se pudo restaurar EWRAM (sin base HEAP)");
    // Reconstruir estado JS mínimo es imposible sin re-derivar; caller debe replay.
    return { mode: "ewram_only", ok: true, warning: "CPU/regs mGBA no restaurados; usar mode log" };
  }
  if (!snap.log || !snap.log.spec) {
    throw new Error("snapshot sin log.spec");
  }
  if (typeof battle.replay !== "function") {
    throw new Error("battle.replay no disponible");
  }
  const state = battle.replay(snap.log);
  return {
    mode: "log_replay",
    ok: true,
    state,
    phase: typeof battle.phase === "function" ? battle.phase() : null,
    frames: battle.frames,
  };
}

/**
 * Enganche: battle.snapshot / battle.restore
 */
function installSnapshot(battle) {
  battle.snapshot = (opts) => snapshot(battle, opts);
  battle.restore = (snap, opts) => restore(battle, snap, opts);
  /**
   * Exploración de 1 nivel: prueba cada acción legal, mide, vuelve.
   * @param {(battle, result) => number} scoreFn
   */
  battle.branchSearch = function (scoreFn) {
    const root = snapshot(battle);
    const legal = battle.legalActions();
    const results = [];
    for (const action of legal) {
      restore(battle, root);
      let err = null;
      let result = null;
      try {
        result = battle.apply(action);
      } catch (e) {
        err = String(e && e.message ? e.message : e);
      }
      const score = err ? -Infinity : scoreFn(battle, result);
      results.push({ action, score, error: err, phase: battle.phase() });
    }
    restore(battle, root);
    results.sort((a, b) => b.score - a.score);
    return results;
  };
  return {
    snapshot: (o) => snapshot(battle, o),
    restore: (s, o) => restore(battle, s, o),
    detach() {
      delete battle.snapshot;
      delete battle.restore;
      delete battle.branchSearch;
    },
  };
}

module.exports = {
  snapshot,
  restore,
  installSnapshot,
  findEwramBase,
  dumpEwramViaHeap,
  restoreEwramViaHeap,
  EWRAM_SIZE,
  G_EWRAM,
};
