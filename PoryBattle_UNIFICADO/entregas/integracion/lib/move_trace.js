"use strict";
/**
 * Nombre del movimiento en ejecución (jugador y rival) leyendo RAM.
 * Dirección VERIFICADA en TRE ES 3.1: 0x02000556 (u16) cambia a Psíquico (94) y luego
 * a Terremoto (89) durante el mismo apply — ver exploracion en INFORME integración.
 * No edita driver.js: usa hooks step + envuelve apply.
 */
const ADDR_CURRENT_MOVE = 0x02000556; // VERIFICADO por traza de frames

function installMoveTrace(battle) {
  const samples = [];
  let prev = 0;
  const onStep = (bb) => {
    const m = bb.r16(ADDR_CURRENT_MOVE) & 0xffff;
    if (m && m !== prev) {
      samples.push({ frame: bb.frames, moveId: m, name: bb._name ? bb._name("moves", m) : null });
      prev = m;
    }
  };
  battle.on("step", onStep);
  const orig = battle.apply.bind(battle);
  battle.apply = function (action) {
    samples.length = 0;
    prev = 0;
    const r = orig(action);
    // Resolver nombres si el engine ya cargó catálogo
    for (const s of samples) {
      if (!s.name && battle._name) s.name = battle._name("moves", s.moveId);
      if (!s.name && battle.e && battle.e.byId && battle.e.byId.moves) {
        const x = battle.e.byId.moves.get(s.moveId);
        s.name = x ? x.name : null;
      }
    }
    r.moveTrace = samples.map((s) => ({ ...s }));
    // Heurística de log: primer move de la traza alineado al orden de daño
    r.movesUsed = samples.map((s) => s.name).filter(Boolean);
    return r;
  };
  return {
    addr: ADDR_CURRENT_MOVE,
    detach() {
      const i = battle.hooks.step.indexOf(onStep);
      if (i >= 0) battle.hooks.step.splice(i, 1);
      battle.apply = orig;
    },
  };
}

module.exports = { ADDR_CURRENT_MOVE, installMoveTrace };
