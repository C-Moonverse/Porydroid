"use strict";
/**
 * C1 — Objetos equipados en sets (no mochila).
 * El simulador YA acepta `item` en el spec de cada mon (bridge._writeSpecs offset +4).
 * No hay _host_write32: no se puede cambiar el objeto a mitad de combate vía API pública.
 */
const path = require("path");

function withHeldItem(set, itemIdOrName, engine) {
  const out = { ...set };
  if (typeof itemIdOrName === "number") {
    out.item = itemIdOrName;
  } else {
    out.item = engine.find("items", itemIdOrName).id;
  }
  return out;
}

/** Diseño mínimo documentado para el simulador. */
const DESIGN = {
  equipped_in_set: true,
  field: "item",
  written_at: "bridge._writeSpecs: DataView setUint16(o+4, m.item||0)",
  applied_at: "host_start / host_validate (WASM)",
  bag_in_battle: false,
  mid_battle_change_via_api: false,
  reason_no_mid_battle: "tre_core exporta _host_read32 pero NO _host_write32; cambiar objeto en RAM a mitad de combate no está expuesto",
  debug_owner_note: "En modo debug de la ROM los objetos eran cambiables; para replicarlo haría falta export de escritura RAM o menú de debug en el WASM (petición a coordinador / B)",
};

module.exports = { withHeldItem, DESIGN };
