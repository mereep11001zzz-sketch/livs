"""Design-only synthetic section reference reconstruction probe.
No human, external model or game assets. Geometry in mm.
A/B/C matched sparse silhouette observations; held-out angular views/sections."""
from pathlib import Path
import numpy as np, json, hashlib, csv, math
P=Path(__file__).resolve().parent
N=720
theta=np.linspace(0,2*np.pi,N,endpoint=False)
zvalues=np.arange(0,121,10,dtype=float)
views=np.deg2rad([0,90,45])
held=np.deg2rad([25,65,115,150])
def truth(z,shape):
    t=z/120
    center=np.array([5+7*np.sin(2*np.pi*t),-3+4*t])
    a=26+7*np.sin(np.pi*t); b=15+3*np.cos(2*np.pi*t)
    ang=np.deg2rad(12+32*t)
    rot=np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])
    if shape=='ellipse':
        perturb=np.ones(theta.shape)
    else: # unknown local plane/indentation/conavity; ellipse cannot capture detail
        perturb=1+.13*np.cos(3*theta+.35)+.09*np.sin(5*theta-.8)
    return center+(np.stack([a*np.cos(theta)*perturb,b*np.sin(theta)*perturb],axis=1)@rot.T)
def supports(points,view):
    d=np.array([np.cos(view),np.sin(view)])
    p=points@d
    return np.min(p),np.max(p)
def reconstruct(points,mode):
    count={'A-front-only':1,'B-front-side':2,'C-front-side-oblique':3}[mode]
    obs=np.array([supports(points,a) for a in views[:count]])
    centerx,wx=(obs[0,1]+obs[0,0])/2,(obs[0,1]-obs[0,0])/2
    # A has no second observation: explicitly assume 0.60 aspect and zero depth center.
    if count==1: centery,wy=0.,.60*wx
    else: centery,wy=(obs[1,1]+obs[1,0])/2,(obs[1,1]-obs[1,0])/2
    xy=0.
    if count==3:
        w=(obs[2,1]-obs[2,0])/2
        xy=w*w-(wx*wx+wy*wy)/2
    Q=np.array([[wx*wx,xy],[xy,wy*wy]])
    e,V=np.linalg.eigh(Q)
    if np.min(e)<=0: raise ValueError('inconsistent ellipse support')
    root=V@np.diag(np.sqrt(e))@V.T
    return np.array([centerx,centery])+np.stack([np.cos(theta),np.sin(theta)],axis=1)@root
def held_error(a,b):
    return max(abs(x-y) for v in held for x,y in zip(supports(a,v),supports(b,v)))
def contour_error(a,b):
    # sampled symmetric Hausdorff distance only, not exact continuous surface
    d=np.linalg.norm(a[:,None,:]-b[None,:,:],axis=2)
    return max(d.min(axis=1).max(),d.min(axis=0).max())
rows=[]
for shape in ('ellipse','irregular'):
    for z in zvalues:
        q=truth(z,shape)
        for mode in ('A-front-only','B-front-side','C-front-side-oblique'):
            p=reconstruct(q,mode)
            rows.append({'shape':shape,'station_mm':int(z),'method':mode,
              'heldout_support_max_error_mm':held_error(q,p),
              'section_sampled_Hausdorff_mm':contour_error(q,p)})
def group(shape,mode,key):
    return [r[key] for r in rows if r['shape']==shape and r['method']==mode]
results=[]
for shape in ('ellipse','irregular'):
 for mode in ('A-front-only','B-front-side','C-front-side-oblique'):
    a=group(shape,mode,'heldout_support_max_error_mm')
    b=group(shape,mode,'section_sampled_Hausdorff_mm')
    results.append({'shape':shape,'method':mode,'n':len(a),'max_support_mm':max(a),'mean_support_mm':float(np.mean(a)),'max_Hausdorff_mm':max(b),'mean_Hausdorff_mm':float(np.mean(b))})
checks=[]
def ck(name,value):
    checks.append({'name':name,'pass':bool(value)})
    assert value,name
E=[r for r in results if r['shape']=='ellipse']; I=[r for r in results if r['shape']=='irregular']
ck('C support ellipse <=0.01mm',E[2]['max_support_mm']<.01)
ck('C sampled contour ellipse <=0.20mm',E[2]['max_Hausdorff_mm']<.2)
ck('B improves A on average',E[1]['mean_support_mm']<E[0]['mean_support_mm'])
ck('C improves B on average',E[2]['mean_support_mm']<E[1]['mean_support_mm'])
ck('C not proof for irregular contour',I[2]['max_Hausdorff_mm']>2)
# independent negative examples: same front projection, wrong other-view, reflected oblique orientation, units error
q=truth(60,'ellipse');a=reconstruct(q,'A-front-only');c=reconstruct(q,'C-front-side-oblique')
ck('front silhouette match alone rejected', max(abs(x-y) for x,y in zip(supports(q,0),supports(a,0)))<.01 and held_error(q,a)>1)
mirror=c.copy();mirror[:,1]=2*mirror[:,1].mean()-mirror[:,1]
ck('reflection detected by unseen support',held_error(q,mirror)>1)
ck('wrong mm/m scale rejected',held_error(q,c/1000)>1)
ck('all known unknown irregular not declared passed',I[2]['max_Hausdorff_mm']>2)
with open(P/'reconstruction-sections.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out={'status':'synthetic_design_diagnostic_only_no_human','unit':'mm','stations':len(zvalues),'sampled_pts_per_section':N,'observed_views_deg':[0,90,45],'heldout_views_deg':[25,65,115,150], 'checks':checks,'summary':results,
'limits':['exact analytic support samples; no lens, pose, occlusion, scanner noise, skin or bones','ellipse calibration not generic shape reconstruction','heldout view cannot resolve all concavity; cross-section reference required','proposed numeric thresholds apply to this known synthetic fixture only; no anatomical quality or human model acceptance']}
(P/'reconstruction-probe-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams['font.family']='Noto Sans CJK JP'
 fig,axs=plt.subplots(2,3,figsize=(12,7),layout='constrained')
 colors=['#B85E3C','#527A87','#32805C']
 for i,shape in enumerate(('ellipse','irregular')):
  q=truth(60,shape)
  for j,mode in enumerate(('A-front-only','B-front-side','C-front-side-oblique')):
   ax=axs[i,j];p=reconstruct(q,mode)
   for pts,col,ls,lbl in [(q,'#273948','-','伏せた真の断面'),(p,colors[j],'--','再構成')]:
    pp=np.vstack([pts,pts[:1]]);ax.plot(pp[:,0],pp[:,1],color=col,ls=ls,lw=2,label=lbl)
   ax.set_aspect('equal');ax.set_xlim(-40,48);ax.set_ylim(-40,40);ax.grid(alpha=.2)
   ax.set_title(['A 正面のみ','B 正面＋側面','C 正面＋側面＋斜め'][j]+'\n'+('楕円治具' if i==0 else '非楕円治具')+f'｜断面差 {contour_error(q,p):.2f}mm')
   ax.set_xlabel('横 mm');ax.set_ylabel('奥行 mm')
   if i==0 and j==0:ax.legend(loc='upper left',fontsize=8)
 fig.suptitle('WORLD132｜多方向資料からの断面復元・人工治具（人体ではない）',fontsize=18)
 fig.savefig(P/'WORLD132-reference-reconstruction.png',dpi=150)
