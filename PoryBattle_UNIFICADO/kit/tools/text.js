// Codificación de texto de Pokémon (charmap_es.txt del simulador). Terminador 0xFF.
const fs = require("fs"), path = require("path");
function load(file = path.join(__dirname, "../simulador-tre/tools/charmap_es.txt")) {
  const enc = new Map(), dec = new Map();
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    const m = line.match(/^'(.*)'\s*=\s*([0-9A-Fa-f]{2})\s*$/); if (!m) continue;
    const code = parseInt(m[2], 16);   // el archivo trae primero la tabla española y luego la japonesa: gana la primera aparición
    if (!enc.has(m[1])) enc.set(m[1], code);
    if (!dec.has(code)) dec.set(code, m[1]);
  }
  return { enc, dec };
}
const cm = load();
const encode = s => Buffer.from([...s].map(c => { if (!cm.enc.has(c)) throw new Error("carácter fuera del charmap: " + c); return cm.enc.get(c); }));
const decode = buf => { let s = ""; for (const x of buf) { if (x === 0xFF) break; s += cm.dec.has(x) ? cm.dec.get(x) : `{${x.toString(16)}}`; } return s; };
module.exports = { encode, decode };
