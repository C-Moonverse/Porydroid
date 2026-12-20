// E15: partidas de >=10 applies con tanques (duran), moves variados, cambios voluntarios y forzados.
const L = require("./lib.js"); const { compararPartida, resumen } = require("../tests/comparar.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const equipo = idle => ({ idle,
    player: [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Doble Patada", "Salpicadura"], 1), set("Snorlax", 100, ["Golpe Cuerpo", "Terremoto", "Placaje", "Salpicadura"], 2), set("Arcanine", 100, ["Lanzallamas", "Cuchillada", "Trueno", "Salpicadura"], 3)],
    enemy: [set("Snorlax", 100, ["Golpe Cuerpo", "Placaje"], 100), set("Blissey", 100, ["Cuchillada", "Electrocañón"], 101), set("Machamp", 100, ["Puño Dinámico", "Doble Patada"], 102)] });
  const politica = (bb, i) => {
    const la = bb.legalActions(); if (!la.length) return null;
    if (bb.phase() === "party") return la[0];
    const sw = la.filter(a => a.kind === "switch"), mvs = la.filter(a => a.kind === "move");
    if (i % 5 === 4 && sw.length) return sw[i % sw.length];
    return mvs[i % mvs.length];
  };
  const todos = new Map(); let tot = { turnos: 0, ok: 0, exactos: 0, perd: 0, sobr: 0, min: 99, max: -99 };
  const t0 = Date.now();
  for (const idle of [0, 7, 19]) {
    const res = compararPartida(b, equipo(idle), politica, { max: 14 }), r = resumen(res);
    console.log(`idle=${idle}: ${JSON.stringify(r)} desconocidos=${JSON.stringify(res.desconocidos)} t=${((Date.now() - t0) / 1000).toFixed(0)}s`);
    res.turnos.filter(t => t.discrepa).forEach(t => console.log("   DISCREPA", JSON.stringify(t.discrepa)));
    res.turnos.forEach(t => (t.capturado || []).forEach(m => todos.set(m.text, (todos.get(m.text) || 0) + 1)));
    tot.turnos += r.turnosAnalizados; tot.ok += r.turnosIguales; tot.exactos += r.mensajesExactos; tot.perd += r.perdidos; tot.sobr += r.sobrantes;
    if (r.difFramesMin !== null) { tot.min = Math.min(tot.min, r.difFramesMin); tot.max = Math.max(tot.max, r.difFramesMax); }
  }
  console.log("\nTOTAL", JSON.stringify(tot));
  console.log("Textos distintos:"); [...todos].sort((x, y) => y[1] - x[1]).forEach(([t, n]) => console.log(`  ${String(n).padStart(3)}  ${t}`));
})();
