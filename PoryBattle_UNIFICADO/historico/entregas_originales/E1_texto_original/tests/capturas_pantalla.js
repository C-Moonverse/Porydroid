"use strict";
// Verificación VISUAL: recorta el recuadro de texto de la pantalla (240x160) en el instante en que el juego TERMINA de escribir
// cada mensaje, y junta las tiras, en orden, en hojas PNG para compararlas a ojo con lo que captura attachTextLog.
// No altera el combate: solo avanza de 1 en 1 frame con render (comprobado: mismo estado y frames que sin render).
// Uso: TRE_ROM=... TRE_SIM=... node tests/capturas_pantalla.js
const path = require("path"), fs = require("fs");
const KIT = path.resolve(__dirname, "../../../kit");
process.env.TRE_SIM = process.env.TRE_SIM || KIT + "/simulador-tre/";
const { RomBattle } = require(KIT + "/porybattle_rom/driver.js");
const { savePng } = require(KIT + "/tools/png.js");
const { attachTextLog } = require("../battle_text.js");
const { crearReproducible, sets } = require("./helpers.js");

const BT = require("../battle_text.js");
const OUT = path.resolve(__dirname, "../capturas"); fs.mkdirSync(OUT, { recursive: true });
const FILAS = [112, 160];                 // recuadro de texto (filas de la pantalla de 160)
const AD_CTRL = 0x03002EA8;

// Envuelve e.run para avanzar de 1 en 1 frame CON render (no altera el emulador: ver INFORME) y recortar el recuadro de texto
// en cuanto el juego termina de escribir cada mensaje (la señal del controlador se apaga). No pulsa teclas ni cambia el calendario.
function instalarCapturas(b) {
  const run0 = b.e.run.bind(b.e), tiras = [];
  let cur = null, ui = null;
  const crop = () => Buffer.from(Buffer.from(b.e.framebuffer()).subarray(FILAS[0] * 240 * 4, FILAS[1] * 240 * 4));
  const cerrar = () => { if (cur && cur.visto && !cur.tomada) tiras.push({ texto: BT.decodificar(cur.by).text, tira: null }); cur = null; };
  b.e.run = (n, render) => {
    for (let i = 0; i < n; i++) {
      run0(1, true);
      const by = BT.leerBytes(b), k = by && by.toString("latin1"), ph = b.phase();
      if (ph !== "busy") { cerrar(); ui = k; continue; }
      if (by === null || !by.length || k === ui) continue;
      if (!cur || cur.k !== k) { cerrar(); cur = { k, by, visto: false, tomada: false }; }
      const senal = b.r32(AD_CTRL) === BT.CTRL_TEXTO || b.r32(AD_CTRL + 4) === BT.CTRL_TEXTO;
      if (senal) cur.visto = true;
      else if (cur.visto && !cur.tomada) { cur.tomada = true; tiras.push({ texto: BT.decodificar(cur.by).text, tira: crop() }); }
    }
  };
  return { tiras, restaurar: () => { cerrar(); b.e.run = run0; } };
}
function hoja(file, tiras) {              // dos columnas (izquierda: tiras 1..n/2, derecha: el resto), separadas por una línea gris
  const alto = FILAS[1] - FILAS[0], sep = 2, W = 240 * 2 + sep, filasCol = Math.ceil(tiras.length / 2), H = filasCol * (alto + sep), buf = Buffer.alloc(W * H * 4, 0x80);
  tiras.forEach((t, i) => {
    const col = i < filasCol ? 0 : 1, fila = i % filasCol;
    for (let y = 0; y < alto; y++) t.copy(buf, ((fila * (alto + sep) + y) * W + col * (240 + sep)) * 4, y * 240 * 4, (y + 1) * 240 * 4);
  });
  savePng(file, buf, W, H, 2);
}

