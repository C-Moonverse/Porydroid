#!/usr/bin/env node
"use strict";
// Servidor de PoryBattle-ROM: un proceso por combate, protocolo JSON-lines por stdin/stdout.
// Uso: node server.js [--fake] [--driver <ruta/driver.js>]
// Transporte aislado en esta capa: para WebSocket basta otro adaptador que llame a handler.handle(obj).
const path = require("path");
const readline = require("readline");
const { createHandler } = require("./protocolo.js");

const args = process.argv.slice(2);
const fake = args.includes("--fake");
const di = args.indexOf("--driver");
const driverPath = path.resolve(di >= 0 ? args[di + 1] : (process.env.PORYBATTLE_DRIVER || path.join(__dirname, "../../kit/porybattle_rom/driver.js")));

// stdout es SOLO del protocolo: cualquier otra salida (el WASM imprime por stdout) se desvía a stderr.
const rawWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, enc, cb) => process.stderr.write(chunk, enc, cb);
console.log = (...a) => process.stderr.write(a.join(" ") + "\n");

const h = createHandler({ fake, driverPath, rawWrite });
const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
let chain = Promise.resolve();
rl.on("line", line => {
  if (!line.trim()) return;
  chain = chain.then(async () => {
    let req, res;
    try { req = JSON.parse(line); } catch (e) { res = { id: null, ok: false, error: { type: "ProtocolError", message: "línea no es JSON: " + e.message } }; }
    if (!res) res = await h.handle(req);
    await new Promise(r => rawWrite(JSON.stringify(res) + "\n", r));
    if (h.isClosed()) process.exit(0);
  }).catch(e => { process.stderr.write("fallo interno del servidor: " + (e && e.stack || e) + "\n"); process.exit(1); });
});
rl.on("close", () => chain.then(() => process.exit(0)));   // el cliente cerró stdin o murió: no quedan procesos huérfanos
process.on("uncaughtException", e => { process.stderr.write("excepción no capturada: " + (e && e.stack || e) + "\n"); process.exit(1); });
