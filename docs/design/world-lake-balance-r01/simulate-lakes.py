#!/usr/bin/env python3
"""WORLD61: seasonal lake/retention sensitivity on WORLD60 terrain.
Comparison-period water ledger; no measured evaporation, groundwater, glacier hydrology,
or actual calendar-time calibration. Dynamic inundated area replaces dry footprint runoff.
"""
from pathlib import Path
import json,hashlib,math,sys
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;Q=D/'world-water-terrain-r01'
r=json.load(open(Q/'local-terrain-review.json'));z=np.load(Q/'elevation-candidate.npz');w=np.load(Q/'routed/watershed-candidate.npz')
s=np.load(D/'world-water-network-r01/seasonal-water.npz');cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz')
h=z['height_m'].ravel();f=w['diagnostic_spill_m'].ravel();land=z['landmask'];H,W=land.shape;R=1250.;area=4*np.pi*R**2/land.size
assert hashlib.sha256(z['height_m'].tobytes()).hexdigest()==r['new_height_sha256']
assert hashlib.sha256(w['outlet_id'].tobytes()).hexdigest()==r['candidate_outlet_hash']
def wrap_labels(mask):
    lab,n=ndimage.label(mask);parent=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=parent[x]:x=parent[x]
        return x
    for a,b in zip(lab[:,0],lab[:,-1]):
        if a and b:parent[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[lab]
dep=wrap_labels((f>h).reshape(H,W)&land).ravel();to=w['next_cell'].ravel();out=w['outlet_id'].ravel()
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
small='--small' in sys.argv
comp={x['component']:x for x in (json.load(open(P/'shallow-input.json'))['storage_input_candidates'] if small else r['storage_input_candidates'])}
# Derive actual directed connection after each spill component from the candidate terrain.
# All observed exits have a single next storage/terminal in this test.
dest={};possible_outlets={};excluded=[];models={}
for k,x in comp.items():
    ids=np.flatnonzero(dep==k);levels=np.unique(f[ids]);assert len(levels)==1
    i=ids[np.argmin(h[ids])];lo,la=float(lon[i%W]),float(lat[i//W]);ex=ids[(to[ids]>=0)&(dep[np.maximum(to[ids],0)]!=k)]
    ds=set()
    for j in ex:
        q=int(to[j])
        while q>=0 and not (dep[q] in comp and dep[q]!=k):q=int(to[q])
        ds.add(comp[int(dep[q])]['name'] if q>=0 else 'terminal-'+str(out[j]))
    possible_outlets[x['name']]=sorted(ds)
    if small and len(ds)>1 and all(k.startswith('terminal-') for k in ds):dest[x['name']]='terminal-multi-'+x['name']
    else:
        assert len(ds)==1,(x['name'],ds);dest[x['name']]=next(iter(ds))
    if abs(la)>=70:
        excluded.append({'id':x['name'],'lon_lat':[lo,la],'reason':'polar ice state and liquid input unresolved'});continue
    # Geometry sorted by bed height; exact piecewise linear volume curve for equal-area cells.
    ids=ids[np.argsort(h[ids],kind='stable')];beds=h[ids].astype(float);spill=float(levels[0]);cap=float((spill-beds).sum()*area/1000)
    unique=np.unique(np.r_[beds,spill]);vols=np.array([np.maximum(q-beds,0).sum()*area/1000 for q in unique]);assert vols[0]==0 and abs(vols[-1]-cap)<1e-10 and np.all(np.diff(vols)>0)
    cy=ids//W//5;cx=ids%W//5;L=s['land_fraction'][cy,cx];assert (L>0).all()
    runoff=s['runoff'][:,cy,cx]/L*area/1e6
    rain=cl['precip'][:,cy,cx]*area/1e6
    T=cl['temperature'][:,cy,cx]
    # Open-water evaporation proxy, using WORLD58's existing ocean forcing relation
    # but local air temperature, and a separate hypothetical cold-season suppression.
    # Not a measured lake energy balance or ice model.
    ef=1.25*128*np.clip(.65+.12*np.maximum(T,0),.15,4.2)*np.clip((T+2)/4,.1,1)
    evap=ef*area/1e6
    def csum(a):return np.c_[np.zeros(4),np.cumsum(a,axis=1)]
    external=np.asarray(x['seasonal_external_land_runoff_potential_km3'])
    assert np.allclose(runoff.sum(1),x['footprint_land_runoff_potential_km3'],atol=1e-9,rtol=1e-10)
    models[x['name']]={'id':x['name'],'component':k,'lon_lat':[lo,la],'bed_m':beds,'spill_m':spill,'curve_z':unique,'curve_v':vols,'capacity_km3':cap,'max_area_km2':len(ids)*area,'external':external,'cum_run':csum(runoff),'cum_p':csum(rain),'cum_e':csum(evap),'mean_temp_C':T.mean(1).tolist(),'max_footprint_evap_proxy_mm':ef.mean(1).tolist(),'downstream':dest[x['name']]}
# Topological order ensures same-step overflow moves only downstream.
order=[];remaining=set(models)
while remaining:
    before=len(remaining)
    for name in sorted(remaining):
        if not any(dest[k]==name for k in remaining):order.append(name);remaining.remove(name)
    assert len(remaining)<before,'cyclic spill graph'
# Scenario coefficients are deliberate comparison ranges, not real-world calibration.
scenarios=[('lower_loss',.75,0.),('reference',1.,20.),('higher_loss',1.25,60.)]
STEPS=12;MAX_CYCLES=160 if small else 800
def stage(m,volume):
    return float(np.interp(volume,m['curve_v'],m['curve_z']))
def measure(m,v):
    height=stage(m,v);num=int(np.searchsorted(m['bed_m'],height,side='left'))
    # Potential shallow-water area; 2m threshold is provisional for ecological screening.
    shallow=num-int(np.searchsorted(m['bed_m'],height-2,side='left'))
    return height,num*area,shallow*area
def run(label,evap_mult,seep_mm,start_full):
    V={k:m['capacity_km3'] if start_full else 0. for k,m in models.items()};maxerr=0.;stabilized=False
    for cyc in range(MAX_CYCLES):
        prev=V.copy();rows={k:[] for k in models};glob=[]
        for j in range(4):
            season_start=V.copy();data={k:{'external':0.,'upstream':0.,'dry_runoff':0.,'lake_rain':0.,'lake_evap':0.,'seepage':0.,'overflow':0.,'min_volume':V[k],'max_volume':V[k],'min_wet_area':measure(m,V[k])[1],'max_wet_area':measure(m,V[k])[1],'max_shallow_area':measure(m,V[k])[2]} for k,m in models.items()}
            terminal={}
            for t in range(STEPS):
                incoming={k:0. for k in models}
                for k in order:
                    m=models[k];g=data[k];v=V[k];height=stage(m,v);n=int(np.searchsorted(m['bed_m'],height,side='left'));wa=area*n
                    external=m['external'][j]/STEPS;upstream=incoming[k]
                    dry=(m['cum_run'][j,-1]-m['cum_run'][j,n])/STEPS
                    pr=m['cum_p'][j,n]/STEPS
                    potential_ev=m['cum_e'][j,n]*evap_mult/STEPS;potential_seep=seep_mm*wa/(1e6*STEPS)
                    available=v+external+upstream+dry+pr
                    ev=min(available,potential_ev);seep=min(available-ev,potential_seep);after=available-ev-seep
                    overflow=max(0.,after-m['capacity_km3']);V[k]=after-overflow
                    assert -1e-12<=V[k]<=m['capacity_km3']+1e-10
                    target=m['downstream']
                    if target in models:incoming[target]+=overflow
                    else:terminal[target]=terminal.get(target,0.)+overflow
                    for key,val in [('external',external),('upstream',upstream),('dry_runoff',dry),('lake_rain',pr),('lake_evap',ev),('seepage',seep),('overflow',overflow)]:g[key]+=val
                    height1,warea,shallow=measure(m,V[k]);g['min_volume']=min(g['min_volume'],V[k]);g['max_volume']=max(g['max_volume'],V[k]);g['min_wet_area']=min(g['min_wet_area'],warea);g['max_wet_area']=max(g['max_wet_area'],warea);g['max_shallow_area']=max(g['max_shallow_area'],shallow)
            for k,m in models.items():
                g=data[k];g['storage_start']=season_start[k];g['storage_end']=V[k]
                g['stage_end_m'],g['wet_area_end_km2'],g['shallow_area_end_km2']=measure(m,V[k])
                e=g['storage_start']+g['external']+g['upstream']+g['dry_runoff']+g['lake_rain']-g['lake_evap']-g['seepage']-g['overflow']-g['storage_end']
                maxerr=max(maxerr,abs(e));assert abs(e)<1e-8
                rows[k].append(g)
            # Network level: upstream overflow cancels with recipient inflow.
            e=sum(season_start.values())+sum(g['external']+g['dry_runoff']+g['lake_rain']-g['lake_evap']-g['seepage'] for g in data.values())-sum(terminal.values())-sum(V.values())
            assert abs(e)<1e-8;maxerr=max(maxerr,abs(e))
            glob.append({'terminal_outflow':terminal,'network_residual_km3':e})
        change=max(abs(V[k]-prev[k])/max(models[k]['capacity_km3'],1.) for k in models)
        if change<1e-5 and cyc>=8:stabilized=True;break
    summary={}
    for k,m in models.items():
        g=rows[k];minv=min(x['min_volume'] for x in g);maxv=max(x['max_volume'] for x in g)
        minarea=min(x['min_wet_area'] for x in g);maxarea=max(x['max_wet_area'] for x in g)
        # Inflow, evaporation and shallow extent are retained independently; categories are design signals.
        min_depth=stage(m,minv)-m['bed_m'][0];max_depth=stage(m,maxv)-m['bed_m'][0]
        if max_depth<.25:classify='no resolved water'
        elif min_depth<.25:classify='seasonally inundated'
        elif min_depth<2:classify='persistent shallow water'
        else:classify='persistent water'
        summary[k]={'class':classify,'min_stage_m':stage(m,minv),'max_stage_m':stage(m,maxv),'min_depth_m':float(min_depth),'max_depth_m':float(max_depth),'min_wet_area_km2':minarea,'max_wet_area_km2':maxarea,'max_shallow_area_km2':max(x['max_shallow_area'] for x in g),'annual_overflow_km3':sum(x['overflow'] for x in g),'seasonal':g,'cycle_storage_change_fraction':float(abs(V[k]-prev[k])/max(m['capacity_km3'],1.))}
    print(label,'full' if start_full else 'dry',cyc+1,stabilized,change,flush=True)
    return {'scenario':label,'initial':'full' if start_full else 'dry','repeat_cycles':cyc+1,'network_stabilized':stabilized,'end_change_fraction':change,'max_budget_residual_km3':maxerr,'results':summary,'network_final_seasons':glob}
runs=[run(*a,full) for a in scenarios for full in (False,True)]
comparison=[]
for k,m in models.items():
    rr=[x['results'][k] for x in runs]
    cls=sorted(set(a['class'] for a in rr))
    initial_diffs=[abs(runs[j]['results'][k]['min_stage_m']-runs[j+1]['results'][k]['min_stage_m']) for j in [0,2,4]]
    comparison.append({'id':k,'component':m['component'],'lon_lat':m['lon_lat'],'downstream':dest[k],'capacity_km3':m['capacity_km3'],'max_area_km2':m['max_area_km2'],'spill_m':m['spill_m'],'mean_temp_C':m['mean_temp_C'],'evap_proxy_seasons_mm':m['max_footprint_evap_proxy_mm'],'classes':cls,'initial_state_stage_difference_m':initial_diffs,'all_runs_site_stable':bool(all(q['cycle_storage_change_fraction']<1e-5 for q in rr)),'class_robust':len(cls)==1,'shallow_area_range_km2':[min(a['max_shallow_area_km2'] for a in rr),max(a['max_shallow_area_km2'] for a in rr)]})
result={'status':'sensitivity of seasonal surface water with repeated comparison-year forcing; lake stage not formally adopted; no physical lake heat, actual groundwater, snow/ice flow, or ecology truth','source_W60_commit':'2542b4fe4a4fbce43842887b130d82d2ff79cc6f','source_terrain_sha256':r['new_height_sha256'],'source_outlet_sha256':r['candidate_outlet_hash'],'mode':'shallow separate sensitivity' if small else 'large network','site_count':len(models),'excluded_polar':excluded,'upstream_connections':dest,'possible_outlets':possible_outlets,'topological_order':order,'seasonal_substeps':STEPS,'cycle_cap':MAX_CYCLES,'scenario_parameters':[{'id':a,'evap_multiplier':b,'seepage_mm_per_season':c} for a,b,c in scenarios],'class_screen_depth_m':{'resolved_surface':.25,'persistent_deeper_surface':2},'comparison':comparison,'runs':runs}
(P/('shallow-balance-review.json' if small else 'lake-balance-review.json')).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
for a in comparison:print(a['id'],a['classes'],'steady',a['all_runs_site_stable'],'initial diff',a['initial_state_stage_difference_m'])
