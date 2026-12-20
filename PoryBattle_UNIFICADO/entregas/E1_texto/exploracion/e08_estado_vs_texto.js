// E08: ctrl (0x03002EA8) y cb2 (0x03005CD0) en cada cambio del búfer y entre cambios; ¿qué distingue mensaje de menú?
const L = require("./lib.js");
const ADDR = 0x02000738, h = n => "0x" + n.toString(16);
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Puño Dinámico", "Terremoto"], 100)], "normal", 0);
  const dec = bb => { const raw = L.dump32(bb, ADDR, 96); return L.text.decode(raw.slice(0, raw.indexOf(0xFF) + 1)); };
  let last = null, lastCtrl = null; const ctrls = new Map();
  const f = tag => bb => {
    const t = dec(bb), c = bb.r32(L.AD.ctrl), cb2 = bb.r32(L.AD.cb2);
    const key = h(c) + "/" + h(cb2); ctrls.set(key, (ctrls.get(key) || 0) + 1);
    if (t !== last || c !== lastCtrl) { console.log(`f${bb.frames} [${tag}] fase=${bb.phase().padEnd(6)} ctrl=${h(c)} cb2=${h(cb2)} ${JSON.stringify(t)}`); last = t; lastCtrl = c; }
  };
  b.on("step", f("step")); b.on("tick", f("tick"));
  b.apply({ kind: "move", slot: 0 });
  console.log("\nctrl/cb2 vistos (veces):", [...ctrls].map(([k, v]) => k + " x" + v).join(" | "));
})();
