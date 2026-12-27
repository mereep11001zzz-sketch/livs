from pathlib import Path
import json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
# Diagnostic dimensions taken from W134 old artificial section, not an actual human.
a,b=374.27/2,299.42/2
n=4096
t=np.linspace(0,2*np.pi,n,endpoint=False)
def outline(d):return np.column_stack((a*np.cos(t), b*np.sin(t)+d*np.cos(t)**2))
def metrics(p):
 q=np.roll(p,-1,axis=0); c=p[:,0]*q[:,1]-p[:,1]*q[:,0]; A=c.sum()/2
 centroid=((p+q)*c[:,None]).sum(axis=0)/(6*A)
 return dict(width_mm=float(np.ptp(p[:,0])),depth_mm=float(np.ptp(p[:,1])),perimeter_mm=float(np.linalg.norm(q-p,axis=1).sum()),area_mm2=float(A),centroid_mm=centroid.tolist())
points={name:outline(d) for name,d in [('A',45),('B',-45),('ellipse',0)]}
ms={k:metrics(p) for k,p in points.items()}
checks={k:bool(abs(ms['A'][k]-ms['B'][k])<1e-8) for k in ['width_mm','depth_mm','perimeter_mm','area_mm2']}
checks['different_centroid']=bool(abs(ms['A']['centroid_mm'][1]-ms['B']['centroid_mm'][1])>20)
checks['both_exact_extents']=bool(abs(ms['A']['width_mm']-374.27)<1e-8 and abs(ms['A']['depth_mm']-299.42)<1e-8)
assert all(checks.values())
fig,axs=plt.subplots(1,2,figsize=(10,5),layout='constrained')
for nm,p in points.items():
 if nm=='ellipse': axs[0].plot(*p.T,label=nm,color='#999999',ls=':');continue
 col={'A':'#2170a0','B':'#c05237'}[nm]
 axs[0].plot(*p.T,label=nm,color=col,lw=2);axs[0].scatter(*ms[nm]['centroid_mm'],color=col,s=65,marker='+')
 axs[1].plot(p[:,0],p[:,1],label=nm,color=col,lw=2);axs[1].scatter(*ms[nm]['centroid_mm'],color=col,s=65,marker='+')
for ax in axs:
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlabel('Left–right (mm)');ax.set_ylabel('Anterior–posterior (mm)');ax.legend(loc='upper right',fontsize=9)
axs[0].set_title('Same width and depth');axs[1].set_title('A and B: same area and perimeter; different centre')
fig.suptitle('LIVS WORLD135 | Why dimensions alone cannot determine anatomy\nSynthetic diagnostic; not a human scan')
fig.savefig(P/'WORLD135-shape-ambiguity.png',dpi=150)
(P/'shape-identifiability.json').write_text(json.dumps(dict(scope='Synthetic section; width/depth from W134 artificial M at 1015 mm, not anatomical measurement',source='WORLD134 w134-visual/fixed-constraint-results.json',metrics=ms,checks=checks,centroid_separation_mm=abs(ms['A']['centroid_mm'][1]-ms['B']['centroid_mm'][1]),not_verified=['actual human profile','tissue distribution','skin contact','mass/centre of mass']),indent=2)+'\n')
print(ms,checks)
