// Solo exploración: congela el reloj de Node (Date.now / new Date() / performance.now) para ver si el emulador depende de la hora real.
const T0 = parseInt(process.env.T_FIJO || "1700000000000");
const RD = Date; let n = 0;
global.Date = class extends RD { constructor(...a) { if (a.length) super(...a); else super(T0); } static now() { return T0; } };
const P = performance; performance.now = () => 1000;
