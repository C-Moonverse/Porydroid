"use strict";
// Sondeo EXACTO cuadro a cuadro, solo para pruebas: envuelve e.run (1 frame por llamada) y lee el búfer tras cada frame.
// No usa los hooks ni la lógica de muestreo de battle_text.js: aplica las mismas reglas (fase "busy", señal de
// controlador, texto viejo del menú) pero con resolución de 1 frame, para comprobar que attachTextLog no pierde
// ni duplica mensajes. Se comprobó que NO altera el emulador (estado y frames idénticos con y sin sondeo).
const BT = require("../battle_text.js");
const AD_CTRL = 0x03002EA8;

function instalarOraculo(b) {
  const run0 = b.e.run.bind(b.e);
  const o = { mensajes: [], sinSenal: [] };      // sinSenal: cadenas vistas en fase "busy" que NUNCA tuvieron la señal (descartadas)
  let ui = null, cur = null;
  const cerrar = () => { if (cur && !cur.senal) o.sinSenal.push(BT.decodificar(cur.by).text); cur = null; };
  b.e.run = (n, render) => {
    for (let i = 0; i < n; i++) {
      run0(1, render);
      const frame = b.frames + i + 1;               // step() suma b.frames DESPUÉS de run()
      const by = BT.leerBytes(b), k = by && by.toString("latin1"), ph = b.phase();
      if (ph !== "busy") { cerrar(); ui = k; continue; }
      if (by === null || by.length === 0 || k === ui) continue;
      if (!cur || cur.k !== k) { cerrar(); cur = { k, by, frame, senal: false }; }
      if (!cur.senal && (b.r32(AD_CTRL) === BT.CTRL_TEXTO || b.r32(AD_CTRL + 4) === BT.CTRL_TEXTO)) {
        cur.senal = true;
        for (const t of BT.decodificar(cur.by).pages) o.mensajes.push({ frame: cur.frame, text: t });
      }
    }
  };
  o.restaurar = () => { cerrar(); b.e.run = run0; };
  return o;
}
module.exports = { instalarOraculo };
