"use strict";
// E1 — Texto de batalla para el conductor de PoryBattle (modo ROM).
//
//   const { attachTextLog } = require("./battle_text.js");
//   const log = attachTextLog(battle);        // ANTES o DESPUÉS de battle.start(...)
//   battle.apply({ kind: "move", slot: 0 });
//   battle.messages   // [{ frame, text }]  mensajes de ESE apply, en español y sin códigos de control
//   log.onMessage((msg, battle) => ...);      // aviso en cuanto se detecta cada mensaje
//   log.detach();                              // deja de observar
//
// No edita driver.js: usa solo battle.on("step" | "tick" | "applied") y LEE la RAM (r32). No pulsa teclas,
// no avanza frames y no cambia ninguna estructura del conductor salvo añadir `messages` y `onMessage`.
//
// Qué lee (ver DIRECCIONES_TEXTO.md): un único búfer de EWRAM, 0x02000738, que contiene la cadena que el
// juego está mostrando (aviso del menú, panel del movimiento, mensajes de combate y los nombres que se
// escriben en las cajas de vida), terminada en 0xFF. Para quedarse SOLO con los mensajes se exige además ver
// el puntero de controlador 0x08057459 (en el jugador o en el rival) mientras ese texto está en el búfer:
// los nombres de las cajas de vida nunca lo tienen (ver DIRECCIONES_TEXTO.md).
//
// Límites (también en INFORME.md):
//  - `frame` es el primer frame en que un hook VE el mensaje; el mensaje pudo aparecer hasta ~16 frames antes
//    (el conductor pulsa A 2 frames y espera 14, y los hooks solo se disparan entre pulsaciones).
//  - Dos mensajes consecutivos con el MISMO texto, sin otro distinto entre medias, se ven como uno solo.
//  - Hay tramos ciegos del conductor (start(): 300+idleFrames y 700 frames sin hooks): los mensajes de
//    introducción del combate pueden perderse. No se garantizan.
//  - La dirección es la de TRE ES 3.1 (SHA-1 32d9e438…). En otra ROM hay que volver a localizarla.

const path = require("path");
const text = require(path.resolve(__dirname, "../../kit/tools/text.js"));

const AD_CTRL = 0x03002EA8;          // controlador del jugador; el del rival está 4 bytes después (mismo valor que AD.ctrl del conductor)
const ADDR_MENSAJE = 0x02000738;     // VERIFICADO: ver DIRECCIONES_TEXTO.md
const CTRL_TEXTO = 0x08057459;      // VERIFICADO por observación (ver DIRECCIONES_TEXTO.md); el nombre de la función NO está verificado
const MAX_BYTES = 256;               // se lee en bloques de 32 bytes hasta hallar 0xFF (o este tope)
// Códigos del juego que aparecen en el búfer. Solo se interpretan los documentados en charmap_es.txt:
const FB = 0xFB;                     // fin de página (visto al final de "se debilitó"); en medio separa dos páginas
const FE = 0xFE;                     // salto de línea dentro del recuadro (verificado en pantalla)
const ESPACIO_DURO = 0x39;           // el charmap lo llama '~'; en pantalla se dibuja como espacio (captura e07_m3.png)
// Nº de bytes de argumento tras FC xx. Documentado en charmap_es.txt (líneas 160 y 438-449): 01/02/03 y 08 → 1, 04 → 3, 06 → 1 (id de fuente), 0C → 1 (TALL_PLUS = FC 0C FB).
// 07 y 09 → 0 NO lo dice el charmap: es una suposición (NO VERIFICADO; en el búfer solo se ha visto FC 06 07).
const ARGS_FC = { 0x01: 1, 0x02: 1, 0x03: 1, 0x04: 3, 0x06: 1, 0x07: 0, 0x08: 1, 0x09: 0, 0x0C: 1 };

// Lee los bytes de la cadena (sin el 0xFF). null si no hay terminador dentro de MAX_BYTES.
function leerBytes(b, addr = ADDR_MENSAJE) {
  const out = [];
  for (let off = 0; off < MAX_BYTES; off += 4) {
    const w = b.r32(addr + off);
    for (let k = 0; k < 4; k++) { const x = (w >>> (8 * k)) & 0xFF; if (x === 0xFF) return Buffer.from(out); out.push(x); }
  }
  return null;
}

