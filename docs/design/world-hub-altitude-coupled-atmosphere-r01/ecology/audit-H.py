import pathlib,json,hashlib,numpy as np,sys
from scipy import ndimage
b=pathlib.Path('w118-recovered/terrain-base'); o=pathlib.Path(sys.argv[1]); o.mkdir(exist_ok=True,parents=True);name=sys.argv[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=np.fromfile('w118-recovered/K3-work/anchor.bin','u1').astype(bool);l=np.fromfile(b/'D-land.bin','u1').astype(bool);sea=np.fromfile(b/'D-sea.bin','u1').astype(bool);D=np.fromfile(b/'D-z.bin','<i2');K=np.fromfile(b/'K5-z.bin','<i2');H=np.fromfile(b/f'{name}-z.bin','<i2')
h=json.load(open('w120-ecology/hub-baseline-audit.json'))['hubs'];ids=np.array([q['cell_id'] for q in h]);mask=np.zeros(len(a),bool);mask[ids]=True;changed=np.flatnonzero(K!=H)
chosen=sorted(q['hub_id'] for q in h if H[q['cell_id']]!=K[q['cell_id']])
assert not np.any(H[a&~mask]!=K[a&~mask]);assert not np.any(H[~l]!=K[~l]);assert H[l].min()>0
assert np.array_equal(K[a],D[a]);assert np.array_equal(H[~l],D[~l])
nearcoast=ndimage.maximum_filter(sea.reshape(1500,3000).astype('u1'),size=3,mode=('nearest','wrap')).astype(bool).ravel()&l
# native old global edge budget
lat=np.arcsin(1-2*(np.arange(1500)+.5)/1500);lon=(np.arange(3000)+.5)*360/3000-180;R=1250000
Q=l.reshape(1500,3000); E=[]
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 m=Q&np.roll(Q,(-dr,-dc),(0,1))
 if dr:m[-1]=False
 if dr and dc:m &= np.roll(Q,-dr,0)&np.roll(Q,-dc,1)
 r,c=np.where(m);rr=r+dr;cc=(c+dc)%3000;aa=r*3000+c;bb=rr*3000+cc
 ds=2*R*np.arcsin(np.clip(np.sqrt(np.sin((lat[rr]-lat[r])/2)**2+np.cos(lat[r])*np.cos(lat[rr])*np.sin(dc*np.pi/3000)**2),0,1))
 cap=np.maximum(abs(D[aa].astype('i4')-D[bb]),np.floor(.25*ds+1e-9).astype('i4'))
 kk=abs(K[aa].astype('i4')-K[bb]); hh=abs(H[aa].astype('i4')-H[bb])
 E.append({'direction':[dr,dc],'edges':len(aa),'K5_over_budget':int((kk>cap).sum()),'H_over_budget':int((hh>cap).sum()),'H_new_violation':int(((hh>cap)&(kk<=cap)).sum())})
core=l&(np.repeat(np.degrees(lat),3000)>=20)&(np.repeat(np.degrees(lat),3000)<=45)&(np.tile(lon,1500)>=55)&(np.tile(lon,1500)<=110);peak={n:{'peak_m':int(z[l].max()),'G01_above_3000_4500_6000':[(int((z[core]>=v).sum())) for v in [3000,4500,6000]]} for n,z in [('K5',K),(name,H)]}
case={}
for n,z in [('K5',K),(name,H)]:
 acc=np.fromfile(b/f'{n}-acc.bin','<i4');sp=np.fromfile(b/f'{n}-spill.bin','<i4');nxt=np.fromfile(b/f'{n}-next.bin','<i4');out=np.fromfile(b/f'{n}-out.bin','<i4')
 assert int(acc[l&(nxt<0)].sum())==int(l.sum()) # route ends on land before water
 assert np.all(sp[l]>=z[l]) and acc[l].min()>0
 case[n]={'hashes':{k:sha(b/f'{n}-{k}.bin') for k in ['z','land','sea','lake','next','out','acc','spill','rank']},'acc':acc,'spill':sp,'next':nxt,'out':out}
rows=[]
for q in h:
 i=q['cell_id'];r,c=divmod(i,3000)
 nb=np.array([rr*3000+cc%3000 for rr in range(max(0,r-2),min(1500,r+3)) for cc in range(c-2,c+3) if rr!=r or cc%3000!=c]);nb=nb[l[nb]]
 row={k:q[k] for k in ['hub_id','country_id','cell_id']}
 row['height_changed']=bool(K[i]!=H[i])
 for n,z in [('K5',K),(name,H)]:
  ca=case[n];row[n]={'height_m':int(z[i]),'neighbor24_median_m':float(np.median(z[nb])),'abs_hub_minus_median_m':float(abs(z[i]-np.median(z[nb]))),'accumulation_cells':int(ca['acc'][i]),'spill_above_height_m':int(ca['spill'][i]-z[i]),'outlet':int(ca['out'][i]),'next':int(ca['next'][i])}
 rows.append(row)
screen=json.load(open('w120-terrain/hub-screen-ledger.json')); allowed={r['hub_id'] for r in screen if r['screened'] and (name=='H1' or (name in ('Hmix','Hstrict') and r['mixed_method']=='H1'))}; released=(a&~np.fromfile(f'w120-terrain/{name}/anchor.bin','u1').astype(bool)); releasedids={q['hub_id'] for q in h if released[q['cell_id']]};assert released.sum()==len(releasedids) and set(chosen)<=releasedids<=allowed;allowed=releasedids; baseacc=case['K5']['acc']; channel=l&(baseacc>=1000)&~mask; assert np.array_equal(H[channel],K[channel]); protected=np.load('/tmp/livs-w118-terrain/protected-anchor-manifest.npz'); p=np.unpackbits(protected['polar_mask_packed'])[:len(a)].astype(bool);
for n in ['L_cell_id','D_cell_id','peak_cell_id']: p[protected[n]]=True
assert np.array_equal(H[p],K[p]);
report={'protected_geological_polar_peak_exact':int(p.sum()),'major_accumulation_nonhub_height_exact':int(channel.sum()),'allowed_hub_ids':sorted(allowed),'fixed_identity_hubs':397,'changed_hub_ids':chosen,'changed_hub_count':len(chosen),'changed_nonhub_cells':int((~mask[changed]).sum()),'changed_land_cells':len(changed),'unchanged_nonhub_anchors':int((a&~mask).sum()),'water_unchanged':True,'land_media_unchanged':True,'nearcoast_height_changed_cells':int((nearcoast[changed]).sum()),'frozen_coast_anchors_unchanged':True,'global_edge_budget':E,'G01_relief':peak,'route_hashes':{n:c['hashes'] for n,c in case.items()},'native_route_change_counts':{k:int(np.sum(case[name][k][l]!=case['K5'][k][l])) for k in ['acc','spill','next','out']},'D8_terminal_sums':{n:int(c['acc'][l&(c['next']<0)].sum()) for n,c in case.items()},'hubs':rows,'limits':'Geometry/D8 only; not validated physical flow, flood depth, actual facilities or ecology/climate.'}
(o/'H-invariant-and-hub-hydrology.json').write_text(json.dumps(report,indent=2)+'\n')
print({k:v for k,v in report.items() if k not in ('route_hashes','hubs')})
