process.env.TRE_SIM="./kit/simulador-tre/";
const {RomBattle}=require("./kit/porybattle_rom/driver.js");
const {attachTextLog}=require("./entregas/E1_texto/battle_text.js");
(async()=>{
 const b=await RomBattle.create("./rom/PkmnTeamRocket.gba"); const e=b.e;
 const sid=n=>e.find("species",n).id, mid=n=>e.find("moves",n).id;
 const set=(sp,m,seed)=>({species:sid(sp),level:100,item:0,moves:[...m.map(mid),0,0,0].slice(0,4),abilitySlot:0,nature:0,shiny:false,gender:"",nickname:"",friendship:null,ppBonuses:0,seed,ivs:{hp:31,atk:31,def:31,spe:31,spa:31,spd:31},evs:{hp:0,atk:0,def:0,spe:0,spa:0,spd:0}});
 attachTextLog(b);
 b.start([set("Metagross",["Puño Bala"],1),set("Tyranitar",["Triturar"],2),set("Mew",["Psíquico"],3)],[set("Salamence",["Garra Dragón"],100),set("Scizor",["Puño Bala"],101),set("Gengar",["Bola Sombra"],102)],"normal",0,true);
 console.log("INTRO:",b.messages.map(m=>m.text).join(" | "));
 for(let t=0;t<2;t++){ b.apply({kind:"move",slot:0,target:1}); const r=b.apply({kind:"move",slot:0,target:1}); console.log(`TURNO ${t+1} (resolved=${r.resolved}):`); b.messages.forEach(m=>console.log("   ",m.frame,m.text)); }
})().catch(x=>console.log("ERROR",String(x.stack||x).slice(0,400)));
