// Uso: node run.js stats out.json   |   node run.js dmg out.json inicio fin muestras
const fs=require("fs");
const base="/home/claude/sim/simulador-tre/";
const rawFactory=require(base+"app/tre_core.js");
const wasmBinary=fs.readFileSync(base+"app/tre_core.wasm");
const factory=()=>rawFactory({wasmBinary});
const TRE=require(base+"app/bridge.js");
const [,,mode,outPath,a0,a1,nS]=process.argv;
const cases=JSON.parse(fs.readFileSync("/home/claude/b1/cases.json"));
(async()=>{
 const rom=fs.readFileSync("/home/claude/rom.gba");
 const e=await TRE.Engine.create(factory,rom);
 const r32=x=>e.M._host_read32(x)>>>0;
 const r16=x=>{const v=r32(x&~3);return (x&2)?(v>>>16):(v&0xFFFF)};
 const r8=x=>(r32(x&~3)>>>(8*(x&3)))&0xFF;
 const sid=(t,n)=>{const r=e.find(t,n); if(!r) throw new Error(t+" no encontrado: "+n); return r.id};
 const mk=(c)=>({species:sid("species",c.species),level:c.level,item:0,moves:[...c.moves.map(n=>sid("moves",n)),0,0,0].slice(0,4),
   abilitySlot:0,nature:c.nature,shiny:false,gender:"",nickname:"",friendship:null,ppBonuses:0,seed:c.seed||0,ivs:c.ivs,evs:c.evs});
 const party=(b)=>({level:r8(b+0x54),hp:r16(b+0x56),maxhp:r16(b+0x58),atk:r16(b+0x5A),def:r16(b+0x5C),spe:r16(b+0x5E),spa:r16(b+0x60),spd:r16(b+0x62)});
 const out=[];
 if(mode==="stats"){
  const L=cases.stats;
  for(let i=0;i<L.length;i+=2){
    const p=L[i], q=L[i+1]||L[i];
    e.start([mk(p)],[mk({...q,seed:100})],"facil",false);
    out.push({case:p,ram:party(0x020395C8)});
    if(L[i+1]) out.push({case:q,ram:party(0x02039370)});
  }
 } else {
  const BM=0x0200055C, S=parseInt(nS||"6");
  for(let i=parseInt(a0);i<Math.min(parseInt(a1),cases.dmg.length);i++){
    const c=cases.dmg[i];
    for(let s=0;s<S;s++){
      const A=mk({...c.att,moves:[c.move]}), D=mk({...c.dfn,moves:["Salpicadura"],seed:100});
      e.start([A],[D],"facil",false);
      const step=(k,n)=>{e.setKeys(k);e.run(n,false)};
      step(0,300+s*17+(i%7)*3); step(1<<TRE.KEYS.A,4); step(0,700);
      const bm=k=>({sp:r16(BM+0x68*k),atk:r16(BM+0x68*k+2),def:r16(BM+0x68*k+4),spe:r16(BM+0x68*k+6),spa:r16(BM+0x68*k+8),spd:r16(BM+0x68*k+10),
        ability:r16(BM+0x68*k+0x20),t1:r8(BM+0x68*k+0x22),t2:r8(BM+0x68*k+0x23),hp:r16(BM+0x68*k+0x2A),level:r8(BM+0x68*k+0x2C),maxhp:r16(BM+0x68*k+0x2E)});
      const b0=bm(0), d0=bm(1); let d1=d0.hp, n=0;
      while(n<70){ step(1<<TRE.KEYS.A,4); step(0,26); n++; d1=bm(1).hp; if(d1<d0.hp||e.outcome()) break; }
      out.push({idx:i,sample:s,tag:c.tag,move:c.move,att:b0,dfn:d0,hp_after:d1,dmg:d0.hp-d1,outcome:e.outcome(),pasos:n});
    }
  }
 }
 fs.writeFileSync(outPath,JSON.stringify(out));
 console.log("escrito",outPath,out.length);
})().catch(x=>{console.error("ERROR",x.message);process.exit(1)});
