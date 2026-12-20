// E20: ¿en qué mensajes aparece el byte 0x39 y qué otros bytes llevan "No es muy eficaz…" / "No afecta a … enemigo…"?
const L = require("./lib.js"); const BT = require("../battle_text.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const log = BT.attachTextLog(b, { raw: true });
  const run = (P, E) => { b.start(P, E, "normal", 0); b.apply({ kind: "move", slot: 0 }); return b.messages; };
  const todos = [...run([set("Blastoise", 50, ["Pistola Agua"], 1)], [set("Blastoise", 50, ["Salpicadura"], 100)]),
                 ...run([set("Snorlax", 50, ["Placaje"], 1)], [set("Gengar", 50, ["Salpicadura"], 100)])];
  for (const m of todos) {
    const by = Buffer.from(m.raw, "hex"), con39 = [...by].map((x, i) => x === 0x39 ? i : -1).filter(i => i >= 0);
    console.log(`${JSON.stringify(m.text).padEnd(48)} 0x39 en posiciones [${con39}]  final: ${m.raw.slice(-10)}`);
  }
  // ¿qué hace el mutante con esos mensajes? decodificación genérica (text.decode) del texto con 0x39 sin tratar
  const m = todos.find(x => x.text.startsWith("No es muy")); console.log("\nbytes de «No es muy eficaz…»:", m.raw.match(/../g).join(" "));
  console.log("decode genérico de esos bytes:", JSON.stringify(L.text.decode(Buffer.concat([Buffer.from(m.raw, "hex"), Buffer.from([0xFF])]))));
})();
