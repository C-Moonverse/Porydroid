// Utilidades de RAM del GBA a través de host_read32 (solo lectura). EWRAM 0x02000000-0x0203FFFF, IWRAM 0x03000000-0x03007FFF.
const { savePng } = require("./png.js");
const dump = (b, addr, len) => { const out = Buffer.alloc(len); for (let i = 0; i < len; i++) out[i] = b.r8(addr + i); return out; };
// busca una secuencia de bytes; devuelve direcciones
function find(b, bytes, start = 0x02000000, end = 0x02040000) {
  const buf = dump(b, start, end - start), pat = Buffer.from(bytes), hits = []; let i = -1;
  while ((i = buf.indexOf(pat, i + 1)) >= 0) hits.push(start + i);
  return hits;
}
// compara dos volcados: lista de {addr, a, b}
const diff = (a, b2, base) => { const out = []; for (let i = 0; i < a.length; i++) if (a[i] !== b2[i]) out.push({ addr: base + i, a: a[i], b: b2[i] }); return out; };
// captura de pantalla. OJO: avanza 1 frame (renderiza); úsala solo para explorar, no en pruebas de replay.
function screenshot(b, path, scale = 3) { b.frozen(() => b.e.run(1, true)); b.frames += 1; savePng(path, Buffer.from(b.e.framebuffer()), 240, 160, scale); }
module.exports = { dump, find, diff, screenshot };
