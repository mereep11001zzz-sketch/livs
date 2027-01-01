"""Independent prescribed thermal flux snow/soil column, no qualified weather or water."""
from pathlib import Path
import numpy as np,json,hashlib,csv,math
from collections import defaultdict
D=Path(__file__).resolve().parent; R=D.parents[1]; P=R/'parallel-r03'; Q=R/'parallel-r04'; R2=R/'parallel-r02'
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def J(p):return json.loads(p.read_text())
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def write(n,r):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def dump(n,r):(D/n).write_text(json.dumps(r,indent=2)+'\n')
checks=[]
def ck(n,b):checks.append({'name':n,'pass':bool(b)});assert b,n
locks=[]
for root,paths in [(Q,['supply/north-source-monthly.tsv','supply/annual-threshold.tsv','supply/N03-union-monthly.tsv','supply/south-monthly-alternatives.tsv','supply/periodic-country-monthly.tsv','supply/TRACK-SUMMARY.json']),(P,['supply/catchments.tsv','supply/geo-lock.json','supply/union-diagnostic.tsv']),(R2,['supply/hub-intake-crosswalk.tsv'])]:
 m={r['path']:r for r in J(root/'PUBLICATION-MANIFEST.json')['files']}
 for n in paths:
  p=root/n;ck('source '+root.name+'/'+n,H(p)==m[n]['sha256']);locks.append(dict(parent=root.name,path=n,sha256=H(p),bytes=p.stat().st_size))
for r in J(P/'supply/geo-lock.json'):
 p=P/'supply'/r['file'];ck('fixed '+r['file'],H(p)==r['sha256'] and p.stat().st_size==r['bytes']);locks.append(dict(parent=P.name,path='supply/'+r['file'],sha256=r['sha256'],bytes=r['bytes']))
dump('source-lock.json',locks)
days=[31,28,31,30,31,30,31,31,30,31,30,31]
LF=334000.; CP=2100.; LV=2500000.; CAP=140.; THRESH=60.; K=2.; SEC=86400.
# state mm water equivalent (kg/m2), cold content J/m2 positive. Separate sensible cold / liquid phase enthalpy.
def step(state,T,p,et,q,dt):
 snow,liquid,ice,cold=[x.copy() for x in state];oldmass=snow+liquid+ice; oldE=LF*liquid-cold
 sf=p*np.clip((1-T)/2,0,1); rain=p-sf;snow+=sf;liquid+=rain;coldadd=CP*sf*np.maximum(-T,0);cold+=coldadd
 # Interface flux q is signed. Snow insulates soil in this idealized column; partition by snow presence.
 snQ=np.where(snow>1e-12,q*.8,0.);soilQ=q-snQ
 warm=np.minimum(np.maximum(snQ,0),cold);cold-=warm
 melt=np.minimum(snow,np.maximum(snQ-warm,0)/LF);snow-=melt;liquid+=melt
 cool=np.minimum(np.maximum(-snQ,0),np.maximum(CP*snow*np.maximum(-T,0)-cold,0));cold+=cool
 # no net snow cold content can remain if all solid disappeared
 thaw=np.minimum(ice,np.maximum(soilQ,0)/LF);ice-=thaw;liquid+=thaw
 freeze=np.minimum(liquid,np.maximum(-soilQ,0)/LF);liquid-=freeze;ice+=freeze
 used=warm+LF*melt-cool+LF*(thaw-freeze)
 et_used=np.minimum(liquid,et);liquid-=et_used
 # Capacity accounts for frozen water; frozen overcapacity stays in place, no forced ice runoff.
 quick=np.minimum(liquid,np.maximum(0,liquid+ice-CAP));liquid-=quick
 base=np.maximum(0,liquid-THRESH)*(1-np.exp(-.008*dt));liquid-=base; runoff=quick+base
 mass=snow+liquid+ice; E=LF*liquid-cold
 wr=mass-oldmass-p+et_used+runoff
 er=E-oldE-(LF*rain-coldadd+used-LF*(runoff+et_used))
 # Prescribed atmospheric ET energy supply separate; not counted as thermal phase flux.
 return (snow,liquid,ice,cold),dict(precip=p,et=et_used,runoff=runoff,melt=melt,freeze=freeze,thaw=thaw,thermal_in=q,thermal_used=used,thermal_export=q-used,rain_enthalpy=LF*rain-coldadd,liquid_out_enthalpy=LF*(runoff+et_used),et_energy_in=LV*et,et_energy_used=LV*et_used,evap_enthalpy=(LF+LV)*et_used,water_res=wr,energy_res=er)
def arr(x):return np.array([float(x)])
def control(name,state,temp,q,p=0,et=0):
 s,v=step(tuple(arr(x) for x in state),arr(temp),arr(p),arr(et),arr(q),1.)
 ck(name+' water',abs(v['water_res']).max()<1e-10);ck(name+' energy',abs(v['energy_res']).max()<1e-6)
 return [x.item() for x in s],{k:float(x.item()) for k,x in v.items()}
