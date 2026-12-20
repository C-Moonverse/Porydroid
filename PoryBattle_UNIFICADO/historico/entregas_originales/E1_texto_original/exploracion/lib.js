// Utilidades de EXPLORACIÓN (no forman parte del entregable). Solo lectura de RAM; no toca driver.js.
const path = require("path");
const KIT = path.resolve(__dirname, "../../../kit");
process.env.TRE_SIM = process.env.TRE_SIM || KIT + "/simulador-tre/";
const { RomBattle, K, AD } = require(KIT + "/porybattle_rom/driver.js");
const text = require(KIT + "/tools/text.js");
const { savePng } = require(KIT + "/tools/png.js");
const IV = { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 }, EV0 = { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 };
function sets(e) {
  const sid = n => e.find("species", n).id, mid = n => e.find("moves", n).id, aid = n => e.find("abilities", n).id;
  const set = (sp, lv, moves, seed, extra = {}) => ({ species: sid(sp), level: lv, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4),
    abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null, ppBonuses: 0, seed, ivs: IV, evs: EV0, ...extra });
  return { set, sid, mid, aid };
}
// volcado rápido por palabras de 32 bits
function dump32(b, start, len) { const out = Buffer.alloc(len); for (let i = 0; i < len; i += 4) out.writeUInt32LE(b.r32(start + i), i); return out; }
const EW = [0x02000000, 0x02040000], IW = [0x03000000, 0x03008000];
function findAll(b, bytes, regions = [EW, IW]) {
  const pat = Buffer.from(bytes), hits = [];
  for (const [s, e] of regions) { const buf = dump32(b, s, e - s); let i = -1; while ((i = buf.indexOf(pat, i + 1)) >= 0) hits.push(s + i); }
  return hits;
}
const shot = (b, file) => { b.e.run(1, true); b.frames += 1; savePng(file, Buffer.from(b.e.framebuffer()), 240, 160, 3); };
// secuencia de teclas de apply() para "usar el movimiento slot" (copiada del conductor; solo exploración)
function chooseMove(b, slot) {
  b.press(K.LEFT, 4, 8); b.press(K.UP, 4, 8); b.press(K.A, 4, 10); b.waitFor("move");
  b.press(K.LEFT, 4, 8); b.press(K.UP, 4, 8); if (slot === 1 || slot === 3) b.press(K.RIGHT, 4, 8); if (slot >= 2) b.press(K.DOWN, 4, 8);
  b.press(K.A, 4, 10);
}
module.exports = { RomBattle, K, AD, text, savePng, sets, dump32, findAll, shot, chooseMove, EW, IW, KIT };
// Fija la hora real SOLO mientras se crea el emulador (ahí lee el RTC): misma entrada => mismo combate entre procesos.
const RD = Date, T_FIJO = 1700000000000;
async function crearReproducible(rom) {
  global.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(T_FIJO); } static now() { return T_FIJO; } };
  try { return await RomBattle.create(rom); } finally { global.Date = RD; }
}
module.exports.crearReproducible = crearReproducible;
