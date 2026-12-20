"use strict";
// Verifica que un objeto equipado en el set se acepta en validate/start y el combate arranca.
const path = require("path");
const RD = Date, T = 1700000000000;
global.Date = class extends RD {
  constructor(...a) { if (a.length) super(...a); else super(T); }
  static now() { return T; }
};
const { RomBattle } = require("../../../kit/porybattle_rom/driver.js");
const { DESIGN } = require("../lib/held_items.js");

const ROM = process.env.TRE_ROM;
if (!ROM) { console.error("Falta TRE_ROM"); process.exit(2); }

(async () => {
  const b = await RomBattle.create(ROM);
  global.Date = RD;
  const e = b.e;
  const sid = (n) => e.find("species", n).id;
  const mid = (n) => e.find("moves", n).id;
  const leftovers = e.find("items", "Restos").id;
  const set = (sp, item, seed) => ({
    species: sid(sp), level: 100, item, moves: [mid("Placaje"), 0, 0, 0],
    abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null,
    ppBonuses: 0, seed, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 },
    evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 },
  });
  console.log("DESIGN", JSON.stringify(DESIGN, null, 2));
  console.log("Restos id", leftovers);
  const err0 = e.validate([set("Mew", 0, 1)], "normal");
  const err1 = e.validate([set("Mew", leftovers, 1)], "normal");
  console.log("validate sin objeto:", err0);
  console.log("validate con Restos:", err1);
  b.start([set("Mew", leftovers, 1)], [set("Magikarp", 0, 100)], "normal", 0);
  console.log("start con Restos: phase", b.phase(), "frames", b.frames);
  const r = b.apply({ kind: "move", slot: 0 });
  console.log("apply move ok phase", r.phase, "frames", b.frames, "outcome", r.outcome);
  // Exports WASM
  const names = Object.keys(b.e.M).filter((k) => k.startsWith("_host_")).sort();
  console.log("host exports:", names.join(", "));
  console.log("has _host_write32:", typeof b.e.M._host_write32 === "function");
})().catch((e) => { console.error(e); process.exit(1); });
