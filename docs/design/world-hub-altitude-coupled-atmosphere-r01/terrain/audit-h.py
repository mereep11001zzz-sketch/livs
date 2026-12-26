import numpy as np,json,pathlib,hashlib
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path('../w118-recovered/terrain-base');B=pathlib.Path('../w119-terrain-k5/work');H,W=1500,3000;R=1250000.
D=np.fromfile(P/'D-z.bin','i2').reshape(H,W);K=np.fromfile(B/'K.bin','i2').reshape(H,W);L=np.fromfile(B/'land.bin','u1').reshape(H,W).astype(bool);A=np.fromfile(B/'anchor.bin','u1').reshape(H,W).astype(bool);acc=np.fromfile('../w119-ecology-work/K5/K-acc.bin','i4').reshape(H,W)
owner=np.load('../w118-recovered/ecology-source/territorial-allocation-candidate.npz');print('territory keys',owner.files)
rows=json.load(open('hub-screen-ledger.json'));ids=np.array([x['cell_id'] for x in rows]);hubmask=np.zeros_like(L);hubmask.ravel()[ids]=True;river=L&(acc>=1000)&~hubmask
sites=json.load(open('../w118-recovered/ecology-source/fixed-geometry-sites.json'))['sites']
arr={'K5':K,**{n:np.fromfile(n+'/K.bin','i2').reshape(H,W) for n in ['H1','H2','Hmix','Hstrict']}}
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();sha_file=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(r,c,rr,cc):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(r,c)-xyz(rr,cc),axis=-1)/2))
stats={};r0,c0=np.where(L);viol={n:0 for n in arr};count=0;over={n:0 for n in arr}
for dr,dc in [(0,1),(1,0),(1,1),(1,-1)]:
 r1=r0+dr;c1=(c0+dc)%W;ok=r1<H;r,c,rr,cc=r0[ok],c0[ok],r1[ok],c1[ok];ok=L[rr,cc]
 if dr and dc:ok&=L[r,cc]&L[rr,c]
 r,c,rr,cc=r[ok],c[ok],rr[ok],cc[ok];ds=dist(r,c,rr,cc);count+=len(r);base=np.abs(D[r,c].astype(int)-D[rr,cc]);budget=np.floor(.25*ds+1e-7)
 for n,Z in arr.items():
  d=np.abs(Z[r,c].astype(int)-Z[rr,cc]);viol[n]+=int((d>np.maximum(base,budget)).sum());over[n]+=int((d/ds>.25).sum())
assert count==6586196 and all(x==0 for x in viol.values())
for n,Z in arr.items():
 delta=Z.astype(int)-K;changed=np.flatnonzero(delta.ravel()!=0).astype('i4')
 if n!='K5':
  path=pathlib.Path(n)/'height-patch-from-K5.npz';np.savez_compressed(path,cell_id=changed,height_m=Z.ravel()[changed]);re=K.copy();re.ravel()[changed]=Z.ravel()[changed];assert np.array_equal(re,Z)
  assert np.array_equal(Z[~L],K[~L]) and np.array_equal(Z[A&~hubmask],K[A&~hubmask]) and np.array_equal(Z[river],K[river])
  selected=np.array([x['screened'] and (n!='Hstrict' or x['K5_min_exit_pct']>6) for x in rows]);assert np.all(delta.ravel()[ids[~selected]]==0)
  if n=='Hstrict':assert np.all(delta.ravel()[ids[np.array([x['K5_min_exit_pct'] is not None and x['K5_min_exit_pct']<=6 for x in rows])]]==0)
 for row in rows:
  i=row['cell_id'];r,c=divmod(i,W);grades=[]
  for dr,dc in [(0,1),(0,-1),(1,0),(-1,0)]:
   a,b=r+dr,(c+dc)%W
   if 0<=a<H and L[a,b]:grades.append(abs(int(Z[r,c])-int(Z[a,b]))/float(dist(r,c,a,b))*100)
  row[n]={'height_m':int(Z[r,c]),'delta_K5_m':int(delta[r,c]),'min_any_land_exit_pct':min(grades) if grades else None,'max_exit_pct':max(grades) if grades else None}
 g=[row[n]['min_any_land_exit_pct'] for row in rows];stats[n]={'sha256':sha(Z),'changed_cells_from_K5':len(changed),'changed_hubs':int((delta.ravel()[ids]!=0).sum()),'hub_delta_minmax_m':[int(delta.ravel()[ids].min()),int(delta.ravel()[ids].max())],'global_edge_count':count,'global_slope_violations':viol[n],'global_grade_over25':over[n],'all_hub_exit_le6':sum(x is not None and x<=6 for x in g),'all_hub_exit_6to12':sum(x is not None and 6<x<=12 for x in g),'all_hub_exit_gt12':sum(x is not None and x>12 for x in g),'isolated':g.count(None),'fixed36_native_height_changed':sum(int(delta.ravel()[s['native_cell_id']]!=0) for s in sites),'water_exact':True,'nonhub_anchors_exact':True,'nonhub_major_catchment_exact':True}
 if n!='K5':stats[n]['patch_sha256']=sha_file(path)
