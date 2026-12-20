// E13: partida 3v3 larga (varias semillas): capturado por hooks vs sondeo exacto, turno a turno.
const L = require("./lib.js"); const { compararPartida, resumen } = require("../tests/comparar.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const mk = () => ({ player: [set("Mew", 50, ["Psíquico", "Rayo Hielo"], 1), set("Blissey", 50, ["Salpicadura"], 2), set("Arcanine", 50, ["Lanzallamas", "Cuchillada"], 3)],
    enemy: [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100), set("Gengar", 50, ["Bola Sombra", "Rayo"], 101), set("Skarmory", 50, ["Tajo Aéreo", "Pico Taladro"], 102)] });
  // política: alterna movimientos (slot 0/1) y cambia cada 4 turnos; reemplazos forzados siempre al primer vivo legal
  const politica = (bb, i) => {
    const la = bb.legalActions(); if (!la.length) return null;
    if (bb.phase() === "party") return la[0];
    const sw = la.filter(a => a.kind === "switch"), mvs = la.filter(a => a.kind === "move");
    if (i % 4 === 3 && sw.length) return sw[0];
    return mvs[i % mvs.length];
  };
  for (const idle of [0, 5, 11]) {
    const eq = mk(); eq.idle = idle;
    const res = compararPartida(b, eq, politica, { max: 30 }), r = resumen(res);
    console.log(`idle=${idle}: ${JSON.stringify(r)}  sinSeñal=${JSON.stringify([...new Set(res.sinSenal)])} desconocidos=${JSON.stringify(res.desconocidos)}`);
    res.turnos.filter(t => t.discrepa).forEach(t => console.log("   DISCREPA", JSON.stringify(t.discrepa)));
  }
})();
