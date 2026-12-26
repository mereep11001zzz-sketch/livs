import sys,pathlib,json,hashlib,numpy as np,matplotlib.pyplot as plt
from scipy.spatial import cKDTree
P=pathlib.Path(__file__).resolve().parent;W,H=3000,1500;R=1250
D=np.fromfile(sys.argv[1],np.int16).reshape(H,W);E=np.fromfile(sys.argv[2],np.int16).reshape(H,W)
t=np.load(sys.argv[3]);land=t['landmask'];water=~land
j=json.load(open(P/'terrain-review.json'));by={}
for s in j['sites']:by.setdefault(s['group'],{})[s['role']]=s
freeze=json.load(open(P/'geometry-freeze.json'))
def point(s,k):return s[k]
def diag(ss,k):
 c,h,i=ss['coastal'],ss['highland'],ss.get('interior',ss.get('opposite_coastal'))
 cv,hv,iv=[point(x,k) for x in [c,h,i]]
 cd,hd,id0=[x['D_coastline_distance_km'] for x in [c,h,i]]
 return {'coastal_lowland_and_distance':None if cv is None else bool(cv<=300 and cd<=20),'ridge_minus_coastal_m':None if None in (cv,hv) else hv-cv,'ridge_minus_interior_m':None if None in (hv,iv) else hv-iv,'highland_coastal_ge150':None if None in (cv,hv) else bool(hv-cv>=150),'highland_interior_ge100':None if None in (iv,hv) else bool(hv-iv>=100),'highland_highest':None if None in (cv,hv,iv) else bool(hv>max(cv,iv)),'inland_distance_ge10':None if 'opposite_coastal' in ss else bool(id0-cd>=10),'opposite_coastal_lowland_and_distance':None if 'opposite_coastal' not in ss or iv is None else bool(iv<=300 and id0<=20)}
g=[{'group':x,'D':diag(ss,'D_height_m'),'E':diag(ss,'E_height_m'),'arithmetic_highland_order_only_not_physical_acceptance':True,'coastal_world_km_fixed':ss['coastal']['D_coastline_distance_km'],'highland_world_km_fixed':ss['highland']['D_coastline_distance_km']} for x,ss in by.items()]
totals={phase:{k:{'true':sum(v[phase][k] is True for v in g),'valid':sum(v[phase][k] is not None for v in g)} for k in g[0][phase] if k in ['coastal_lowland_and_distance','highland_coastal_ge150','highland_interior_ge100','highland_highest','inland_distance_ge10','opposite_coastal_lowland_and_distance']} for phase in ['D','E']}
# Actual changed-edge steepness; model-native geometric proxy, not road grade.
def xyz(ids):
 r,c=np.divmod(ids,W);a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H)
 return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
m=D!=E;edges=[]
for dr,dc in [(1,0),(0,1)]:
 rr,cc=np.nonzero(m|np.roll(m,(-dr,-dc),(0,1)));r2=rr+dr;c2=(cc+dc)%W
 q=r2<H;rr,cc,r2,c2=rr[q],cc[q],r2[q],c2[q];q=land[rr,cc]&land[r2,c2];a=rr[q]*W+cc[q];b=r2[q]*W+c2[q]
 ds=2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(a)-xyz(b),axis=-1)/2))
 db=np.abs(D.ravel()[a].astype(float)-D.ravel()[b])/np.maximum(ds*1000,1)*100
 eb=np.abs(E.ravel()[a].astype(float)-E.ravel()[b])/np.maximum(ds*1000,1)*100
 edges.append(np.c_[a,b,db,eb,ds])
a=np.concatenate(edges);ix=np.argsort(a[:,3])[-10:][::-1];siteids=np.array([s['native_cell_id'] for s in j['sites']]);siteq=xyz(siteids);sth=[]
for i in ix:
 x,y,b,e,d=a[i];x=int(x);y=int(y);q=xyz(np.array([x,y])).mean(0);sidx=int(np.argmin(np.linalg.norm(siteq-q,axis=1)))
 sth.append({'cell_ids':[x,y],'D_heights_m':[int(D.ravel()[x]),int(D.ravel()[y])],'E_heights_m':[int(E.ravel()[x]),int(E.ravel()[y])],'D_grade_percent':b,'E_grade_percent':e,'horizontal_km':d,'nearest_fixed_group':j['sites'][sidx]['group']})
out={'group_checks':g,'totals':totals,'edge_count':len(a),'edge_grade_threshold_counts':{str(v):{'D':int((a[:,2]>v).sum()),'E':int((a[:,3]>v).sum())} for v in [10,20,40,60,100]},'top_10_new_steep_edges':sth,'warning':'Not road grades or confirmed cliffs. Height-only cannot create coast or distinguish identical/mixed coarse cells; rank improvement is not terrain acceptance.'}
(P/'role-and-grade-audit.json').write_text(json.dumps(out,indent=2));print(totals,out['edge_grade_threshold_counts'],sth[0])
# Actual raster panels. Axes use native equal area cell offsets, not exact km.
groups=list(by)
for page in range(3):
 gs=groups[4*page:4*(page+1)]
 fig,axs=plt.subplots(4,3,figsize=(13,13),squeeze=False)
 for k,g0 in enumerate(gs):
  ss=by[g0];ids=np.array([x['native_cell_id'] for x in ss.values()]);rr,cc=np.divmod(ids,W);r0=max(0,rr.min()-35);r1=min(H,rr.max()+36);c0=max(0,cc.min()-35);c1=min(W,cc.max()+36);S=np.s_[r0:r1,c0:c1];mask=land[S];d=D[S];e=E[S];dd=e.astype(float)-d
  top=max(100,np.percentile(np.r_[d[mask],e[mask]],99)); lim=max(100,np.max(abs(dd[mask])))
  for col,A in enumerate([d,e,dd]):
   ax=axs[k,col];cm=plt.get_cmap('terrain' if col<2 else 'RdBu_r').copy();cm.set_bad('#c6d8e5');aa=np.ma.array(A,mask=~mask)
   im=ax.imshow(aa,cmap=cm,vmin=0 if col<2 else -lim,vmax=top if col<2 else lim,interpolation='nearest',aspect='auto')
   for role,s in ss.items():
    r,c=divmod(s['native_cell_id'],W);letter={'coastal':'C','highland':'H','interior':'I','opposite_coastal':'O'}[role];ax.scatter(c-c0,r-r0,s=35,c='white',edgecolors='black',linewidths=.8,zorder=5);ax.text(c-c0+3,r-r0-3,letter,fontsize=8,color='black',bbox=dict(facecolor='white',alpha=.8,pad=.1,edgecolor='none'))
   ax.set_title(g0+' | '+['D original','E candidate','E−D (m)'][col],fontsize=10);ax.set_xticks([]);ax.set_yticks([]);fig.colorbar(im,ax=ax,shrink=.78,pad=.01,format='%.0f')
 fig.suptitle(f'WORLD115 | Actual native terrain candidate E — set {page+1}/3',fontsize=15,y=.995)
 fig.text(.5,.01,'C coast motif • H highland • I interior • O opposite coast | same fixed native cells; water pale blue; no mask or location change',ha='center',fontsize=10)
 fig.tight_layout(rect=(0,.025,1,.98));fig.savefig(P/f'LIVS-WORLD115-terrain-E-{page+1}.png',dpi=125);plt.close(fig)
