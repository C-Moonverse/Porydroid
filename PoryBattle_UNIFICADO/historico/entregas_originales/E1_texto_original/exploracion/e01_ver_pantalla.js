// E01: ¿Qué texto muestra el juego tras elegir un movimiento? Capturas cada 24 frames desde que se confirma el movimiento.
const L = require("./lib.js");
(async () => {
  const b = await L.RomBattle.create(process.env.TRE_ROM), { set } = L.sets(b.e);
  b.start([set("Mew", 50, ["Psíquico"], 1)], [set("Blissey", 50, ["Salpicadura"], 100)], "normal", 0);
  L.shot(b, "../capturas/e01_menu.png");
  L.chooseMove(b, 0);
  for (let i = 0; i < 10; i++) { b.step(0, 24); L.shot(b, `../capturas/e01_t${String(i).padStart(2, "0")}.png`); }
  console.log("frames:", b.frames, "fase:", b.phase());
})();
