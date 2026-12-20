"use strict";
// Pruebas de E1 (texto de batalla). Necesitan la ROM:
//   TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node tests/test_text.js
// Todas las partidas se crean con el reloj fijado durante RomBattle.create (ver helpers.js e INFORME.md, hallazgo H1):
// sin eso la ROM da combates distintos en cada proceso aunque la entrada sea la misma.
const { crearReproducible, sets } = require("./helpers.js");
const { attachTextLog, decodificar } = require("../battle_text.js");
const { compararPartida, resumen } = require("./comparar.js");
const { instalarOraculo } = require("./oraculo.js");

let total = 0, bien = 0;
const ok = (nombre, cond, extra) => { total++; if (cond) bien++; console.log(`${cond ? "PASA " : "FALLA"}  ${nombre}${!cond && extra ? "\n        " + extra : ""}`); };
const limite = (nombre, texto) => console.log(`LÍMITE  ${nombre} — ${texto}`);
const sub = (lista, esperado) => { let i = 0; for (const x of lista) if (i < esperado.length && x === esperado[i]) i++; return i === esperado.length; };   // subsecuencia ordenada
const mv = slot => ({ kind: "move", slot }), sw = id => ({ kind: "switch", id });
const textos = t => (t.capturado || []).map(m => m.text);

