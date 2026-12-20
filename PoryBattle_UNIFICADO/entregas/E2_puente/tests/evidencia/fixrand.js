// Variante B: congela además Math.random (determinista) 
let s=12345; Math.random=()=>{ s=(s*1103515245+12345)&0x7fffffff; return s/0x7fffffff; };
