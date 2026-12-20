// Congela el reloj de pared: Date.now() y new Date() devuelven siempre 2026-01-01T00:00:00Z
const T = Date.UTC(2026,0,1), RD = Date;
class FD extends RD { constructor(...a){ if(a.length) super(...a); else super(T);} static now(){ return T; } }
global.Date = FD;
