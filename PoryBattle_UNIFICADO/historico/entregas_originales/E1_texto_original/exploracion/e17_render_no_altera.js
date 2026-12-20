// E17: ¿renderizar cada frame (run(1,true)) cambia el estado del emulador respecto a run(n,false)?
const L = require("./lib.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const jugar = () => { b.start([set("Mew", 50, ["Psíquico"], 1), set("Arcanine", 50, ["Lanzallamas"], 2)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0);
    b.apply({ kind: "move", slot: 0 }); b.apply({ kind: "switch", id: 1 }); return JSON.stringify([b.frames, b.state()]); };
  const a = jugar(); const run0 = b.e.run.bind(b.e);
  b.e.run = (n, r) => { for (let i = 0; i < n; i++) run0(1, true); };
  const c = jugar(); b.e.run = run0;
  console.log("estado y frames idénticos con render en cada frame:", a === c, "| frames:", JSON.parse(a)[0], JSON.parse(c)[0]);
})();