async function capturarEscenario(b, nombre, build, acciones, quiere) {
  for (let idle = 0; idle < 60; idle++) {
    const eq = build(idle), log = attachTextLog(b), cap = instalarCapturas(b), capt = [];
    b.start(eq.player, eq.enemy, "normal", idle);
    const introCapt = b.messages.map(m => m.text), nIntro = cap.tiras.length;   // introducción: tramos ciegos de start(), solo informativa
    for (const a of acciones) { b.apply(a); capt.push(...b.messages.map(m => m.text)); }
    cap.restaurar(); log.detach();
    const vistos = cap.tiras.slice(nIntro).map(t => t.texto);
    if (!quiere || capt.some(t => quiere.test(t)))
      return { nombre, idle, capt, vistos, introCapt, introVista: cap.tiras.slice(0, nIntro).map(t => t.texto), tiras: cap.tiras.filter(t => t.tira).map(t => t.tira), nIntro };
  }
  return { nombre, idle: null, capt: [], vistos: [], introCapt: [], introVista: [], tiras: [], nIntro: 0 };
}

async function capturarPartida(b, build, politica, max, idle) {
  const eq = build(idle), log = attachTextLog(b), cap = instalarCapturas(b), capt = [], porTurno = [];
  b.start(eq.player, eq.enemy, "normal", idle);
  const nIntro = cap.tiras.length;
  for (let i = 0; i < max; i++) {
    const a = politica(b, i); if (!a || b.phase() === "ended") break;
    b.apply(a); const t = b.messages.map(m => m.text); porTurno.push(t); capt.push(...t);
  }
  cap.restaurar(); log.detach();
  return { idle, capt, porTurno, vistos: cap.tiras.slice(nIntro).map(t => t.texto), introVista: cap.tiras.slice(0, nIntro).map(t => t.texto),
           tiras: cap.tiras.filter(t => t.tira).map(t => t.tira), nIntro };
}

