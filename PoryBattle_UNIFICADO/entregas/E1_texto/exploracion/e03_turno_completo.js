// E03: ¿Qué contiene 0x02000738 durante un turno completo? Muestreo con los hooks "step" y "tick" del conductor.
const L = require("./lib.js");
const ADDR = 0x02000738;
(async () => {
  const b = await L.RomBattle.create(process.env.TRE_ROM), { set } = L.sets(b.e);
  const sem = parseInt(process.argv[2] || "0");
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", sem);
  const rd = () => L.text.decode(L.dump32(b, ADDR, 96));
  let last = null; const log = [];
  const sample = tag => b => { const t = rd(); if (t !== last) { log.push({ frame: b.frames, tag, t }); last = t; } };
  b.on("step", sample("step")); b.on("tick", sample("tick"));
  const r = b.apply({ kind: "move", slot: 0 });
  console.log("eventos:", JSON.stringify(r.events.map(e => e.type + ":" + e.side)), " fase:", r.phase, " frames:", b.frames);
  for (const x of log) console.log(`  f${x.frame} [${x.tag}] ${JSON.stringify(x.t)}`);
})();