ctrl={}
s,v=control('cold no runoff',[100,0,0,0],-10,-1e6);ck('cold no melt',v['melt']==0 and v['runoff']==0);ctrl['cold']=v
s,v=control('energy melt',[100,0,0,0],10,LF/.8);ck('analytic melt 1mm',abs(v['melt']-1)<1e-12);ctrl['melt']=v
s,v=control('cold content',[100,0,0,LF],10,LF/.8);ck('first cold then melt',v['melt']<1e-12);ctrl['cold_content']=v
s,v=control('freeze soil',[0,10,0,0],-10,-LF*3);ck('freeze 3mm',abs(v['freeze']-3)<1e-12);ctrl['freeze']=v
s,v=control('thaw soil',[0,0,10,0],10,LF*3);ck('thaw 3mm',abs(v['thaw']-3)<1e-12);ctrl['thaw']=v
s,v=control('energy zero',[100,0,0,0],10,0);ck('no spontaneous melt',v['melt']==0);ctrl['no_energy']=v
s,v=control('dry ET cap',[0,2,0,0],10,0,et=10);ck('ET finite liquid',v['et']==2);ctrl['et']=v
dump('controls.json',ctrl)
g=np.load(P/'supply/sources/N08-geography-design-r02.npz');d=np.load(P/'supply/sources/revised-drainage-topology.npz');c=np.load(P/'supply/sources/BASE-monthly.npz')
land=g['land'].ravel();owner=g['territory'].ravel();nx=d['next'].ravel();N=len(land);area=4*math.pi*1250**2/N;W=3000
lid=np.flatnonzero(land);valid=lid[nx[lid]>=0];pred=valid[np.argsort(nx[valid],kind='stable')];off=np.r_[0,np.bincount(nx[valid],minlength=N).cumsum()]
def catch(i):
 seen={i};st=[i]
 while st:
  a=st.pop()
  for b in pred[off[a]:off[a+1]]:
   b=int(b)
   if b not in seen:seen.add(b);st.append(b)
 return seen