(async () => {
  const b = await crearReproducible(process.env.TRE_ROM), { set } = sets(b.e);
  const mv = s => ({ kind: "move", slot: s }), sw = id => ({ kind: "switch", id });
  const E = (P, E) => () => ({ player: P, enemy: E });
  const esc = [
    ["01_usar_y_supereficaz", i => ({ player: [set("Mew", 50, ["Psíquico"], 1)], enemy: [set("Machamp", 50, ["Terremoto"], 100)] }), [mv(0)], null],
    ["02_poco_eficaz", i => ({ player: [set("Blastoise", 50, ["Pistola Agua"], 1)], enemy: [set("Blastoise", 50, ["Salpicadura"], 100)] }), [mv(0)], null],
    ["03_sin_efecto", i => ({ player: [set("Snorlax", 50, ["Placaje"], 1)], enemy: [set("Gengar", 50, ["Salpicadura"], 100)] }), [mv(0)], null],
    ["04_critico", i => ({ player: [set("Arcanine", 50, ["Cuchillada"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] }), [mv(0)], /crítico/],
    ["05_fallo", i => ({ player: [set("Mew", 50, ["Electrocañón"], 1)], enemy: [set("Blissey", 100, ["Salpicadura"], 100)] }), [mv(0)], /falló/],
    ["06_ko_rival", i => ({ player: [set("Solgaleo", 150, ["Meteoimpacto"], 1)], enemy: [set("Magikarp", 5, ["Salpicadura"], 100), set("Blissey", 50, ["Salpicadura"], 101)] }), [mv(0)], null],
    ["07_ko_jugador_y_forzado", i => ({ player: [set("Magikarp", 5, ["Salpicadura"], 1), set("Mew", 50, ["Psíquico"], 2)], enemy: [set("Solgaleo", 150, ["Meteoimpacto"], 100)] }), [mv(0), sw(1)], null],
    ["08_cambio_voluntario_e_intimidacion", i => ({ player: [set("Mew", 50, ["Psíquico"], 1), set("Arcanine", 50, ["Lanzallamas"], 2)], enemy: [set("Machamp", 50, ["Terremoto"], 100)] }), [sw(1)], null],
  ];
  const grupos = [["A", [0, 1, 2]], ["B", [3, 4, 5]], ["C", [6, 7]]], resumen = [];
  for (const [g, idx] of grupos) {
    const tiras = [], filas = [];
    for (const i of idx) {
      const [n, build, acc, quiere] = esc[i], r = await capturarEscenario(b, n, build, acc, quiere);
      const igual = JSON.stringify(r.capt) === JSON.stringify(r.vistos);
      console.log(`${n}  (idle=${r.idle})  turnos: attachTextLog == lo que termina de escribirse en pantalla: ${igual}`);
      console.log(`   [introducción de start(): pantalla ${r.introVista.length} mensajes, attachTextLog ${r.introCapt.length}]`);
      let k = tiras.length;
      r.introVista.forEach(t => console.log(`   ${String(++k).padStart(2)}. (intro) ${t}`));
      r.capt.forEach(t => console.log(`   ${String(++k).padStart(2)}. ${t}`));
      if (!igual) console.log("   PANTALLA:", JSON.stringify(r.vistos));
      const todos = [...r.introVista, ...r.vistos];
      r.tiras.forEach((t, j) => { tiras.push(t); filas.push({ n: tiras.length, escenario: n, idle: r.idle, intro: j < r.nIntro, texto: todos[j] }); });
    }
    hoja(path.join(OUT, `hoja_${g}.png`), tiras); resumen.push(...filas); console.log(`-> capturas/hoja_${g}.png (${tiras.length} tiras)\n`);
  }
  // --- partida larga: >= 12 applies seguidos, con movimientos, cambios y mensajes variados ---
  const largaBuild = () => ({
    player: [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Doble Patada", "Salpicadura"], 1), set("Snorlax", 100, ["Golpe Cuerpo", "Terremoto", "Placaje", "Salpicadura"], 2), set("Arcanine", 100, ["Lanzallamas", "Cuchillada", "Trueno", "Salpicadura"], 3)],
    enemy: [set("Blissey", 100, ["Cuchillada", "Electrocañón", "Placaje"], 100), set("Blissey", 100, ["Placaje", "Doble Patada"], 101), set("Blissey", 100, ["Cuchillada", "Placaje"], 102)] });
  const politica = (bb, i) => {
    const la = bb.legalActions(); if (!la.length) return null;
    if (bb.phase() === "party") return la[0];
    const sw = la.filter(a => a.kind === "switch"), mvs = la.filter(a => a.kind === "move");
    if (i % 5 === 4 && sw.length) return sw[i % sw.length];
    return mvs[i % mvs.length];
  };
  const L = await capturarPartida(b, largaBuild, politica, 12, 0);
  const igualL = JSON.stringify(L.capt) === JSON.stringify(L.vistos);
  console.log(`PARTIDA LARGA (idle=0): ${L.porTurno.length} applies, ${L.capt.length} mensajes; attachTextLog == pantalla: ${igualL}`);
  let kk = L.nIntro; L.porTurno.forEach((t, i) => { console.log(`  turno ${i + 1}:`); t.forEach(m => console.log(`   ${String(++kk).padStart(2)}. ${m}`)); });
  if (!igualL) console.log("   PANTALLA:", JSON.stringify(L.vistos));
  const mitad = Math.ceil(L.tiras.length / 2);
  hoja(path.join(OUT, "hoja_D1.png"), L.tiras.slice(0, mitad)); hoja(path.join(OUT, "hoja_D2.png"), L.tiras.slice(mitad));
  console.log(`-> capturas/hoja_D1.png (tiras 1-${mitad}), hoja_D2.png (${mitad + 1}-${L.tiras.length}); las ${L.nIntro} primeras son la introducción de start()`);
  fs.writeFileSync(path.join(OUT, "hojas.json"), JSON.stringify(resumen, null, 1));
})().catch(e => { console.error(e); process.exit(2); });
