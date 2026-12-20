import sys, json, math, collections
sys.path.insert(0,'/home/claude/kit/porybattle')
import _bootstrap
from core import tre_store as S, set_contract as SC, type_chart as TC
import porybattle_engine as E
FX='/home/claude/kit/porybattle/tests/fixtures/'
# ================= STATS =================
st=json.load(open('/home/claude/b1/stats_out.json'))
nat={x['id']:x for x in SC._natures()}
rows=[];bad=[]
for r in st:
    c=r['case']; card=S.form_card(c['species'])
    exp=E.calc_stats(card['base_stats'],c['level'],c['ivs'],c['evs'],nat[c['nature']])
    ram={k:r['ram'][k] for k in('hp','atk','def','spa','spd','spe')}
    d={k:ram[k]-exp[k] for k in exp}
    rows.append(dict(especie=c['species'],nivel=c['level'],cfg=c['cfg'],naturaleza=c['nature'],ivs=c['ivs'],evs=c['evs'],ram=ram,dif=d))
    if any(d.values()): bad.append(rows[-1])
print("STATS: casos",len(rows),"con diferencia",len(bad))
for b in bad[:10]: print(b['especie'],b['nivel'],b['cfg'],'motor',b['motor'],'ram',b['ram'])
json.dump(dict(casos=len(rows),con_diferencia=len(bad),detalle=rows,nota='ram = stats leídos de gPlayerParty/gEnemyParty tras iniciar el combate; los escribe el bridge del simulador, no CalculateMonStats de la ROM'),open(FX+'b1_stats_motor_vs_ram.json','w'),ensure_ascii=False,indent=1)
# ================= DAÑO =================
samples=[]
for f in ('dmg_0','dmg_1','dmg_2'): samples+=json.load(open(f'/home/claude/b1/{f}.json'))
SENS={22:'Intimidar',26:'Levitación',25:'Superguarda',47:'Sebo',37:'Potencia',74:'Potencia Pura',18:'Absorbe Fuego',11:'Absorbe Agua',10:'Absorbe Elec',
 5:'Robustez',101:'Experto',91:'Adaptable',55:'Entusiasmo',62:'Agallas',136:'Multiescamas',111:'Filtro',116:'Roca Sólida',110:'Cromolente',125:'Poder Bruto',
 85:'Ignífugo',87:'Piel Seca',218:'Pelaje Mullido',181:'Garra Dura',89:'Puño Férreo',120:'Audaz',79:'Rivalidad',97:'Francotirador',105:'Suerte',
 8:'Velo Arena',81:'Manto Níveo',24:'Piel Tosca',9:'Electricidad Estática',16:'Colorista',98:'Pies Rápidos?'}
def tkey(t): return E._type_key(t)
def eng_range(att,dfn,mv):
    A=E.Combatant(name='a',level=att['level'],types=[],stats=dict(hp=att['maxhp'],atk=att['atk'],**{'def':att['def']},spa=att['spa'],spd=att['spd'],spe=att['spe']),moves=[])
    return A
def types_of(sp): return [tkey(t) for t in S.form_card(sp)['types'] if tkey(t)]
cases=json.load(open('/home/claude/b1/cases.json'))['dmg']
def modern_set(L,P,A,D,stab,effs,crit=False):
    base=math.floor(math.floor(math.floor(2*L/5+2)*P*A/D)/50)+2
    if crit: base=math.floor(base*1.5)
    out=set()
    for r in range(85,101):
        v=math.floor(base*r/100)
        if stab: v=math.floor(v*1.5)
        for e in effs: v=math.floor(v*e)
        out.add(max(1,v) if all(e>0 for e in effs) else 0)
    return out
res=[];per=collections.OrderedDict()
for s in samples:
    c=cases[s['idx']]; mv=S.move(c['move']); a,d=s['att'],s['dfn']
    special=mv['category']=='special'
    A=a['spa'] if special else a['atk']; D=d['spd'] if special else d['def']
    mtype=TC.normalize_type(E.TYPE_EN.get(mv['type'],mv['type']))
    effs=[TC.effectiveness(mtype,t) for t in types_of(c['dfn']['species'])]
    eff=1.0
    for e in effs: eff*=e
    stab=mtype in types_of(c['att']['species'])
    P=mv['power']
    base=math.floor(math.floor((2*a['level']/5+2)*P*A/max(1,D))/50)+2
    lo=base*(1.5 if stab else 1)*eff*0.85; hi=base*(1.5 if stab else 1)*eff*1.0
    obs=s['dmg']
    if eff==0: cls='inmune_ok' if obs==0 else 'inmune_FALLA'
    else:
        if lo-1<=obs<=hi+1: cls='motor_ok'
        elif 1.5*lo-1<=obs<=1.5*hi+1: cls='motor_ok_si_critico'
        else: cls='motor_fuera'
    mod=modern_set(a['level'],P,A,D,stab,effs); modc=modern_set(a['level'],P,A,D,stab,effs,True)
    mcls='mod_ok' if obs in mod else ('mod_ok_si_critico' if obs in modc else 'mod_fuera')
    sens=sorted({SENS[x] for x in (a['ability'],d['ability']) if x in SENS})
    res.append(dict(idx=s['idx'],muestra=s['sample'],tag=s['tag'],mov=c['move'],att=c['att']['species'],dfn=c['dfn']['species'],nivel_att=a['level'],nivel_dfn=d['level'],
        stats_att=A,stats_dfn=D,potencia=P,stab=stab,efectividad=eff,observado=obs,motor_min=round(lo,1),motor_max=round(hi,1),clase_motor=cls,clase_moderna=mcls,
        habilidades=[a['ability'],d['ability']],hab_sensibles=sens,ko=d['hp']-obs<=0,pasos=s['pasos']))
cnt=collections.Counter(r['clase_motor'] for r in res); print("MOTOR (rango 85–100% con ±1 HP):",dict(cnt))
print("FÓRMULA MODERNA (hipótesis, Gen5+ con redondeos):",dict(collections.Counter(r['clase_moderna'] for r in res)))
# por par
byp=collections.defaultdict(list)
for r in res: byp[r['idx']].append(r)
fuera=[];sens=[]
for i,L in byp.items():
    cl=collections.Counter(x['clase_motor'] for x in L)
    sample=L[0]
    obs=sorted(x['observado'] for x in L)
    line=f"{i:2d} {sample['att'][:9]:9s}->{sample['dfn'][:9]:9s} {sample['mov'][:13]:13s} obs {obs} motor [{sample['motor_min']},{sample['motor_max']}] {dict(cl)} hab:{sample['hab_sensibles']}"
    if 'motor_fuera' in cl or 'inmune_FALLA' in cl: fuera.append(line)
    if sample['hab_sensibles']: sens.append(i)
print("\nPares con muestras fuera del motor:",len(fuera))
for l in fuera: print(l)
print("\nPares con habilidad potencialmente relevante:",len(sens))
json.dump(dict(muestras=len(res),pares=len(byp),clase_motor=dict(cnt),clase_moderna=dict(collections.Counter(r['clase_moderna'] for r in res)),
  tolerancia='motor_ok si observado ∈ [min-1, max+1] con min=base·STAB·efect·0.85 y max=base·STAB·efect·1.0, usando los stats exactos leídos de la RAM',
  detalle=res),open(FX+'b1_dano_rom_vs_motor.json','w'),ensure_ascii=False,indent=1)