old={r['hub_id']:catch(int(r['intake_cell'])) for r in T(P/'supply/catchments.tsv')}
old6=set.union(*(s for k,s in old.items() if k not in ['N06-U03','N06-W105-C01']))
old03=set.union(*(catch(int(r['candidate_intake_cell'])) for r in T(R2/'supply/hub-intake-crosswalk.tsv') if r['country_id']=='N03' and r['candidate_intake_cell']!='MISSING'))
groups={'N06-U01':old['N06-U01'],'N06-U03':old['N06-U03'],'N06-SOUTH-30':{i for i in catch(1595345)-old6 if owner[i]==6},'N06-SOUTH-60':{i for i in catch(1616362)-old6 if owner[i]==6},'N03-LOCAL-UNION':{i for i in old03 if owner[i]==3}}
F=c['fields'].reshape(12,14,-1).astype(float);L=c['land'].ravel()
boundary=[];rows=[];annual=[];monthly={}
for name,s in groups.items():
 f=np.array(sorted(s));idx,w=np.unique((f//W//10)*300+(f%W//10),return_counts=True);ck('land '+name,np.all(L[idx]>0))
 temp=F[:,1,idx];Prc=F[:,4,idx]/L[idx];ET=F[:,6,idx]/L[idx];run=F[:,5,idx]/L[idx];SN=F[:,7,idx]/L[idx];SO=F[:,8,idx]/L[idx]
 # Each monthly mean would imply a different Jan boundary under constant net flux; range proves lack of unique reconstruction.
 net=Prc-ET-run; avg=lambda z:float(np.sum(z*w)/len(f));offset=np.r_[np.zeros((1,len(idx))),np.cumsum(net,axis=0)[:-1]];inferred=SN+SO-offset-net/2
 for m in range(12):boundary.append(dict(group=name,month=m+1,mean_storage_mm=avg(SN[m]+SO[m]),net_storage_change_mm=avg(net[m]),inferred_jan_boundary_uniform_flux_mm=avg(inferred[m]),actual_endpoint_known=False))
 def simulate(label,warming,initial,substeps,years):
  snow=SN[0]*initial;soil=SO[0]*initial;tl=temp[0]+warming;cold=CP*snow*np.maximum(-tl,0);ice=np.where(tl<0,soil,0.);liquid=soil-ice;s=(snow,liquid,ice,cold);maxwr=maxer=0.
  out=[]
  for yr in range(years):
   for m,nd in enumerate(days):
    opening=s[0]+s[1]+s[2]; E0=LF*s[1]-s[3];tot=defaultdict(lambda:np.zeros(len(idx)))
    for j in range(nd*substeps):
     dt=1/substeps;t=temp[m]+warming
     s,v=step(s,t,Prc[m]/(nd*substeps),ET[m]/(nd*substeps),K*t*SEC*dt,dt)
     for k,x in v.items():tot[k]+=x
     maxwr=max(maxwr,float(np.max(abs(v['water_res']))));maxer=max(maxer,float(np.max(abs(v['energy_res']))))
    closing=s[0]+s[1]+s[2]; mres=closing-opening-tot['precip']+tot['et']+tot['runoff']
    Ec=LF*s[1]-s[3]; eres=Ec-E0-tot['rain_enthalpy']-tot['thermal_used']+tot['liquid_out_enthalpy']; ck('month energy '+name+label+str(yr)+str(m),np.max(abs(eres))<1e-4); ck('monthly thermal partition '+name+label+str(yr)+str(m),np.max(abs(tot['thermal_in']-tot['thermal_used']-tot['thermal_export']))<1e-4); ck('month mass '+name+label+str(yr)+str(m),np.max(abs(mres))<1e-8);ck('nonnegative '+name+label+str(yr)+str(m),min(np.min(x) for x in s)>-1e-8)
    out.append(dict(group=name,scenario=label,year=yr+1,month=m+1,opening_mm=avg(opening),closing_mm=avg(closing),precip_mm=avg(tot['precip']),et_mm=avg(tot['et']),snow_mm=avg(s[0]),soil_liquid_mm=avg(s[1]),soil_ice_mm=avg(s[2]),melt_mm=avg(tot['melt']),runoff_mm=avg(tot['runoff']),diagnostic_runoff_m3=avg(tot['runoff'])*len(f)*area*1000,max_month_residual_mm=float(np.max(abs(mres))),opening_enthalpy_Jm2=avg(E0),closing_enthalpy_Jm2=avg(Ec),precip_enthalpy_Jm2=avg(tot['rain_enthalpy']),thermal_in_Jm2=avg(tot['thermal_in']),thermal_used_Jm2=avg(tot['thermal_used']),thermal_export_Jm2=avg(tot['thermal_export']),liquid_out_enthalpy_Jm2=avg(tot['liquid_out_enthalpy']),evaporation_energy_in_Jm2=avg(tot['et_energy_in']),evaporation_energy_used_Jm2=avg(tot['et_energy_used']),max_month_energy_residual_Jm2=float(np.max(abs(eres))),actual_supply=False))
  ck('step mass '+name+label,maxwr<1e-9);ck('step energy '+name+label,maxer<1e-5)
  return out,maxwr,maxer
 for label,warm,initial,substeps,yrs in [('base',0,1,1,3),('halfday',0,1,2,3),('quarterday',0,1,4,3),('zero_initial',0,0,1,3),('plus20',20,1,1,3),('plus40',40,1,1,3)]:
  out,mr,er=simulate(label,warm,initial,substeps,yrs);rows+=out
  for y in range(1,4):
   rr=[x for x in out if x['year']==y];annual.append(dict(group=name,scenario=label,year=y,annual_runoff_m3=sum(x['diagnostic_runoff_m3'] for x in rr),annual_melt_mm=sum(x['melt_mm'] for x in rr),end_snow_mm=rr[-1]['snow_mm'],end_soil_ice_mm=rr[-1]['soil_ice_mm'],max_step_water_residual_mm=mr,max_step_energy_residual_Jm2=er,actual_supply=False))
  monthly[name,label]=out
conv=[]
for name in groups:
 arrays={k:np.array([r['diagnostic_runoff_m3'] for r in monthly[name,k] if r['year']==3]) for k in ['base','halfday','quarterday']}
 scale=max(1.,arrays['quarterday'].sum())
 d1=float(np.sum(abs(arrays['base']-arrays['halfday']))/scale);d2=float(np.sum(abs(arrays['halfday']-arrays['quarterday']))/scale)
 conv.append(dict(group=name,relative_monthly_L1_daily_halfday=d1,relative_monthly_L1_halfday_quarterday=d2,annual_reference_m3=float(arrays['quarterday'].sum()),threshold_relative_monthly_L1=.005,limited_agreement_pass=d2<.005,actual_supply=False))
dump('TIMESTEP-CONTROLS.json',conv)
write('monthly-boundary-inference.tsv',boundary);write('column-monthly.tsv',rows);write('column-annual.tsv',annual)
# Finite source-to-supply interface never promotes model candidates. Same R04 domestic+farm demand.
need=[r for r in T(Q/'supply/periodic-country-monthly.tsv') if r['country_id']=='N03' and r['source']=='prior_capture_model' and float(r['capture_fraction'])==1 and r['storage']=='strict']
need=sorted(need,key=lambda x:int(x['month']));dem=np.array([float(r['domestic_need_m3'])+float(r['farm_need_m3']) for r in need]);ck('N03 12 needs',len(dem)==12)
capacities=[]
for label in ['base','halfday','quarterday','zero_initial','plus20','plus40']:
 q=np.array([r['diagnostic_runoff_m3'] for r in monthly['N03-LOCAL-UNION',label] if r['year']==3])
 for capture in [.3,.75,1.]:
  avail=q*capture;net=dem-avail;annualgap=max(0,float(net.sum()));cap=None if annualgap>1e-3 else max(0,max(sum((np.r_[net,net])[i:i+j]) for i in range(12) for j in range(1,13)))
  capacities.append(dict(scenario=label,assumed_capture=capture,annual_candidate_inflow_m3=float(avail.sum()),annual_need_m3=float(dem.sum()),annual_shortage_lower_m3=annualgap,min_cyclic_capacity_m3=cap,actual_eligible_m3=0,actual_supply=False))
write('N03-capacity-sensitivity.tsv',capacities)
# candidate interface records explicit missing evidence and immutable source identity, no real source.
iface=[]
for name in groups:
 rr=[r for r in monthly[name,'base'] if r['year']==3]
 for r in rr:
  iface.append(dict(source_id='R05-B:'+name,source_month=r['month'],world_year=2301,calendar='365-day',unit='m3/world_month',candidate_runoff_m3=r['diagnostic_runoff_m3'],qualified_source=False,actual_eligible_m3=0,missing_evidence=['qualified_forcing','actual_endpoint_snow_soil','calibrated_groundwater_and_melt','environmental_flow','rights','intake_treatment_capacity','delivery_capacity'],actual_supply=False))
ck('all source interface denied',len(iface)==60 and all(r['actual_eligible_m3']==0 and not r['qualified_source'] for r in iface))
dump('SOURCE-TO-SUPPLY.json',iface)
# Only fixture mode positive; explicit qualification/identity checks, no live authority from this file.
def eligibility(record,fixture=False):
 if record.get('unit')!='m3/world_month':return 'UNIT_REJECT'
 if record.get('calendar')!='365-day':return 'CALENDAR_REJECT'
 if not fixture:return 'ACTUAL_AUTHORITY_OUTSIDE_MODEL'
 if record.get('source_id')!='test:fixture':return 'FIXTURE_ID_REJECT'
 if record.get('missing_evidence') or not record.get('qualified_source'):return 'MISSING_EVIDENCE'
 if record.get('candidate_runoff_m3',-1)<0:return 'INVALID_QUANTITY'
 return 'FIXTURE_ONLY'
gates=[]
for r in iface:
 res=eligibility(r);ck('candidate rejection '+r['source_id']+str(r['source_month']),res=='ACTUAL_AUTHORITY_OUTSIDE_MODEL');gates.append(dict(source=r['source_id'],month=r['source_month'],result=res))
test=iface[0]|dict(source_id='test:fixture',qualified_source=True,missing_evidence=[],candidate_runoff_m3=10)
for label,record,mode,expected in [('synthetic positive',test,True,'FIXTURE_ONLY'),('same fixture outside mode',test,False,'ACTUAL_AUTHORITY_OUTSIDE_MODEL'),('wrong unit',test|{'unit':'m3/s'},True,'UNIT_REJECT'),('wrong calendar',test|{'calendar':'56-day'},True,'CALENDAR_REJECT'),('wrong source',test|{'source_id':'R05-B:N03-LOCAL-UNION'},True,'FIXTURE_ID_REJECT'),('missing evidence',test|{'missing_evidence':['rights']},True,'MISSING_EVIDENCE'),('negative',test|{'candidate_runoff_m3':-1},True,'INVALID_QUANTITY')]:
 res=eligibility(record,mode);ck(label,res==expected);gates.append(dict(label=label,result=res,expected=expected))
dump('SOURCE-ELIGIBILITY-CHECKS.json',gates);dump('audit-results.json',checks)
summary=dict(scope='R05 prescribed thermal flux snow/soil diagnostic only',actual_supply=False,actual_new_water_m3=0,qualified_source_count=0,source_interface_rows=len(iface),checks=len(checks),passed=len(checks),monthly_rows=len(rows),annual_rows=len(annual),timestep_controls=conv,annual_results=[r for r in annual if r['year']==3],N03_capacities=capacities,uniform_forcing_jan_boundary_spread_mm={n:max(r['inferred_jan_boundary_uniform_flux_mm'] for r in boundary if r['group']==n)-min(r['inferred_jan_boundary_uniform_flux_mm'] for r in boundary if r['group']==n) for n in groups},replay='OPENBLAS_NUM_THREADS=1 python run.py; sha256sum -c replay-before.sha256')
dump('TRACK-SUMMARY.json',summary);print('PASS',len(checks),'monthly',len(rows))
