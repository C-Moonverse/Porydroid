"use strict";
// Ejecuta una lista de acciones con attachTextLog + sondeo exacto a la vez y compara apply a apply.
const { attachTextLog } = require("../battle_text.js");
const { instalarOraculo } = require("./oraculo.js");

// acciones: array de acciones del conductor, o función (battle) => acción | null para decidir sobre la marcha
function compararPartida(b, equipos, acciones, opts = {}) {
  const log = attachTextLog(b);
  const o = instalarOraculo(b);
  b.start(equipos.player, equipos.enemy, equipos.difficulty || "normal", equipos.idle || 0);
  const turnos = []; let i = 0;
  for (;;) {
    const a = typeof acciones === "function" ? acciones(b, i) : acciones[i];
    if (!a || b.phase() === "ended") break;
    const f0 = b.frames, n0 = o.mensajes.length;
    let r; try { r = b.apply(a); } catch (e) { turnos.push({ accion: a, error: String(e.message).slice(0, 120) }); break; }
    const capturado = b.messages.map(m => ({ ...m }));
    const exacto = o.mensajes.slice(n0).filter(m => m.frame > f0);
    turnos.push({ accion: a, fase: r.phase, f0, f1: b.frames, capturado, exacto });
    i++; if (opts.max && i >= opts.max) break;
  }
  o.restaurar(); const sinSenal = o.sinSenal.slice(); const desconocidos = log.desconocidos(); log.detach();
  return { turnos, sinSenal, desconocidos };
}
// Resumen de discrepancias: textos distintos/orden, y diferencia de frames (capturado - exacto).
function resumen(res) {
  let perdidos = 0, sobrantes = 0, ok = 0, dif = [], total = 0;
  for (const t of res.turnos) {
    if (!t.capturado) continue;
    total += t.exacto.length;
    const a = t.capturado.map(m => m.text), e = t.exacto.map(m => m.text);
    if (JSON.stringify(a) === JSON.stringify(e)) { ok++; t.capturado.forEach((m, k) => dif.push(m.frame - t.exacto[k].frame)); }
    else { perdidos += e.filter(x => !a.includes(x)).length; sobrantes += a.filter(x => !e.includes(x)).length; t.discrepa = { a, e }; }
  }
  return { turnosAnalizados: res.turnos.filter(t => t.capturado).length, turnosIguales: ok, mensajesExactos: total, perdidos, sobrantes,
    difFramesMin: dif.length ? Math.min(...dif) : null, difFramesMax: dif.length ? Math.max(...dif) : null };
}
module.exports = { compararPartida, resumen };
