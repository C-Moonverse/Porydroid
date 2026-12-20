#!/usr/bin/env node
"use strict";
// Busca ids en los catálogos de la ROM para rellenar las listas de formatos.json.
//   TRE_ROM=/ruta/PkmnTeamRocket.gba TRE_SIM=/ruta/kit/simulador-tre/ node buscar.js <especie|habilidad|objeto|movimiento> <texto>
// Ejemplo: node buscar.js especie crobat
const fs = require("fs");
const TIPO = { especie: "species", habilidad: "abilities", objeto: "items", movimiento: "moves" };
const [kindEs, ...resto] = process.argv.slice(2), texto = resto.join(" ").trim();
if (!TIPO[kindEs] || !texto || !process.env.TRE_ROM || !process.env.TRE_SIM) {
  console.error("Uso: TRE_ROM=... TRE_SIM=... node buscar.js <especie|habilidad|objeto|movimiento> <texto>"); process.exit(2);
}
const SIM = process.env.TRE_SIM.replace(/\/?$/, "/");
const raw = require(SIM + "app/tre_core.js"), TRE = require(SIM + "app/bridge.js");
const norm = s => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
(async () => {
  const e = await TRE.Engine.create(() => raw({ wasmBinary: fs.readFileSync(SIM + "app/tre_core.wasm") }), fs.readFileSync(process.env.TRE_ROM));
  const hallados = [...e.byId[TIPO[kindEs]].values()].filter(x => x.name && norm(x.name).includes(norm(texto)));
  const nombres = {};
  for (const x of e.byId[TIPO[kindEs]].values()) if (x.name) nombres[norm(x.name).replace(/\s+/g, " ").trim()] = (nombres[norm(x.name).replace(/\s+/g, " ").trim()] || 0) + 1;
  for (const x of hallados) {
    let extra = "";
    if (TIPO[kindEs] === "species") extra = `BST ${x.bs.reduce((a, b) => a + b, 0)}${x.mega ? ", mega" : ""}, habilidades: ${x.abilities.filter(Boolean).map(a => e.byId.abilities.get(a).name).join("/")}`;
    if (TIPO[kindEs] === "moves") extra = `poder ${x.pow}, precisión ${x.acc}, PP ${x.pp}`;
    const repetido = nombres[norm(x.name).replace(/\s+/g, " ").trim()] > 1 ? "  <- nombre repetido: usa el id" : "";
    console.log(`${String(x.id).padStart(5)}  ${x.name}${extra ? "  (" + extra + ")" : ""}${repetido}`);
  }
  console.log(`${hallados.length} resultado(s)`);
})();
