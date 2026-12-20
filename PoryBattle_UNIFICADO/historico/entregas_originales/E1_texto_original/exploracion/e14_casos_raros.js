// E14: ¿qué semillas (idleFrames) dan crítico, fallo, golpe múltiple...? Textos distintos vistos y comparación con el sondeo.
const L = require("./lib.js"); const { compararPartida, resumen } = require("../tests/comparar.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const casos = {
    critico: () => ({ player: [set("Arcanine", 50, ["Cuchillada"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] }),
    fallo: () => ({ player: [set("Mew", 50, ["Electrocañón"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] }),
    multigolpe: () => ({ player: [set("Machamp", 50, ["Doble Patada"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] }),
  };
  const vistos = new Map();
  for (const [nombre, mk] of Object.entries(casos)) {
    let hits = 0, dif = [];
    for (let idle = 0; idle < 40; idle += 1) {
      const eq = mk(); eq.idle = idle;
      const res = compararPartida(b, eq, [{ kind: "move", slot: 0 }]); const r = resumen(res);
      if (r.perdidos || r.sobrantes) console.log(`  !! ${nombre} idle=${idle} DISCREPA`, JSON.stringify(res.turnos[0].discrepa));
      for (const m of res.turnos[0].capturado) { vistos.set(m.text, (vistos.get(m.text) || 0) + 1); }
    }
  }
  console.log("\nTextos distintos vistos (con nº de apariciones):");
  [...vistos].sort((x, y) => y[1] - x[1]).forEach(([t, n]) => console.log(`  ${String(n).padStart(3)}  ${t}`));
})();
