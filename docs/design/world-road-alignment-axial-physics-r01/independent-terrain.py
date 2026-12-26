import numpy as np,json,hashlib,pathlib
r=pathlib.Path(__file__).resolve().parents[1]
def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()
k3=np.fromfile(r/'w118-recovered/K3-work/K.bin','i2'); d=np.fromfile(r/'w118-recovered/terrain-base/D-z.bin','i2'); z=np.load(r/'w119-terrain/K4-from-K3-height-patch.npz')
k4=np.fromfile(r/'w119-terrain/work/K.bin','i2'); a=np.fromfile(r/'w118-recovered/K3-work/anchor.bin','u1').astype(bool); land=np.fromfile(r/'w118-recovered/terrain-base/D-land.bin','u1').astype(bool)
k=k3.copy();k[z['cell_id']]=z['height_m']
rep={'K4':{'hash':sha(k4),'patch_cells':int(np.count_nonzero(k3!=k4)),'reconstructed_exact':bool(np.array_equal(k,k4)),'all_anchors_match_D':bool(np.array_equal(k4[a],d[a])),'anchors':int(a.sum()),'water_match_D':bool(np.array_equal(k4[~land],d[~land])),'max_elevation_m':int(k4[land].max())}}
if (r/'w119-terrain-k5/work/K.bin').exists():
 k5=np.fromfile(r/'w119-terrain-k5/work/K.bin','i2'); p=list((r/'w119-terrain-k5').glob('*height-patch.npz'))
 if len(p)==1:
  z5=np.load(p[0]); kk=k4.copy();kk[z5['cell_id']]=z5['height_m'];rep['K5']={'hash':sha(k5),'patch_cells':int(np.count_nonzero(k4!=k5)),'reconstructed_exact':bool(np.array_equal(kk,k5)),'all_anchors_match_D':bool(np.array_equal(k5[a],d[a])),'anchors':int(a.sum()),'water_match_D':bool(np.array_equal(k5[~land],d[~land])),'max_elevation_m':int(k5[land].max())}
(r/'w119-root/independent-terrain.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
