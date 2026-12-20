// E02: ¿Dónde está en RAM la cadena "¡Mew usó"? Escaneo EWRAM+IWRAM cada 6 frames tras confirmar el movimiento.
const L = require("./lib.js");
const hex = buf => [...buf].map(x => x.toString(16).padStart(2, "0")).join(" ");
(async () => {
  const b = await L.RomBattle.create(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Blissey", 50, ["Salpicadura"], 100)], "normal", 0);
  const pat = L.text.encode("¡Mew usó");
  console.log("patrón:", hex(pat));
  L.chooseMove(b, 0);
  const vistos = new Set();
  for (let i = 0; i < 40; i++) {
    const hits = L.findAll(b, pat);
    const clave = hits.join(",");
    if (!vistos.has(clave)) {
      vistos.add(clave);
      console.log(`\nframe ${b.frames} (+${i * 6}): ${hits.length} aciertos`);
      for (const h of hits) { const m = L.dump32(b, h & ~3, 96), off = h & 3; console.log(`  0x${h.toString(16)}  ${hex(m.slice(off, off + 40))}\n     decodificado: ${JSON.stringify(L.text.decode(m.slice(off, off + 60)))}`); }
    }
    b.step(0, 6);
  }
})();
