from pathlib import Path
import csv,json,hashlib,math,os
import numpy as np
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r08/supply';P7=R/'parallel-r07/supply';G=R/'parallel-r03/supply';AC=R/'oss-acquisition-r01'
if os.environ.get('R09_OUTPUT'):D=Path(os.environ['R09_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text())
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for q in ('run.py','routing.py','annual.tsv','monthly.tsv','cell-runoff.tsv','FORCING-AUDIT.json','DIAGNOSTIC-COMPARISON.json','ROUTING-CHECKS.json'):
 p=P/q;assert H(p)==next(v['sha256'] for v in J(P/'TRACK-MANIFEST.json')['files'] if v['path']==q);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P/'source-lock.json'):
 p=R/x['path'];assert H(p)==x['sha256'];lock.append(x)
dump('source-lock.json',lock)
old=(P7/'run.py').read_text();exec(old[old.index('LF='):old.index('# Independent published numerical example')])
src=(P/'run.py').read_text();base=src[src.index('def sat_water'):src.index('# Source values')]
exec(base);original=coupled
# Exactly same physical flow law, integrated as half step on each side of surface processes:
# exposes first-order operator splitting error without retuning any soil constants or climate.
def baseflow_half(soil,Eg,dt):
 gt,liq=state(Eg,soil,CS);b=np.maximum(0,liq-60)*(1-np.exp(-.008*dt/SEC))
 e=b*(LF+CW*np.maximum(gt,0))
 return soil-b,Eg-e,b,e
candidate=base[base.index('def coupled'):].replace('def coupled','def symmetric',1)
candidate=candidate.replace('oldE=Es+Eg\n sf=','oldE=Es+Eg\n soil,Eg,b0,be0=baseflow_half(soil,Eg,dt/2)\n sf=',1)
needle='gt,liq=state(Eg,soil,CS);baseflow=np.maximum(0,liq-60)*(1-np.exp(-.008*dt/SEC));soil-=baseflow;be=baseflow*(LF+CW*np.maximum(gt,0));Eg-=be\n runoff=quick+baseflow'
replace='soil,Eg,b1,be1=baseflow_half(soil,Eg,dt/2);baseflow=b0+b1;be=be0+be1\n runoff=quick+baseflow'
assert needle in candidate;candidate=candidate.replace(needle,replace,1)
exec(candidate)
# Identical source and grid membership; no temperature changes.
c=np.load(G/'sources/BASE-monthly.npz');F=c['fields'].reshape(12,14,-1).astype(float);L=c['land'].ravel()
rows=T(P7/'cell-forcing.tsv');groups=list(dict.fromkeys(r['group'] for r in rows))
gids=[];idx=[];w=[];lat=[]
for name in groups:
 for r in rows:
  if r['group']==name and r['month']=='1':gids.append(name);idx.append(int(r['coarse_id']));w.append(int(r['fine_count']));lat.append(float(r['latitude_deg']))
idx=np.array(idx);w=np.array(w);lat=np.radians(lat);gids=np.array(gids)
air,pr,et,sn,so=[F[:,1,idx],F[:,4,idx]/L[idx],F[:,6,idx]/L[idx],F[:,7,idx]/L[idx],F[:,8,idx]/L[idx]]
area=4*math.pi*1250**2/(1500*3000)
# Original 10-year diagnostics alone preserve failed cell-state history, not just group sums.
cases=[('R08-3h',8,10,original),('symmetric-3h',8,10,symmetric),('symmetric-1.5h',16,2,symmetric),('symmetric-.75h',32,2,symmetric)]
monthly=[];annual=[];cellannual=[];cellfinal=[]
for label,nsub,years,fn in cases:
 st=(sn[0].copy(),CI*sn[0]*np.minimum(0,air[0]),so[0].copy(),ent(air[0],so[0],CS))
 for y in range(years):
  print(label,y+1,flush=True);ys,yes,ysoil,yeg=[x.copy() for x in st];yearstart=len(monthly);doy=0;yt={}
  for m,nd in enumerate(days):
   start=st[0]+st[2];E0=st[1]+st[3];tot={};maxw=maxe=maxroot=0.
   for day in range(nd):
    sw=.6*solar(lat,dec(doy+day+.5))
    for j in range(nsub):
     st,v=fn(st,air[m],pr[m]/nd/nsub,et[m]/nd/nsub,sw,.8*SIG*(air[m]+273.15)**4,SEC/nsub,.65)
     for k,x in v.items():tot[k]=tot.get(k,0.)+x
     maxw=max(maxw,float(abs(v['water_res']).max()));maxe=max(maxe,float(abs(v['energy_res']).max()));maxroot=max(maxroot,float(np.max(v['cold_res'])))
   doy+=nd
   for k in ('P','runoff','evap','sublimation','melt'):yt[k]=yt.get(k,0.)+tot[k]
   for g in groups:
    sel=gids==g;wt=w[sel]/w[sel].sum();agg=lambda x:float(x[sel]@wt)
    monthly.append(dict(case=label,year=y+1,month=m+1,group=g,runoff_mm=agg(tot['runoff']),runoff_m3=agg(tot['runoff'])*w[sel].sum()*area*1000,snow_mm=agg(st[0]),soil_mm=agg(st[2]),max_step_water_mm=maxw,max_step_energy_Jm2=maxe,max_cold_nonlinear_res_Jm2=maxroot,monthly_water_mm=agg(st[0]+st[2]-start-tot['P']+tot['evap']+tot['sublimation']+tot['runoff']),monthly_energy_Jm2=agg(st[1]+st[3]-E0-tot['energy']-tot['precip_energy']+tot['evap_energy']+tot['subenergy']+tot['runoff_energy']),actual_eligible_m3=0))
   if label=='symmetric-3h' and y==years-1:
    for k in range(len(idx)):cellfinal.append(dict(case=label,year=y+1,month=m+1,group=str(gids[k]),coarse_id=int(idx[k]),fine_count=int(w[k]),runoff_mm=float(tot['runoff'][k]),actual_eligible_m3=0))
  for g in groups:
   sel=gids==g;wt=w[sel]/w[sel].sum();ds=(st[0]-ys)[sel];dg=(st[2]-ysoil)[sel];de=(st[1]+st[3]-yes-yeg)[sel];delta=ds+dg
   annual.append(dict(case=label,year=y+1,group=g,annual_runoff_m3=sum(x['runoff_m3'] for x in monthly[yearstart:] if x['group']==g),snow_drift_mm=float(ds@wt),soil_drift_mm=float(dg@wt),max_cell_snow_drift_mm=float(abs(ds).max()),max_cell_soil_drift_mm=float(abs(dg).max()),max_cell_storage_drift_mm=float(abs(delta).max()),max_cell_enthalpy_drift_Jm2=float(abs(de).max()),periodic=bool(abs(delta).max()<.1 and abs(de).max()<1e5),actual_eligible_m3=0))
  if y==years-1:
   for k in range(len(idx)):
    cellannual.append(dict(case=label,year=y+1,group=str(gids[k]),coarse_id=int(idx[k]),fine_count=int(w[k]),snow_initial_mm=float(ys[k]),snow_final_mm=float(st[0][k]),snow_drift_mm=float(st[0][k]-ys[k]),soil_initial_mm=float(ysoil[k]),soil_final_mm=float(st[2][k]),soil_drift_mm=float(st[2][k]-ysoil[k]),energy_drift_Jm2=float(st[1][k]+st[3][k]-yes[k]-yeg[k]),annual_P_mm=float(yt['P'][k]),annual_evap_mm=float(yt['evap'][k]),annual_sublimation_mm=float(yt['sublimation'][k]),annual_melt_mm=float(yt['melt'][k]),annual_runoff_mm=float(yt['runoff'][k]),actual_eligible_m3=0))
 write('monthly.tsv',monthly);write('annual.tsv',annual);write('cell-annual.tsv',cellannual)
 if cellfinal:write('cell-runoff.tsv',cellfinal)
# Analytic half-step split standalone linear recession, warm and frozen soil controls.
tests=[]
for temp in (-10.,0.,10.):
 mass=np.array([120.]);E=ent(np.array([temp]),mass,CS)
 for dt in (21600.,86400.):
  s,e,b,be=baseflow_half(mass,E,dt)
  s1,e1,b1,be1=baseflow_half(mass,E,dt/2);s2,e2,b2,be2=baseflow_half(s1,e1,dt/2)
  expected=60*(1-np.exp(-.008*dt/SEC)) if temp>=0 else 0
  tests.append(dict(temperature_C=temp,dt_s=dt,analytic_discharge_mm=expected,computed_discharge_mm=float(b[0]),halfstep_difference_mm=float(abs(s2-s)[0]),energy_difference_Jm2=float(abs(e2-e)[0]),pass_=bool(abs(b[0]-expected)<1e-12 and abs(s2-s)[0]<1e-12 and abs(e2-e)[0]<1e-6)))
dump('BASEFLOW-CONTROLS.json',tests)
