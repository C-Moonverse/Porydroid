// E12: ¿Altera el emulador dividir run(n) en n llamadas de 1 frame? Mismo escenario con y sin sondeo; comparo el estado final.
const L = require("./lib.js"); const { instalarOraculo } = require("../tests/oraculo.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const jugar = () => {
    b.start([set("Mew", 50, ["Psíquico"], 1), set("Blissey", 50, ["Salpicadura"], 2)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
    b.apply({ kind: "move", slot: 0 }); b.apply({ kind: "switch", id: 1 }); b.apply({ kind: "move", slot: 0 });
    return JSON.stringify([b.frames, b.state()]);
  };
  const a = jugar(), c = jugar();
  const o = instalarOraculo(b); const d = jugar(); o.restaurar();
  console.log("sin sondeo (2 veces) iguales:", a === c, "| con sondeo igual al normal:", a === d, "| frames", JSON.parse(a)[0], JSON.parse(d)[0]);
  console.log("mensajes vistos por el sondeo:", o.mensajes.length);
})();
