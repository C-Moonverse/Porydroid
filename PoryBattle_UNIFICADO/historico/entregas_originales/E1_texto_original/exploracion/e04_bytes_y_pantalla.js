// E04: bytes crudos del búfer en mensajes con "~" y códigos de control; captura del mensaje "bajó".
const L = require("./lib.js");
const ADDR = 0x02000738, hex = buf => [...buf].map(x => x.toString(16).padStart(2, "0")).join(" ");
(async () => {
  const b = await L.RomBattle.create(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
  const seen = new Set(); let shots = 0;
  const f = bb => {
    const raw = L.dump32(bb, ADDR, 96), n = raw.indexOf(0xFF), s = raw.slice(0, n + 1), k = hex(s);
    if (seen.has(k)) return; seen.add(k);
    console.log(`f${bb.frames} fase=${bb.phase()} ${JSON.stringify(L.text.decode(s))}\n    ${k}`);
    if (L.text.decode(s).includes("bajó") && !shots++) { bb.__snap = true; }
  };
  b.on("step", f);
  b.on("step", bb => { if (bb.__snap) { bb.__snap = false; bb.step(0, 60); L.shot(bb, "../capturas/e04_bajo.png"); } });
  b.apply({ kind: "move", slot: 0 });
})();
