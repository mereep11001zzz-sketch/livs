#!/usr/bin/env python3
import sys,json,pathlib,hashlib,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
P=pathlib.Path(__file__).resolve().parent;W,H=3000,1500;R=1250.
WORK=pathlib.Path(sys.argv[1]);D=np.fromfile(WORK/'D.bin',np.int16).reshape(H,W);F=np.fromfile(WORK/'F.bin',np.int16).reshape(H,W);E=np.fromfile(sys.argv[2],np.int16).reshape(H,W);T=np.fromfile(WORK/'target.bin',np.int16).reshape(H,W);A=np.fromfile(WORK/'anchor.bin',np.uint8).reshape(H,W).astype(bool);top=np.load(sys.argv[3]);L=top['landmask'];sea=top['largest_ocean_4near'];owner=np.load(sys.argv[4])['territorial_index_candidate'];hubs=json.load(open(sys.argv[5]));dp=np.load(sys.argv[6]);lp=np.load(sys.argv[7]);sites=json.load(open(sys.argv[8]))['sites']
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest();hsh=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
assert hsh(D)=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff';assert hsh(F)=='f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7';assert hsh(E)=='04c3aa18fb1085990bf1905fdf9cee56dd96fe26527064abe0e49c4afdc94800'
hi=np.array([x['cell_id'] for x in hubs]);assert np.array_equal(D.ravel()[hi],F.ravel()[hi]);assert np.array_equal(D.ravel()[dp['cell_id']],F.ravel()[dp['cell_id']]);assert np.array_equal(D.ravel()[lp['cell_id']],F.ravel()[lp['cell_id']]);assert np.array_equal(D[A],F[A]);assert np.array_equal(D[~L],F[~L]);assert F[L].min()>0
patch=np.load(P/'F-from-D-height-patch.npz');assert patch['cell_id'].dtype==np.int32 and patch['height_m'].dtype==np.int16 and np.all(np.diff(patch['cell_id'])>0)
re=D.copy();re.ravel()[patch['cell_id']]=patch['height_m'];assert np.array_equal(re,F)
def loc(r,c):return (c+.5)*360/W-180,np.degrees(np.arcsin(1-2*(r+.5)/H))
def xyz(lo,la):
 a,b=np.radians(lo),np.radians(la);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist_ids(a,b):
 p=xyz(*loc(a//W,a%W));q=xyz(*loc(b//W,b%W));return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(p-q,axis=-1)/2))
# exact global adjacent edges in same topology guard. independent NumPy implementation.
grades={k:[] for k in ['D','E','F','target']};local={k:[] for k in ['D','E','F']};changed=F!=D;seam=0;violation=0;worsened=0;count=0;topedges=[]
r0,c0=np.where(L)
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 r1=r0+dr;c1=(c0+dc)%W;ok=r1<H
 r,c,rr,cc=r0[ok],c0[ok],r1[ok],c1[ok]
 ok=L[rr,cc]
 if dr and dc:ok&=L[r,cc]&L[rr,c]
 r,c,rr,cc=r[ok],c[ok],rr[ok],cc[ok];a=r*W+c;b=rr*W+cc
 ds=dist_ids(a,b)*1000;count+=len(a)
 d=np.abs(D.ravel()[a].astype(int)-D.ravel()[b]);f=np.abs(F.ravel()[a].astype(int)-F.ravel()[b]);bu=np.floor(.25*ds+1e-7).astype(int)
 violation+=int((f>np.maximum(d,bu)).sum());worsened+=int(((f>bu)&(f>d)).sum())
 s=changed.ravel()[a]|changed.ravel()[b]
 for name,arr in [('D',D),('E',E),('F',F),('target',T)]:
  z=np.abs(arr.ravel()[a].astype(float)-arr.ravel()[b])/np.maximum(ds,1e-9)*100
  grades[name].append(z.astype(np.float32))
  if name!='target':local[name].append(z[s].astype(np.float32))
 ix=np.argsort(f/np.maximum(ds,1e-9))[-5:]
 for i in ix:topedges.append({'cell_ids':[int(a[i]),int(b[i])],'horizontal_km':ds[i]/1000,'D_height_m':[int(D.ravel()[a[i]]),int(D.ravel()[b[i]])],'F_height_m':[int(F.ravel()[a[i]]),int(F.ravel()[b[i]])],'D_grade_percent':float(d[i]/ds[i]*100),'F_grade_percent':float(f[i]/ds[i]*100),'was_D_steep':bool(d[i]>bu[i])})
assert violation==worsened==0
def stat(a):
 return {'count':int(len(a)),'p50':float(np.percentile(a,50)),'p95':float(np.percentile(a,95)),'p99':float(np.percentile(a,99)),'maximum':float(a.max()),'over_percent':{str(n):int((a>n).sum()) for n in [10,20,25,40,60,100]}}
gs={k:stat(np.concatenate(v)) for k,v in grades.items()};ls={k:stat(np.concatenate(v)) for k,v in local.items()}
# Coast-distance cannot change; native coast heights/land area from exactly same coast tree.
edge=sea&ndimage.maximum_filter(L,size=3,mode=('nearest','wrap'));ey,ex=np.where(edge);ct=cKDTree(xyz(*loc(ey,ex)));r,c=np.where(L);ch=ct.query(xyz(*loc(r,c)),distance_upper_bound=2*np.sin(20/(2*R)),workers=3)[0];di=np.where(np.isfinite(ch),2*R*np.arcsin(np.minimum(1,ch/2)),1e6)
coast={};terrain={}
for name,arr in [('D',D),('E',E),('F',F)]:
 v=arr[L].astype(float);coast[name]={}
 for lim in [5,10,20]:
  q=di<=lim;coast[name][str(lim)]={'land_cells':int(q.sum()),'lowland_<=300m':int((v[q]<=300).sum()),'median_height_m':float(np.median(v[q])),'p95_height_m':float(np.percentile(v[q],95))}
 terrain[name]={'min_land_m':float(v.min()),'max_land_m':float(v.max()),'mean_land_m':float(v.mean()),'p50_land_m':float(np.percentile(v,50)),'p95_land_m':float(np.percentile(v,95)),'over1000m':int((v>=1000).sum()),'over3000m':int((v>=3000).sum()),'over6000m':int((v>=6000).sum())}
# Coarse scale connected topographic relief proxy: land-only 5x5 means & local 3x3 contrast.
def coarse(arr):
 b=np.where(L,arr,0).reshape(300,5,600,5).sum((1,3));l=L.reshape(300,5,600,5).sum((1,3));return b/np.maximum(l,1),l>0
coarse_diag={}
for name,arr in [('D',D),('E',E),('F',F)]:
 c,m=coarse(arr);k=np.ones((3,3));k[1,1]=0
 cv=lambda a: ndimage.convolve(np.pad(np.pad(a,((1,1),(0,0)),mode='edge'),((0,0),(1,1)),mode='wrap'),k,mode='constant')[1:-1,1:-1]
 n=cv(m.astype(float));avg=cv(c*m)/np.maximum(n,1);an=c-avg;q=m&(n>=6)
 # ridge and trough contrast not actual channels or erosion
 coarse_diag[name]={'cells_eval':int(q.sum()),'ridge_local_mean_difference_ge150m':int((q&(an>=150)).sum()),'trough_local_mean_difference_le-150m':int((q&(an<=-150)).sum()),'contrast_p95_absolute_m':float(np.percentile(abs(an[q]),95)),'coarse_height_max_m':float(c.max())}
by={}
for s in sites:
 s=dict(s);i=s['native_cell_id'];s['F_height_m']=int(F.ravel()[i]) if L.ravel()[i] else None;s['F_minus_D_height_m']=(s['F_height_m']-s['D_height_m']) if s['F_height_m'] is not None else None;s['F_protected']=bool(A.ravel()[i]);by.setdefault(s['group'],{})[s['role']]=s
def checks(ss,k):
 c,h,i=ss['coastal'],ss['highland'],ss.get('interior',ss.get('opposite_coastal'));cv,hv,iv=[r[k] for r in [c,h,i]]
 return {'coastal_lowland_and_distance':None if cv is None else cv<=300 and c['D_coastline_distance_km']<=20,'highland_minus_coast_ge150':None if None in (hv,cv) else hv-cv>=150,'highland_minus_interior_ge100':None if None in (hv,iv) else hv-iv>=100,'highland_highest':None if None in (cv,hv,iv) else hv>max(cv,iv)}
grp=[{'group':g,'sites':ss,'D':checks(ss,'D_height_m'),'E':checks(ss,'E_height_m'),'F':checks(ss,'F_height_m')} for g,ss in by.items()]
gt={k:{c:{'pass':sum(g[k][c] is True for g in grp),'valid':sum(g[k][c] is not None for g in grp)} for c in grp[0][k]} for k in ['D','E','F']}
out={'status':'global continuous F terrain candidate, not geographic or hydraulic adoption','F_native_sha256':hsh(F),'F_from_D_sha256':sha(P/'F-from-D-height-patch.npz'),'F_from_C_sha256':sha(P/'F-from-C-height-patch.npz'),'F_patch_cell_count':len(patch['cell_id']),'F_changed_land_fraction':float(changed.sum()/L.sum()),'changed_area_km2':float(changed.sum()*4*np.pi*R*R/(H*W)),'F_water_unchanged':True,'land_count':int(L.sum()),'water_count':int((~L).sum()),'territorial_atlas_sha256':hsh(owner),'protected_cells_exact':int(A.sum()),'hubs_fixed':len(hi),'L_D_corrections_fixed':[len(lp['cell_id']),len(dp['cell_id'])],'global_peak_fixed':int((D==D.max()).sum()),'native_edge_count':count,'independent_slope_budget_violations':violation,'independent_worsened_above25':worsened,'global_grades_percent':gs,'changed_edge_grades_percent':ls,'top_global_F_grade_edges':sorted(topedges,key=lambda x:-x['F_grade_percent'])[:10],'coastal_height_audit':coast,'terrain_stats':terrain,'coarse_relief_proxy':coarse_diag,'fixed_role_gate_totals':gt,'groups':grp,'slope_projection_report':json.load(open(WORK/'project.log'))}
(P/'F-review.json').write_text(json.dumps(out,indent=2)+"\n")
print({k:v for k,v in out.items() if k not in ['groups','top_global_F_grade_edges']})
