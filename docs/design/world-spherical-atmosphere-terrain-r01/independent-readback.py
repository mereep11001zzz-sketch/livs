import numpy as np,hashlib,json,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
base=root/'w118-recovered/terrain-base'; k2=np.fromfile(base/'K2-z.bin','i2'); patch=np.load('/tmp/livs-w118-terrain/K3-from-K2-height-patch.npz')
new=k2.copy();new[patch['cell_id']]=patch['height_m']
raw=np.fromfile(root/'w118-recovered/K3-work/K.bin','i2')
a=np.fromfile(root/'w118-recovered/K3-work/anchor.bin','u1').astype(bool); l=np.fromfile(root/'w118-recovered/K3-work/land.bin','u1').astype(bool); d=np.fromfile(base/'D-z.bin','i2')
e=np.load(root/'w118-recovered/transition/frozen-transition-edge-caps.npz')
terrain={'replay_exact':bool(np.array_equal(new,raw)),'raw_sha256':sha(raw.tobytes()),'patch_cells':int(np.count_nonzero(k2!=new)),'all_anchors_exact':bool(np.array_equal(new[a],d[a])),'anchors':int(a.sum()),'water_equal':bool(np.array_equal(new[~l],d[~l]))}
delta=np.abs(raw[e['a']].astype('i4')-raw[e['b']].astype('i4'));terrain.update(transition_edge_count=len(delta),transition_violations=int(np.sum(delta>e['cap'])))
cases={}
for label in ('EE','LE','EL','LL'):
 p=root/'w118-reference-model/comparison'; x=np.load(p/(label+'-daily-regular.npz')); y=np.load(p/(label+'-four-snapshots.npz')); nodes,weights=np.polynomial.legendre.leggauss(32)
 lat=np.sin(np.deg2rad(x['lat'])); i=np.argmin(np.abs(lat[:,None]-nodes[None,:]),axis=1); gw=weights[i]; avg=lambda v:np.sum(v.astype('f8').mean(axis=-1)*gw,axis=-1)/gw.sum()
 steps=x['time']; pr=avg(x['pr'])*86400*1000
 cases[label]={'elapsed_end_step':int(steps[-1]),'daily_steps':steps.tolist(),'steps_match':bool(np.array_equal(steps,np.arange(143,2016,144))),'gaussian_nodes_max_abs':float(np.max(np.abs(lat-nodes[i]))),'P14_mm':float(pr.sum()),'all_daily_P_positive':bool(np.all(pr>0)), 'tas14_C':float(avg(x['tas'])[-1]-273.15),'PW14_daily_mean':float(avg(x['prw'])[-1]),'PW14_end_snapshot':float(avg(y['prw'])[-1]),'max_wind_snapshot_day14':float(np.hypot(y['ua'][-1],y['va'][-1]).max()),'snapshot_steps':y['time'].tolist()}
out={'terrain':terrain,'reference_14d':cases}
print(json.dumps(out,indent=2));(root/'w118-root/independent-readback.json').write_text(json.dumps(out,indent=2)+'\n')
