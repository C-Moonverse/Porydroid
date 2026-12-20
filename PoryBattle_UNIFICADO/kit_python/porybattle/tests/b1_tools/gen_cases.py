import sys, json, random, math
sys.path.insert(0,'/home/claude/kit/porybattle')
import _bootstrap
from core import tre_store as S, set_contract as SC, type_chart as TC
import porybattle_engine as E
rng=random.Random(20261210)
SPECIES="Garchomp Charizard Blastoise Venusaur Pikachu Gengar Alakazam Machamp Gyarados Dragonite Tyranitar Metagross Snorlax Lucario Salamence Scizor Blissey Skarmory Gardevoir Jolteon".split()
NAT={ 'Hardy':0,'Adamant':3,'Jolly':13,'Modest':15,'Timid':10,'Bold':5 }
CFG={
 'A_neutro_iv31_ev0':dict(nature=0,ivs=dict(hp=31,atk=31,def_=31,spe=31,spa=31,spd=31),evs=dict(hp=0,atk=0,def_=0,spe=0,spa=0,spd=0)),
 'B_jolly_252atk252spe':dict(nature=13,ivs=dict(hp=31,atk=31,def_=31,spe=31,spa=31,spd=31),evs=dict(hp=4,atk=252,def_=0,spe=252,spa=0,spd=0)),
 'C_modest_iv_mixtos':dict(nature=15,ivs=dict(hp=0,atk=17,def_=25,spe=5,spa=31,spd=12),evs=dict(hp=100,atk=80,def_=60,spe=40,spa=20,spd=10)),
}
def fix(d): return {('def' if k=='def_' else k):v for k,v in d.items()}
stats=[]
for sp in SPECIES:
    for lv in (50,100):
        for name,c in CFG.items():
            stats.append(dict(species=sp,level=lv,cfg=name,nature=c['nature'],ivs=fix(c['ivs']),evs=fix(c['evs']),moves=['Salpicadura']))
# ---- pool de movimientos (precisión 100, daño fijo, un solo golpe)
POOL=["Terremoto","Garra Dragón","Triturar","Puño Trueno","Golpe Cuerpo","Puño Bala","Placaje","Cuchillada","Ataque Rápido","Doble Filo","Puño Fuego","Puño Hielo",
      "Lanzallamas","Surf","Rayo","Psíquico","Bola Sombra","Rayo Hielo","Bomba Lodo","Energibola","Pulso Dragón","Pulso Umbrío","Onda Certera"]
pool=[]
for n in POOL:
    m=S.move(n)
    if m and m['category'] in('physical','special') and m['power'] and (m['accuracy'] or 0)==100: pool.append(n)
print("pool:",len(pool),pool)
def build(sp,lv,nat,evs,ivs=None):
    card=S.form_card(sp); nature=next(x for x in SC._natures() if x['id']==nat)
    ivs=ivs or dict(hp=31,atk=31,**{'def':31},spe=31,spa=31,spd=31)
    st=E.calc_stats(card['base_stats'],lv,ivs,evs,nature)
    types=[E._type_key(t) for t in card['types'] if E._type_key(t)]
    return E.Combatant(name=sp,level=lv,types=types,stats=st,moves=[])
def maxdmg(a,d,mv):
    E.RANDOM_AVG=1.0; v=E.expected_damage(a,d,S.move(mv)); E.RANDOM_AVG=0.925; return v
EV0=dict(hp=0,atk=0,**{'def':0},spe=0,spa=0,spd=0)
def evs(**k): d=dict(EV0); d.update(k); return d
IVF=dict(hp=31,atk=31,**{'def':31},spe=31,spa=31,spd=31)
dmg=[]; tries=0
while len(dmg)<47 and tries<5000:
    tries+=1
    a,d=rng.sample(SPECIES,2); mv=rng.choice(pool); m=S.move(mv)
    al=rng.choice((50,100)); dl=rng.choice((50,100,100))
    big=rng.random()<.5
    anat=(3 if m['category']=='physical' else 15) if big else 0
    aev=evs(atk=252) if (big and m['category']=='physical') else evs(spa=252) if big else dict(EV0)
    dev=evs(hp=252,**{'def':128,'spd':128}) if rng.random()<.5 else dict(EV0)
    A=build(a,al,anat,aev); D=build(d,dl,0,dev)
    mx=maxdmg(A,D,mv)
    if mx==0: continue
    if mx*1.5>0.85*D.stats['hp']: continue
    dmg.append(dict(att=dict(species=a,level=al,nature=anat,ivs=IVF,evs=aev),dfn=dict(species=d,level=dl,nature=0,ivs=IVF,evs=dev),move=mv,tag='normal'))
# inmunidades deliberadas
for a,d,mv in [("Garchomp","Skarmory","Terremoto"),("Jolteon","Garchomp","Rayo"),("Machamp","Gengar","Puño Bala")]:
    dmg.append(dict(att=dict(species=a,level=50,nature=0,ivs=IVF,evs=dict(EV0)),dfn=dict(species=d,level=100,nature=0,ivs=IVF,evs=dict(EV0)),move=mv,tag='inmune'))
# movimientos donde el store y la ROM discrepan
for a,d,mv in [("Charizard","Snorlax","Anillo Ígneo"),("Blastoise","Snorlax","Hidrocañón"),("Venusaur","Snorlax","Planta Feroz")]:
    dmg.append(dict(att=dict(species=a,level=50,nature=0,ivs=IVF,evs=dict(EV0)),dfn=dict(species=d,level=100,nature=0,ivs=IVF,evs=dict(EV0)),move=mv,tag='store_vs_rom'))
print("pares de daño:",len(dmg))
json.dump(dict(stats=stats,dmg=dmg),open('/home/claude/b1/cases.json','w'),ensure_ascii=False,indent=1)
