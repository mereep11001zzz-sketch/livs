"""Independent verification of selected channel and seasonal budgets."""
from pathlib import Path
import numpy as np,json
P=Path(__file__).resolve().parent;D=P.parent
r=json.load(open(P/'water-network-review.json'));w=np.load(D/'world-watersheds-r01/watershed-candidate.npz');e=np.load(D/'world-elevation-r01/elevation-candidate.npz');s=np.load(P/'seasonal-water.npz')
land=e['landmask'];sea=e['oceanmask'];lake=~(land|sea);H,W=land.shape;N=H*W;area=4*np.pi*1250**2/N
out=w['outlet_id'];to=w['next_cell'].ravel();lf=land.ravel();sea_f=sea.ravel();lake_f=lake.ravel();h=e['height_m'].ravel()
assert r['all_land_cells']==land.sum() and r['all_land_outlet_count']==len(np.unique(out[land]))
assert sum(r['selected_count_by_continent'].values())==len(r['channels'])
assert len(set(x['outlet_id'] for x in r['channels']))==len(r['channels'])
assert set(r['selected_count_by_continent'])=={f'C{i}' for i in range(1,8)} and min(r['selected_count_by_continent'].values())>0
assert np.isclose(sum(x['area_km2'] for x in r['inland_water']),lake.sum()*area)
inputs=s['runoff'];land_f=s['land_fraction'];assert np.all(inputs>=0)
def adjacent(i):
    y,x=divmod(i,W)
    return ([y*W+(x-1)%W,y*W+(x+1)%W]+([i-W] if y>0 else [])+([i+W] if y<H-1 else []))
maxerr=0.;checked=0;up=0
for ch in r['channels']+[a['main_inlet'] for a in r['inland_water'] if 'main_inlet' in a]:
    p=np.array(ch['mainstem_cell_ids']);k=ch['outlet_id'];assert len(p)==len(set(p)) and np.all(lf[p]);assert np.all(to[p[:-1]]==p[1:]) and to[p[-1]]==-1;assert np.all(out.ravel()[p]==k)
    assert (sea_f if k<=N else lake_f)[adjacent(int(p[-1]))].any()
    assert int(np.sum(h[p[1:]]>h[p[:-1]]))==ch['raw_uphill_segments'];up+=ch['raw_uphill_segments']
    yy,xx=np.where(out==k);assert abs(len(yy)*area-ch['catchment_area_km2'])<1e-6
    ss=inputs[:,yy//5,xx//5]/land_f[yy//5,xx//5]
    exp=ss.sum(1)*area/1e6;actual=ch['seasonal_land_water_km3']['runoff']
    err=float(np.max(np.abs(exp-actual)));maxerr=max(maxerr,err);assert err<1e-8;checked+=1
for key in ('land_P','land_E','runoff','net_storage','snowfall','melt'):
    expected=s[key].sum((1,2))*25*area/1e6
    assert np.allclose(expected,np.array(r['sea_seasonal_budget_km3'][key])+r['inland_seasonal_budget_km3'][key],atol=1e-9,rtol=1e-12)
g01={x['outlet_id']:x for x in r['channels'] if x['outlet_id'] in [1994070,1622184,1553365]}
older=json.load(open(D/'world-climate-fronts-r01/balanced/climate-review.json'))
for b in older['G01_runoff_candidates']:
    k=b['outlet_id'];assert abs(g01[k]['annual_runoff_potential_km3']-b['runoff_potential_m3_model_year']/1e9)<1e-8
result={'status':'PASS geometry/ledger only; morphologic channels and lake states not validated','routes_checked':checked,'max_seasonal_basin_volume_error_km3':maxerr,'raw_uphill_path_segments_total':up,'selected_river_candidates':sum(x['continent_group']!='C7' for x in r['channels']),'polar_bedrock_candidates':sum(x['continent_group']=='C7' for x in r['channels']),'G01_outlets_preserved':list(g01),'G04_lake_gap':r['rift_G04_candidate_count']==0,'all_seasonal_budgets_close':True}
(P/'water-network-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
