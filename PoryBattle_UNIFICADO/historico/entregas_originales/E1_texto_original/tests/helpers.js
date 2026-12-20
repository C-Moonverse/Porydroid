"use strict";
// Utilidades compartidas por las pruebas y las herramientas de verificación de E1.
const path = require("path");
const KIT = path.resolve(__dirname, "../../../kit");
process.env.TRE_SIM = process.env.TRE_SIM || KIT + "/simulador-tre/";
const { RomBattle, K, AD } = require(KIT + "/porybattle_rom/driver.js");
const text = require(KIT + "/tools/text.js");
const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
// Sets de prueba (mismo formato que test_b3_driver.js del conductor)
function sets(e) {
  const sid = n => e.find("species", n).id, mid = n => e.find("moves", n).id;
  const set = (sp, lv, moves, seed) => ({ species: sid(sp), level: lv, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4), abilitySlot: 0, nature: 0, shiny: false,
    gender: "", nickname: "", friendship: null, ppBonuses: 0, seed, ivs: IV, evs: EV0 });
  return { set };
}
// La ROM toma la hora real al CREAR el emulador (RTC): con la hora fijada, la misma entrada da el mismo combate en cualquier proceso.
const RD = Date, T_FIJO = 1700000000000;
async function crearReproducible(rom) {
  global.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(T_FIJO); } static now() { return T_FIJO; } };
  try { return await RomBattle.create(rom); } finally { global.Date = RD; }
}
module.exports = { RomBattle, K, AD, text, sets, crearReproducible, KIT };
