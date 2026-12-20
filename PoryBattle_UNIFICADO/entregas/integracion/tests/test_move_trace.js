"use strict";
const RD = Date, T = 1700000000000;
global.Date = class extends RD {
  constructor(...a) { if (a.length) super(...a); else super(T); }
  static now() { return T; }
};
const { RomBattle } = require("../../../kit/porybattle_rom/driver.js");
const { installMoveTrace, ADDR_CURRENT_MOVE } = require("../lib/move_trace.js");

let total = 0, bien = 0;
const ok = (n, c, e) => { total++; if (c) bien++; console.log(`${c ? "PASA " : "FALLA"}  ${n}${!c && e ? "\n        " + e : ""}`); };
const ROM = process.env.TRE_ROM;
if (!ROM) { console.error("Falta TRE_ROM"); process.exit(2); }

(async () => {
  const b = await RomBattle.create(ROM);
  global.Date = RD;
  const e = b.e;
  const sid = (n) => e.find("species", n).id;
  const mid = (n) => e.find("moves", n).id;
  const set = (sp, moves, seed) => ({
    species: sid(sp), level: 50, item: 0, moves: [...moves.map(mid), 0, 0, 0, 0].slice(0, 4),
    abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null,
    ppBonuses: 0, seed, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 },
    evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 },
  });
  installMoveTrace(b);
  b.start([set("Mew", ["Psíquico"], 1)], [set("Machamp", ["Terremoto"], 100)], "normal", 0);
  const r = b.apply({ kind: "move", slot: 0 });
  const names = (r.moveTrace || []).map((x) => x.name);
  console.log("   moveTrace:", JSON.stringify(r.moveTrace));
  ok("moveTrace no vacío", (r.moveTrace || []).length >= 1, JSON.stringify(r.moveTrace));
  ok("aparece Psíquico en traza", names.includes("Psíquico"), names.join(","));
  ok("aparece Terremoto (rival) en traza", names.includes("Terremoto"), names.join(","));
  ok("ADDR documentada", ADDR_CURRENT_MOVE === 0x02000556);
  console.log(`\n${bien}/${total} OK`);
  process.exit(bien === total ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
