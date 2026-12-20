// E10: mensajes capturados por attachTextLog en los escenarios del encargo (reloj fijado, idle=0).
const L = require("./lib.js"); const { attachTextLog } = require("../battle_text.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const log = attachTextLog(b);
  const show = (titulo, r) => { console.log(`\n## ${titulo}  (fase=${r.phase}, eventos=${r.events.map(e => e.type + ":" + e.side).join(",") || "-"})`); b.messages.forEach(m => console.log(`   f${m.frame}  ${m.text}`)); };
  const mv = (s = 0) => ({ kind: "move", slot: s });
  const run = (titulo, P, E, acts, idle = 0) => { b.start(P, E, "normal", idle); let r; for (const a of acts) r = b.apply(a); show(titulo, r); };
  run("poco eficaz: Pistola Agua vs Blastoise", [set("Blastoise", 50, ["Pistola Agua"], 1)], [set("Blastoise", 50, ["Salpicadura"], 100)], [mv()]);
  run("sin efecto: Placaje vs Gengar", [set("Snorlax", 50, ["Placaje"], 1)], [set("Gengar", 50, ["Salpicadura"], 100)], [mv()]);
  run("KO del rival", [set("Solgaleo", 150, ["Meteoimpacto"], 1)], [set("Magikarp", 5, ["Salpicadura"], 100), set("Blissey", 50, ["Salpicadura"], 101)], [mv()]);
  run("KO propio + reemplazo forzado", [set("Magikarp", 5, ["Salpicadura"], 1), set("Mew", 50, ["Psíquico"], 2)], [set("Solgaleo", 150, ["Meteoimpacto"], 100)], [mv(), { kind: "switch", id: 1 }]);
  run("cambio voluntario", [set("Mew", 50, ["Psíquico"], 1), set("Blissey", 50, ["Salpicadura"], 2)], [set("Machamp", 50, ["Terremoto"], 100)], [{ kind: "switch", id: 1 }]);
  run("habilidad al entrar (Intimidación)", [set("Mew", 50, ["Psíquico"], 1), set("Arcanine", 50, ["Lanzallamas"], 2)], [set("Machamp", 50, ["Terremoto"], 100)], [{ kind: "switch", id: 1 }]);
  console.log("\ncódigos sin interpretar vistos:", JSON.stringify(log.desconocidos()));
})();