(async () => {
  // ---------------------------------------------------------------- unitarias (bytes reales del juego)
  const dec = bytes => decodificar(Buffer.from(bytes));
  ok("decodificar: la introducción real ('¡A luchar contra PKMN TRAINER Debugger!') sin códigos de control",
     dec([0x52,0xbb,0x00,0xe0,0xe9,0xd7,0xdc,0xd5,0xe6,0x00,0xd7,0xe3,0xe2,0xe8,0xe6,0xd5,0x00,0x53,0x54,0x39,0xce,0xcc,0xbb,0xc3,0xc8,0xbf,0xcc,0xfe,0xbe,0xd9,0xd6,0xe9,0xdb,0xdb,0xd9,0xe6,0xab,0xfb]).text === "¡A luchar contra PKMN TRAINER Debugger!");
  ok("decodificar: 0xFE (salto de línea) se convierte en un espacio", dec([0x52,0xc7,0xd9,0xeb,0x00,0xe9,0xe7,0x23,0xfe,0xca,0xe7,0x6f,0xe5,0xe9,0xdd,0xd7,0xe3,0xab]).text === "¡Mew usó Psíquico!");
  ok("decodificar: el byte 0x39 ('~' en el charmap) se dibuja como espacio en pantalla y sale como espacio",
     dec([0x52,0xc7,0xd5,0xd7,0xdc,0xd5,0xe1,0xe4,0x39,0xd9,0xe2,0xd9,0xe1,0xdd,0xdb,0xe3,0xab]).text === "¡Machamp enemigo!");
  ok("decodificar: FC 06 07 (fuente) se consume entera y no deja códigos", dec([0xce,0xc3,0xca,0xc9,0xba,0xfc,0x06,0x07,0xca,0xe7,0x6f,0xe5,0xe9,0xdd,0xd7,0xe3]).text === "TIPO/Psíquico");
  ok("decodificar: 0xFB al final cierra la página y en medio separa dos páginas", dec([0xbb,0xab,0xfb]).pages.length === 1 && dec([0xbb,0xab,0xfb,0xc3,0xab]).pages.length === 2);
  const raro = dec([0xbb, 0xfc, 0x1e, 0xbb]);
  ok("decodificar: un código FC desconocido NO se oculta: queda como {fc:1e} y se informa", raro.text.includes("{fc:1e}") && raro.desconocidos.includes("fc:1e"));

  const b = await crearReproducible(process.env.TRE_ROM), { set } = sets(b.e);
  const species = new Set(b.e.catalog.species.map(x => x.name));
  const moves = new Set(b.e.catalog.moves.map(x => x.name));
  // lo que el filtro DESCARTA: aviso del menú, panel del movimiento (tipo, nombres de movimientos y PP) y nombres de las cajas de vida
  const esRuido = t => /^¿Qué debería hacer .+\?$/.test(t) || /^TIPO\//.test(t) || t === "PP" || /^.{0,2}\d+\/\d+$/.test(t) || moves.has(t) || species.has(t.replace(/[♂♀]$/, ""));
  const sinCodigos = t => !/[{}\u0000-\u001f]/.test(t) && t === t.trim() && !/\s{2,}/.test(t) && t.length > 0;

  // ---------------------------------------------------------------- escenarios del encargo
  // Cada uno: partida real, mensajes esperados (en orden) y comparación con el sondeo exacto cuadro a cuadro.
  async function escenario(nombre, equipos, acciones, esperado, extra = () => true) {
    const res = compararPartida(b, equipos, acciones), r = resumen(res);
    const porApply = res.turnos.map(textos), sinTexto = res.turnos.every(t => !t.error);
    const cumple = sinTexto && esperado.every((e, i) => sub(porApply[i] || [], e));
    ok(`${nombre}: mensajes esperados en orden ${JSON.stringify(esperado.flat())}`, cumple && extra(res), cumple ? "" : "capturado: " + JSON.stringify(porApply));
    ok(`${nombre}: lo capturado coincide con el sondeo cuadro a cuadro (0 perdidos, 0 sobrantes, ${r.mensajesExactos} mensajes)`,
       r.perdidos === 0 && r.sobrantes === 0 && r.turnosIguales === r.turnosAnalizados && r.mensajesExactos > 0, JSON.stringify(r));
    ok(`${nombre}: todos los textos están limpios (sin llaves, sin controles) y no sale nada del menú, del panel de movimientos ni ningún nombre de caja`,
       porApply.flat().every(sinCodigos) && !porApply.flat().some(esRuido));
    return res;
  }
  const buscarSemilla = (build, acciones, quiere, max = 60) => {         // semillas (idleFrames) hasta que ocurra el caso
    for (let idle = 0; idle < max; idle++) {
      const eq = build(); eq.idle = idle; const l = attachTextLog(b); b.start(eq.player, eq.enemy, "normal", idle);
      let hit = false; for (const a of acciones) { b.apply(a); hit = hit || b.messages.some(m => quiere.test(m.text)); } l.detach();
      if (hit) return idle;
    }
    return null;
  };

  await escenario("usar un movimiento + supereficaz (Mew Psíquico vs Machamp)", { player: [set("Mew", 50, ["Psíquico"], 1)], enemy: [set("Machamp", 50, ["Terremoto"], 100)] }, [mv(0)],
    [["¡Mew usó Psíquico!", "¡Es muy eficaz!"]]);
  await escenario("poco eficaz (Pistola Agua vs Blastoise)", { player: [set("Blastoise", 50, ["Pistola Agua"], 1)], enemy: [set("Blastoise", 50, ["Salpicadura"], 100)] }, [mv(0)],
    [["¡Blastoise usó Pistola Agua!", "No es muy eficaz…"]]);
  await escenario("sin efecto / inmunidad (Placaje vs Gengar)", { player: [set("Snorlax", 50, ["Placaje"], 1)], enemy: [set("Gengar", 50, ["Salpicadura"], 100)] }, [mv(0)],
    [["¡Snorlax usó Placaje!", "No afecta a Gengar enemigo…"]]);
  const crit = () => ({ player: [set("Arcanine", 50, ["Cuchillada"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] });
  const sCrit = buscarSemilla(crit, [mv(0)], /crítico/);
  ok("golpe crítico: existe una semilla (idleFrames) que lo provoca", sCrit !== null, "ninguna en 60");
  if (sCrit !== null) await escenario(`golpe crítico (Cuchillada, idleFrames=${sCrit})`, { ...crit(), idle: sCrit }, [mv(0)], [["¡Arcanine usó Cuchillada!", "¡Un golpe crítico!"]]);
  const fallo = () => ({ player: [set("Mew", 50, ["Electrocañón"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] });
  const sFallo = buscarSemilla(fallo, [mv(0)], /falló/);
  ok("fallo de un movimiento con precisión < 100: existe una semilla que lo provoca", sFallo !== null, "ninguna en 60");
  if (sFallo !== null) await escenario(`fallo de Electrocañón (precisión 50, idleFrames=${sFallo})`, { ...fallo(), idle: sFallo }, [mv(0)], [["¡Mew usó Electrocañón!", "¡El ataque de Mew falló!"]]);
  await escenario("KO del rival (Solgaleo vs Magikarp)", { player: [set("Solgaleo", 150, ["Meteoimpacto"], 1)], enemy: [set("Magikarp", 5, ["Salpicadura"], 100), set("Blissey", 50, ["Salpicadura"], 101)] }, [mv(0)],
    [["¡Solgaleo usó Meteoimpacto!", "¡Magikarp enemigo se debilitó!"]], res => res.turnos[0].fase === "action");
  const ko = await escenario("KO del jugador + cambio forzado (Magikarp vs Solgaleo, entra Mew)", { player: [set("Magikarp", 5, ["Salpicadura"], 1), set("Mew", 50, ["Psíquico"], 2)], enemy: [set("Solgaleo", 150, ["Meteoimpacto"], 100)] },
    [mv(0), sw(1)], [["¡Solgaleo enemigo usó Meteoimpacto!", "¡Magikarp se debilitó!"], ["¡Adelante, Mew!"]], res => res.turnos[0].fase === "party");
  ok("KO del jugador: tras el KO el conductor pide reemplazo (fase 'party') y el cambio forzado deja solo '¡Adelante, Mew!' en SU lista (no arrastra el KO)",
     ko.turnos[0].fase === "party" && JSON.stringify(textos(ko.turnos[1])) === JSON.stringify(["¡Adelante, Mew!"]));
  await escenario("cambio voluntario + habilidad al entrar (Mew → Arcanine, Intimidación)", { player: [set("Mew", 50, ["Psíquico"], 1), set("Arcanine", 50, ["Lanzallamas"], 2)], enemy: [set("Machamp", 50, ["Terremoto"], 100)] }, [sw(1)],
    [["¡Ya vale, Mew! ¡Ven aquí!", "¡Adelante, Arcanine!", "¡Intimidación de Arcanine baja el Ataque de Machamp enemigo!"]]);

  // ---------------------------------------------------------------- partidas largas: >= 10 turnos distintos
  const largaBuild = idle => ({ idle,
    player: [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Doble Patada", "Salpicadura"], 1), set("Snorlax", 100, ["Golpe Cuerpo", "Terremoto", "Placaje", "Salpicadura"], 2), set("Arcanine", 100, ["Lanzallamas", "Cuchillada", "Trueno", "Salpicadura"], 3)],
    enemy: [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Placaje"], 100), set("Blissey", 100, ["Placaje", "Doble Patada"], 101), set("Blissey", 100, ["Cuchillada", "Placaje"], 102)] });
  const politica = (bb, i) => {
    const la = bb.legalActions(); if (!la.length) return null;
    if (bb.phase() === "party") return la[0];
    const sws = la.filter(a => a.kind === "switch"), mvs = la.filter(a => a.kind === "move");
    return i % 5 === 4 && sws.length ? sws[i % sws.length] : mvs[i % mvs.length];
  };
  let turnosTot = 0, perd = 0, sobr = 0, mensajes = 0, difMin = 99, difMax = -99, descartes = new Set(), distintos = new Set(), desconocidos = new Set();
  for (const idle of [0, 7]) {
    const res = compararPartida(b, largaBuild(idle), politica, { max: 12 }), r = resumen(res);
    turnosTot += r.turnosAnalizados; perd += r.perdidos; sobr += r.sobrantes; mensajes += r.mensajesExactos;
    if (r.difFramesMin !== null) { difMin = Math.min(difMin, r.difFramesMin); difMax = Math.max(difMax, r.difFramesMax); }
    res.sinSenal.forEach(t => descartes.add(t)); res.desconocidos.forEach(c => desconocidos.add(c)); res.turnos.forEach(t => textos(t).forEach(x => distintos.add(x)));
    ok(`partida larga (idleFrames=${idle}): ${r.turnosAnalizados} applies, todos iguales al sondeo exacto`, r.turnosAnalizados >= 12 && r.turnosIguales === r.turnosAnalizados, JSON.stringify(r));
  }
  ok(`en total ${turnosTot} turnos distintos (>= 10): 0 mensajes perdidos y 0 duplicados/sobrantes en ${mensajes} mensajes`, turnosTot >= 10 && perd === 0 && sobr === 0);
  ok(`el 'frame' del mensaje es el primer frame en que el hook lo ve: entre ${difMin} y ${difMax} frames después del instante exacto (<= 16)`, difMin >= 0 && difMax <= 16);
  ok(`lo que el filtro descarta (${descartes.size} textos distintos) son solo avisos del menú, panel de movimientos (tipo, nombres, PP) y nombres de caja de vida`, [...descartes].every(esRuido), JSON.stringify([...descartes].filter(t => !esRuido(t))));
  ok("no apareció ningún código de control desconocido en las partidas largas", desconocidos.size === 0, JSON.stringify([...desconocidos]));
  console.log(`        textos distintos capturados en las partidas largas (${distintos.size}): ` + JSON.stringify([...distintos].slice(0, 60)));

  // ---------------------------------------------------------------- determinismo: con y sin attachTextLog
  const specFinal = [[set("Solgaleo", 150, ["Meteoimpacto"], 1), set("Mew", 50, ["Psíquico"], 2)], [set("Magikarp", 5, ["Salpicadura"], 100), set("Blissey", 50, ["Salpicadura"], 101)], "normal", 0];
  const jugar = conLog => {
    const l = conLog ? attachTextLog(b) : null, porApply = []; b.start(...specFinal); let n = 0;
    while (b.phase() !== "ended" && n < 60) { const la = b.legalActions(), mvs = la.filter(a => a.kind === "move"); b.apply(mvs.length ? mvs[0] : la[0]); if (conLog) porApply.push(b.messages.map(m => ({ ...m }))); n++; }
    const r = { st: b.state(), log: b.log(), frames: b.frames, porApply, n }; if (l) l.detach(); return r;
  };
  const sin = jugar(false), con = jugar(true);
  ok(`combate completo (${con.n} applies) con y sin attachTextLog: estado final y nº de frames idénticos`, JSON.stringify([sin.st, sin.frames]) === JSON.stringify([con.st, con.frames]) && con.st.outcome > 0);
  const l2 = attachTextLog(b), rep = b.replay(sin.log); const msgRep = b.messages.map(m => m.text); l2.detach();
  ok("replay del log CON attachTextLog da el mismo estado final que la partida original SIN él", JSON.stringify(rep) === JSON.stringify(sin.st));
  const l3 = attachTextLog(b); const porApplyRep = []; b.start(...specFinal); for (const a of sin.log.actions) { b.apply(a); porApplyRep.push(b.messages.map(m => ({ ...m }))); } l3.detach();
  ok("los mensajes (texto y frame) de la repetición coinciden con los de la partida original, apply a apply", JSON.stringify(porApplyRep) === JSON.stringify(con.porApply));
  console.log("        mensajes del último apply (fin del combate): " + JSON.stringify((con.porApply[con.n - 1] || []).map(m => m.text)));

  // ---------------------------------------------------------------- ciclo de vida de attachTextLog
  const H0 = { step: b.hooks.step.length, tick: b.hooks.tick.length, applied: b.hooks.applied.length };
  const logA = attachTextLog(b), vistos = [];
  b.onMessage((m, bb) => vistos.push({ ...m }));
  b.start([set("Mew", 50, ["Psíquico", "Rayo Hielo"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0);
  const intro1 = b.messages.map(m => m.text); const nIntro = vistos.length;
  b.apply(mv(0)); const m1 = b.messages.map(m => ({ ...m })); b.apply(mv(1)); const m2 = b.messages.map(m => ({ ...m }));
  ok("messages se reinicia en cada apply: el segundo apply no arrastra los mensajes del primero", m1.length > 0 && m2.length > 0 && !m2.some(x => m1.some(y => y.frame === x.frame)) && m2[0].text.includes("Rayo Hielo"));
  ok("onMessage avisa de cada mensaje, en el mismo orden y con los mismos datos que messages", JSON.stringify(vistos.slice(nIntro)) === JSON.stringify([...m1, ...m2]));
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0);
  ok("start() de un combate nuevo vacía messages: no queda nada del combate anterior", b.messages.every(x => !/Rayo Hielo|Psíquico/.test(x.text)));
  logA.detach();
  ok("detach() deja los hooks como estaban y quita onMessage", b.hooks.step.length === H0.step && b.hooks.tick.length === H0.tick && b.hooks.applied.length === H0.applied && b.onMessage === undefined);
  const nAntes = b.messages.length; b.apply(mv(0));
  ok("tras detach() ya no se registra nada", b.messages.length === nAntes);
  const lT = attachTextLog(b); b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0); b.apply(mv(0)); const conAntes = b.messages.map(m => ({ ...m })); lT.detach();
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0); const lD = attachTextLog(b); b.apply(mv(0)); const conDespues = b.messages.map(m => ({ ...m })); lD.detach();
  ok("engancharlo antes o después de start() da los mismos mensajes del apply", JSON.stringify(conAntes) === JSON.stringify(conDespues));

  // ---------------------------------------------------------------- límites conocidos (se declaran, no se ocultan)
  {
    const l = attachTextLog(b), o = instalarOraculo(b); b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0);
    const enHooks = b.messages.map(m => m.text), enExacto = o.mensajes.map(m => m.text); o.restaurar(); l.detach();
    ok("introducción: con el conductor ≥1.1 (pasos de ≤16 frames si hay hooks) los hooks ven en start() TODOS los mensajes del sondeo cuadro a cuadro", enHooks.every(t => enExacto.includes(t)) && enHooks.length === enExacto.length && enHooks.length >= 3);
    limite("introducción de start()", `los hooks ven ${enHooks.length} de ${enExacto.length} mensajes (${JSON.stringify(enHooks)} frente a ${JSON.stringify(enExacto)}): start() avanza 300+idleFrames y 700 frames sin disparar hooks. NO se garantiza captura de la introducción; los applies sí.`);
  }
  limite("dos mensajes iguales seguidos", "si el juego mostrara dos veces el MISMO texto sin otro distinto entre medias, la lectura del búfer no cambia y se vería uno solo. NO VERIFICADO si el juego lo hace; no apareció en las partidas probadas.");
  limite("resolución del frame", "'frame' = primer frame en que un hook ve el mensaje; el instante real es anterior en 0 a 16 frames (medido arriba).");
  limite("mensajes tras el fin del combate", "el conductor deja de avanzar al detectar el resultado (fase 'ended'); lo que el juego mostraría después no se pulsa ni se captura.");

  console.log(`\n${bien}/${total} OK`);
  process.exit(bien === total ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
