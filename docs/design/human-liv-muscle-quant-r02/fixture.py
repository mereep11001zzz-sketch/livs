"""Artificial design fixtures only. Not a biological or gameplay model."""
from pathlib import Path
import csv, json, math
P=Path(__file__).parent
rows=list(csv.DictReader((P/'ward-table3.csv').open()))
def pcsa(mass_g,lf_cm,angle): return mass_g*math.cos(math.radians(angle))/(1.056*lf_cm)
def length(q,r): return math.hypot(r*math.cos(q),.15-r*math.sin(q))
def arm(q,r): return .15*r*math.cos(q)/length(q,r)
def fd(q,r):
    e=1e-6
    return -(length(q+e,r)-length(q-e,r))/(2*e)
def active_len(x): return math.exp(-((x-1)/.40)**2)
def force(area,a,rel,f): return 25*area*a*active_len(rel)*(1-f) # arbitrary N/cm2
def tension(lt,slack,k): return k*max(0,lt-slack)
def solve(L,a,pc,slack,k=10000,lf0=.10):
    # static and zero pennation synthetic series elastic actuator; not a calibrated Hill model
    def muscle(l): return force(pc,a,l/lf0,0)+3000*max(0,l-lf0)
    def f(l): return tension(L-l,slack,k)-muscle(l)
    lo,hi=.001,L-slack
    if hi<=lo or f(lo)*f(hi)>0: return None
    for _ in range(70):
        mid=(lo+hi)/2
        if f(mid)>0: lo=mid
        else: hi=mid
    lm=(lo+hi)/2; lt=L-lm
    return lm,lt,tension(lt,slack,k),muscle(lm)
def fatigue(f,a,dt):
    # arbitrary rate parameters; exact scalar integration avoids timestep mismatch
    k=.06*a+.025*(1-a)
    equilibrium=.06*a/k
    return equilibrium+(f-equilibrium)*math.exp(-k*dt)
def demand(q,lever,kg): return kg*9.81*lever*math.cos(q)
checks=[]
def check(k,result,description):
    checks.append({'id':k,'pass':bool(result),'description':description})
    if not result: raise AssertionError(k)
check('MT01',len(rows)==28 and len({x['muscle'] for x in rows})==28,'28 unique Table 3 entries, split heads')
check('MT02',all(float(x['pcsa_cm2'])>0 and float(x['lf_cm'])>0 and 16<=int(x['n'])<=21 for x in rows),'positive dimensions and sample counts')
check('MT03',len({x['mu'] for x in rows})==16,'16 existing group IDs; no group counted as a new muscle')
check('MT04',next(float(x['pcsa_cm2']) for x in rows if x['muscle']=='Iliacus')==9.9,'visual table check vs OCR misread')
check('MT05',next(float(x['pcsa_cm2']) for x in rows if x['muscle']=='Gluteus maximus')==33.4,'visual table check vs OCR misread')
check('MT06',pcsa(200,5,0)==2*pcsa(200,10,0),'same synthetic mass with different fiber length')
check('MT07',abs(pcsa(200,5,60)/pcsa(200,5,0)-.5)<1e-12,'pennation projected once')
qvals=[math.radians(q) for q in range(0,81,5)]
check('MT08',max(abs(arm(q,.04)-fd(q,.04)) for q in qvals)<1e-8,'torque arm from negative path derivative equals geometric arm')
check('MT09',all(arm(q,.04)>0 for q in qvals),'path shortens with positive joint rotation')
check('MT10',abs(arm(0,.04)*100-100*.04*.15/math.hypot(.04,.15))<1e-10,'N times m gives Nm')
check('MT11',force(10,0,1,0)==0 and force(10,1,1,1)==0,'zero activation or full artificial fatigue gives zero active force')
check('MT12',force(10,1,1,0)>force(10,1,1.25,0),'active force-length peak (synthetic)')
check('MT13',tension(.10,.11,10000)==0 and abs(tension(.12,.11,10000)-100)<1e-9,'slack tendon carries no tension')
s=solve(.215,.6,12,.10)
check('MT14',s is not None and abs(s[2]-s[3])<1e-7 and abs(s[0]+s[1]-.215)<1e-12,'series length and static force equilibrium')
check('MT15',solve(.095,.6,12,.10) is None,'no feasible solution is not silently accepted')
f=fatigue(0,.8,20); g=fatigue(f,0,20)
check('MT16',0<g<f<1,'fatigue and rest have distinct state transitions')
check('MT17',abs(fatigue(0,.8,20)-fatigue(fatigue(0,.8,10),.8,10))<1e-12,'synthetic exact timestep consistency')
check('MT18',demand(0,.35,3)>demand(0,.25,3),'same object, individual leverage different')
def required(q,r,lever,pc,f=0):
    l=length(q,r); rel=1+(l-length(0,r))/.10
    mx=arm(q,r)*force(pc,1,rel,f)
    return demand(q,lever,3)/mx if mx>0 else float('inf')
check('MT19',required(0,.04,.35,12)>required(0,.04,.25,12),'longer external lever needs higher activation')
check('MT20',required(0,.04,.35,12,.5)>1 and required(0,.04,.25,12)<1,'fatigued infeasibility vs feasible contrast')
L=lambda a,b:.23-.03*a+.02*b
d1=-(L(.1+1e-6,.2)-L(.1-1e-6,.2))/2e-6
d2=-(L(.1,.2+1e-6)-L(.1,.2-1e-6))/2e-6
check('MT21',abs(d1-.03)<1e-9 and abs(d2+.02)<1e-9,'one biarticular path contributes signed torques at two joints')
out={'status':'artificial math tests, no real model or game','count':len(checks),'passed':sum(x['pass'] for x in checks),'checks':checks,'derived_ward_rows':[{**r,'pcsa_from_group_means_cm2':round(pcsa(float(r['mass_g']),float(r['lf_cm']),float(r['pennation_deg'])),3)} for r in rows],'elastic_fixture':s,'fatigue_after_20_s':f,'after_20_s_rest':g}
(P/'fixture-result.json').write_text(json.dumps(out,indent=2)+'\n')
with (P/'load-contrast.csv').open('w') as fp:
    w=csv.writer(fp);w.writerow(['case','angle_deg','muscle_arm_m','required_torque_Nm','available_torque_Nm','required_activation','feasible'])
    for name,r,lever,pc,fat in [('short lever',.04,.25,12,0),('long lever',.04,.35,12,0),('long lever stronger',.04,.35,18,0),('long lever fatigued',.04,.35,12,.5)]:
        for q in qvals:
            req=required(q,r,lever,pc,fat)
            mx=arm(q,r)*force(pc,1,1+(length(q,r)-length(0,r))/.10,fat)
            w.writerow([name,round(math.degrees(q)),arm(q,r),demand(q,lever,3),mx,req,req<=1])
print(f"{out['passed']}/{out['count']} synthetic checks")
