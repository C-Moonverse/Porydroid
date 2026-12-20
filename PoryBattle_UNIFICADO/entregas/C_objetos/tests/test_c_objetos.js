"use strict";
// C2 + C3 (+ C1 humo). Requiere TRE_ROM y TRE_SIM.
const path = require("path");
const RD = Date, T = 1700000000000;
function freeze() {
  global.Date = class extends RD {
    constructor(...a) { if (a.length) super(...a); else super(T); }
    static now() { return T; }
  };
}
function unfreeze() { global.Date = RD; }

const { RomBattle, UnsupportedAction } = require("../../../kit/porybattle_rom/driver.js");
const { installBagPolicy, BAG_REASON } = require("../lib/bag_policy.js");
const { describeFastCapability, setFastMode, isFastEnabled } = require("../lib/fast_mode.js");
const { withHeldItem, DESIGN } = require("../lib/held_items.js");

let total = 0, bien = 0;
const ok = (n, c, e) => { total++; if (c) bien++; console.log(`${c ? "PASA " : "FALLA"}  ${n}${!c && e ? "\n        " + e : ""}`); };
const ROM = process.env.TRE_ROM;
if (!ROM) { console.error("Falta TRE_ROM"); process.exit(2); }

const DIFFS = ["facil", "normal", "dificil", "competitivo", "imposible"];

(async () => {
  freeze();
  const b = await RomBattle.create(ROM);
  unfreeze();
  const e = b.e;
  const sid = (n) => e.find("species", n).id;
  const mid = (n) => e.find("moves", n).id;
  const base = (sp, seed) => ({
    species: sid(sp), level: 100, item: 0, moves: [mid("Placaje"), mid("Salpicadura"), 0, 0],
    abilitySlot: 0, nature: 0, shiny: false, gender: "", nickname: "", friendship: null,
    ppBonuses: 0, seed, ivs: { hp: 31, atk: 31, def: 31, spe: 31, spa: 31, spd: 31 },
    evs: { hp: 0, atk: 0, def: 0, spe: 0, spa: 0, spd: 0 },
  });

  // --- C1 diseño y held item
  ok("C1: diseño declara equipado en set y sin write32", DESIGN.equipped_in_set && DESIGN.mid_battle_change_via_api === false);
  let leftoversId = 0;
  try { leftoversId = e.find("items", "Restos").id; } catch (_) {}
  ok("C1: Restos existe en catálogo", leftoversId > 0, String(leftoversId));
  const withItem = withHeldItem(base("Mew", 1), leftoversId, e);
  ok("C1: withHeldItem asigna item", withItem.item === leftoversId);
  const v = e.validate([withItem], "normal");
  ok("C1: validate acepta set con Restos", v === null, String(v));

  // --- C2 mochila en 5 dificultades
  for (const d of DIFFS) {
    installBagPolicy(b);
    b.start([base("Mew", 1)], [base("Magikarp", 100)], d, 0);
    const f0 = b.frames;
    let threw = false, reason = "";
    try { b.apply({ kind: "item", name: "Poción" }); } catch (err) {
      threw = err instanceof UnsupportedAction || err.name === "UnsupportedAction";
      reason = err.message || "";
    }
    ok(`C2: ${d} rechaza item (UnsupportedAction)`, threw, reason);
    ok(`C2: ${d} no avanza frames al rechazar`, b.frames === f0, `frames ${f0}->${b.frames}`);
    ok(`C2: ${d} motivo unificado (mochila bloqueada…)`, /mochila bloqueada en todas/i.test(reason), reason);
    const unsup = b.unsupportedActions();
    ok(`C2: ${d} unsupportedActions incluye item`, unsup.some((a) => a.kind === "item"));
    if (b._bagPolicy) b._bagPolicy.detach();
  }

  // Sin policy: el driver también rechaza (regresión)
  b.start([base("Mew", 1)], [base("Magikarp", 100)], "normal", 0);
  const f1 = b.frames;
  let raw = false;
  try { b.apply({ kind: "item" }); } catch (err) { raw = err.name === "UnsupportedAction"; }
  ok("C2: driver base también lanza UnsupportedAction en item", raw && b.frames === f1);

  // --- C3 fast stub
  const cap = describeFastCapability(b.e);
  console.log("   fast capability:", JSON.stringify(cap));
  ok("C3: describeFastCapability reporta available=false en WASM actual", cap.available === false);
  const rFast = setFastMode(b, true);
  ok("C3: setFastMode(true) no rompe y applied=false sin export", rFast.applied === false && rFast.ok === false);
  ok("C3: isFastEnabled lee opts.fast", isFastEnabled({ fast: true }) === true && isFastEnabled({ fast: false }) === false);

  // Timed combate corto con/sin marca fast (mismo trabajo; stub no acelera aún)
  function timedBattle(label) {
    const t0 = Date.now();
    b.start([base("Mew", 2)], [base("Magikarp", 101)], "normal", 0);
    b.apply({ kind: "move", slot: 0 });
    return Date.now() - t0;
  }
  const tNormal = timedBattle("normal");
  setFastMode(b, true);
  const tStub = timedBattle("fast-stub");
  console.log(`   tiempo combate corto: normal=${tNormal}ms fast_stub=${tStub}ms (stub no debe exigir mejora)`);
  ok("C3: combates timed completan", tNormal > 0 && tStub > 0);

  console.log(`\n${bien}/${total} OK`);
  process.exit(bien === total ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
