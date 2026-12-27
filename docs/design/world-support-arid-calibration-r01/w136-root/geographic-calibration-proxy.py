from pathlib import Path
import numpy as np, csv, json,hashlib
from scipy.ndimage import gaussian_filter
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
base=Path('w136-root'); base.mkdir(exist_ok=True)
p=Path('w134-hydro/source/seasonal-water.npz'); a=Path('w121-recovered/ecology-source/territorial-allocation-candidate.npz'); l=Path('w121-recovered/terrain-base/Hstrict-land.bin')
s=np.load(p); atlas=np.load(a);land=np.fromfile(l,'u1').reshape(1500,3000).astype(bool);owner=atlas['territorial_index_candidate'].copy();owner[(atlas['allocation_status']==6)&land]=0
assert np.array_equal(land.reshape(300,5,600,5).mean((1,3)),s['land_fraction'])
actual=np.divide(s['land_P'].sum(0),s['land_fraction'],out=np.zeros((300,600)),where=s['land_fraction']>0).repeat(5,0).repeat(5,1)
refs={int(r['country_id'][1:])+32:float(r['FAO_2008_reference_long_term_annual_P_mm']) for r in csv.DictReader(open('w135-hydro/five-country-reference-depths.csv'))}
# indices P143→175 etc; these are only national-reference bulk diagnostic targets, not atmospheric forcing.
assert sorted(refs)==list(range(175,180))
core=land&np.isin(owner,list(refs)); yy,xx=np.where(core);pad=140
sl=(slice(max(yy.min()-pad,0),min(yy.max()+pad+1,land.shape[0])),slice(max(xx.min()-pad,0),min(xx.max()+pad+1,land.shape[1])))
L=land[sl];O=owner[sl];P=actual[sl];C=core[sl];log=np.zeros(P.shape); factors={}
for k,v in refs.items():
 mask=L&(O==k); f=v/P[mask].mean(); log[mask]=np.log(f);factors[k]=float(f)
# Contrast a discontinuous factor at admin boundaries with a geographically continuous factor, no feedback into hydro.
mods={'old_L':np.zeros_like(log),'national_step':log,'smooth_8_cells':gaussian_filter(log,8,mode='constant'),'smooth_24_cells':gaussian_filter(log,24,mode='constant')}
rows=[];outs=[]
# compare factor jumps, not natural historical rain differences, on 4-neighbour shared land borders.
edge_masks=[]
for axis in (0,1):
 aa=[slice(None)]*2;bb=aa.copy();aa[axis]=slice(0,-1);bb[axis]=slice(1,None);aa=tuple(aa);bb=tuple(bb)
 mask=L[aa]&L[bb]&(O[aa]!=O[bb])&(C[aa]|C[bb]);edge_masks.append((aa,bb,mask))
for name,z in mods.items():
 m=np.exp(z);np1=P*m
 jumps=np.concatenate([np.abs(z[aa]-z[bb])[mask] for aa,bb,mask in edge_masks]);out=L&~C
 outs.append(dict(scenario=name,shared_border_edges=len(jumps),max_factor_log_jump=float(jumps.max()),mean_factor_log_jump=float(jumps.mean()),outside_five_affected_cells_above_1percent=int(np.count_nonzero(out&(abs(m-1)>.01))),outside_five_P_change_percent=float((np1[out].sum()/P[out].sum()-1)*100),scope='diagnostic; not water balance or weather forecast'))
 for k,v in refs.items():
  sel=L&(O==k); value=float(np1[sel].mean());rows.append(dict(scenario=name,country=f'P{k-32}',old_annual_P_mm=float(P[sel].mean()),historical_reference_P_mm=v,proxy_P_mm=value,proxy_to_reference=value/v,actual_capacity=None))
 assert np.isfinite(np1[L]).all() and (np1[L]>=0).all()
assert outs[1]['max_factor_log_jump']>outs[2]['max_factor_log_jump']>outs[3]['max_factor_log_jump']
assert all(abs(x['proxy_to_reference']-1)<1e-10 for x in rows if x['scenario']=='national_step')
for name,data in [('boundary-sensitivity.csv',outs),('country-reference-sensitivity.csv',rows)]:
 with (base/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained')
for a1,(name,z) in zip(ax.ravel(),mods.items()):
 arr=np.where(L,np.exp(z),np.nan);im=a1.imshow(arr,origin='upper',vmin=0,vmax=1.15,cmap='viridis');a1.contour(C.astype(float),levels=[.5],colors='white',linewidths=.6);a1.set_title(name);a1.set_xticks([]);a1.set_yticks([])
fig.colorbar(im,ax=ax.ravel().tolist(),label='Precipitation multiplier (not simulated rainfall)',shrink=.75);fig.suptitle('WORLD136 | Country-boundary step vs spatial smoothing\nWhite: five reference territories. Historical annual P only; not adopted climate.')
fig.savefig(base/'WORLD136-climate-boundaries.png',dpi=150)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(base/'calibration-proxy-results.json').write_text(json.dumps(dict(sources={str(k):sha(k) for k in [p,a,l,Path('w135-hydro/five-country-reference-depths.csv')]},five_cells=int(C.sum()),factors=factors,window=[int(sl[0].start),int(sl[0].stop),int(sl[1].start),int(sl[1].stop)],boundaries=outs,country=rows,checks={'five_targets_exact_for_administrative_step':True,'geographic_smoothing_reduces_multiplier_jump':True,'nonnegative_finite_precipitation':True},not_verified=['physical precipitation','evaporation','runoff','water rights','true climate or weather']),indent=2))
print(outs)
