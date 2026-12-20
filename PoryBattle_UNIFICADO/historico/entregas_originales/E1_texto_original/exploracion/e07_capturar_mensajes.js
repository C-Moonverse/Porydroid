// E07: captura de pantalla de cada mensaje nuevo, esperando 70 frames a que termine de escribirse (solo exploración: altera el calendario).
const L = require("./lib.js");
const ADDR = 0x02000738;
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
  let last = null, k = 0, dentro = false;
  b.on("step", bb => {
    if (dentro || bb.phase() !== "busy") return;
    const raw = L.dump32(bb, ADDR, 96), s = raw.slice(0, raw.indexOf(0xFF) + 1), t = L.text.decode(s);
    if (t === last) return; last = t; dentro = true;
    bb.step(0, 70); L.shot(bb, `../capturas/e07_m${k}.png`); console.log(`m${k} f${bb.frames}`, JSON.stringify(t)); k++;
    dentro = false;
  });
  b.apply({ kind: "move", slot: 0 });
})();