// bytes del juego -> texto limpio. Devuelve { pages: [string], text, desconocidos }.
// `pages` separa el texto por 0xFB (fin de página); `text` es la unión con un espacio.
function decodificar(bytes) {
  let s = "", run = [], desconocidos = []; const pages = [];
  const vaciar = () => { if (run.length) { s += text.decode(Buffer.from([...run, 0xFF])); run = []; } };
  const cerrar = () => { const t = s.replace(/\s+/g, " ").trim(); if (t) pages.push(t); s = ""; };
  for (let i = 0; i < bytes.length; i++) {
    const x = bytes[i];
    if (x === FE || x === ESPACIO_DURO) { vaciar(); s += " "; }
    else if (x === 0x53 || x === 0x54) {            // casillas del logo "PK" "MN" (charmap: PKMN = 53 54); en pantalla se dibujan como el logo, no como katakana
      vaciar(); if (x === 0x53 && bytes[i + 1] === 0x54) { s += "PKMN"; i++; } else s += x === 0x53 ? "PK" : "MN";
    }
    else if (x === FB) { vaciar(); cerrar(); }
    else if (x === 0xFC) {
      vaciar(); const code = bytes[i + 1];
      if (code in ARGS_FC) i += 1 + ARGS_FC[code];
      else { desconocidos.push(`fc:${(code ?? 0).toString(16)}`); s += `{fc:${(code ?? 0).toString(16)}}`; i += 1; }
    } else run.push(x);
  }
  vaciar(); cerrar();
  return { pages, text: pages.join(" "), desconocidos };
}

function attachTextLog(b, opts = {}) {
  const addr = opts.addr ?? ADDR_MENSAJE;
  const st = { activo: true, ui: null, cur: null, armado: false, spec: b.spec, frames: b.frames, desconocidos: new Set() };
  const callbacks = [];
  b.messages = [];
  b.onMessage = fn => { callbacks.push(fn); return b; };

  const clave = bytes => (bytes === null ? null : bytes.toString("latin1"));
  const vaciar = () => { b.messages = []; st.ui = null; st.cur = null; };
  const emitir = (cur, bb) => {
    const d = decodificar(cur.bytes);
    d.desconocidos.forEach(c => st.desconocidos.add(c));
    for (const t of d.pages) {
      const msg = { frame: cur.frame, text: t };
      if (opts.raw) msg.raw = cur.bytes.toString("hex");
      bb.messages.push(msg);
      for (const f of callbacks) f(msg, bb);
    }
  };

  function muestrear(bb) {
    if (!st.activo) return;
    if (bb.spec !== st.spec || bb.frames < st.frames) { st.spec = bb.spec; vaciar(); st.armado = false; }   // start() nuevo
    st.frames = bb.frames;
    const ph = bb.phase();
    if (ph === "action" || ph === "party") { st.armado = true; }                  // pantalla de decisión: el siguiente apply empieza aquí
    else if (st.armado && (ph === "move" || ph === "busy")) { st.armado = false; vaciar(); }   // empezó un apply: lista vacía

    const bytes = leerBytes(bb, addr), k = clave(bytes);
    if (ph !== "busy") { st.ui = k; st.cur = null; return; }                       // menú / equipo / fin: texto de interfaz
    if (bytes === null || bytes.length === 0 || k === st.ui) return;               // sin terminador, vacío, o texto viejo del menú
    if (!st.cur || st.cur.k !== k) st.cur = { k, bytes, frame: bb.frames, confirmado: false };   // cadena nueva: primer frame en que se ve
    if (!st.cur.confirmado && (bb.r32(AD_CTRL) === CTRL_TEXTO || bb.r32(AD_CTRL + 4) === CTRL_TEXTO)) {
      st.cur.confirmado = true; emitir(st.cur, bb);                               // se está escribiendo en el recuadro: es un mensaje
    }
  }

  b.on("step", muestrear); b.on("tick", muestrear);
  return {
    desconocidos: () => [...st.desconocidos],        // códigos de control sin interpretar vistos hasta ahora
    detach() {
      st.activo = false;
      for (const [ev, fn] of [["step", muestrear], ["tick", muestrear]]) { const i = b.hooks[ev].indexOf(fn); if (i >= 0) b.hooks[ev].splice(i, 1); }
      delete b.onMessage;
    },
  };
}

module.exports = { attachTextLog, decodificar, leerBytes, ADDR_MENSAJE, CTRL_TEXTO };