# Compare fixed 36 geographic roles exactly.
groups={}
for s in sites:
 i=s['native_cell_id'];groups.setdefault(s['group'],{})[s['role']]={n:int(Z.ravel()[i]) if L.ravel()[i] else None for n,Z in arr.items()}|{'coast_distance_km':s['D_coastline_distance_km']}
for n in arr:
 m=[0]*4;v=[0]*4
 for s in groups.values():
  c,h,i=s['coastal'],s['highland'],s.get('interior',s.get('opposite_coastal'));cv,hv,iv=c[n],h[n],i[n]
  k=[None if cv is None else cv<=300 and c['coast_distance_km']<=20,None if None in (cv,hv) else hv-cv>=150,None if None in (hv,iv) else hv-iv>=100,None if None in (cv,hv,iv) else hv>max(cv,iv)]
  for j,x in enumerate(k):v[j]+=x is not None;m[j]+=x is True
 stats[n]['fixed36_role_gates']={'pass':m,'valid':v}
pathlib.Path('hub-candidate-ledger.json').write_text(json.dumps(rows,indent=2));pathlib.Path('H-review.json').write_text(json.dumps({'status':'alternatives not adopted','stats':stats,'fixed36_groups':groups},indent=2))
print(json.dumps(stats,indent=2))
# Comparative hub sample: worst absolute Hstrict height change, plus protected approach cases.
s=[x for x in rows if x['screened'] and x['K5_min_exit_pct']>6];cases=sorted([x for x in s if x['mixed_method']=='H1'],key=lambda x:-abs(x['Hstrict']['delta_K5_m']))[:2]+sorted([x for x in s if x['mixed_method']=='H2'],key=lambda x:-x['K5_min_exit_pct'])[:2]
fig,axs=plt.subplots(4,4,figsize=(12.5,12));cmap=plt.get_cmap('terrain').copy();cmap.set_bad('#c9d9e4')
for q,row in enumerate(cases):
 r,c=divmod(row['cell_id'],W);rr,cc0=np.mgrid[max(0,r-5):min(H,r+6),c-5:c+6];cc=cc0%W;m=L[rr,cc];mn=min(np.min(z[rr[m],cc[m]]) for z in arr.values());mx=max(np.max(z[rr[m],cc[m]]) for z in arr.values());mx=max(mx,mn+10)
 for a,n in zip(axs[q],['K5','H1','H2','Hstrict']):
  Z=arr[n];im=a.imshow(np.ma.array(Z[rr,cc],mask=~m),cmap=cmap,vmin=mn,vmax=mx);a.scatter(5,r-max(0,r-5),facecolors='none',edgecolors='red',s=70);g=row[n]['min_any_land_exit_pct'];a.set_title(f"{row['hub_id']} {n}\n{row[n]['height_m']}m | min exit {g:.1f}%",fontsize=9);a.set_xticks([]);a.set_yticks([]);fig.colorbar(im,ax=a,shrink=.65)
fig.suptitle('WORLD120 | Local hub terrain alternatives (actual native cells; no facility approval)');fig.tight_layout();fig.savefig('LIVS-WORLD120-hub-comparison.png',dpi=140);plt.close(fig)
