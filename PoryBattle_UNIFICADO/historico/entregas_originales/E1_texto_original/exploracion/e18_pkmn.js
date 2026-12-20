// E18: ¿qué bytes se dibujan como el logo PK MN y cómo los decodifica el charmap?
const L = require("./lib.js"); const BT = require("../battle_text.js");
(async () => {
  const b = await L.crearReproducible(process.env.TRE_ROM), { set } = L.sets(b.e);
  const log = require("../battle_text.js").attachTextLog(b, { raw: true });
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Machamp", 50, ["Terremoto"], 100)], "normal", 0);
  const m = b.messages[0]; console.log("mensaje:", JSON.stringify(m.text)); console.log("bytes  :", m.raw.match(/../g).join(" "));
  const cm = L.text; console.log("decode 53 54 ->", JSON.stringify(cm.decode(Buffer.from([0x53, 0x54, 0xFF]))), "| encode('PK')?", (() => { try { return cm.encode("PK"); } catch (e) { return "no"; } })());
})();
