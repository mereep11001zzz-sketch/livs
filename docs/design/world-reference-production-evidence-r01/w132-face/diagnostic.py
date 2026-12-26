"""Synthetic local interface, dimensionless—not biological or production geometry."""
from pathlib import Path
import numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).resolve().parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if Path(font).exists():font_manager.fontManager.addfont(font);plt.rcParams['font.family']='Noto Sans CJK JP'
# domain x coordinate tangent to margin, y across attachment; reference surface z gentle paraboloid.
# feature width 1, height .22 dimensionless unit, attachment y=+-1.
def surface(x,y,mode):
 base=.07*x*x+.08*y*y
 amp=.22*(1-.3*x*x)
 if mode=='pasted': return base+amp*(abs(y)<=1)
 if mode=='crease':return base+amp*np.maximum(1-abs(y),0)
 if mode=='connected':return base+amp*np.maximum(1-y*y,0)**3
 if mode=='inverted':return base-amp*np.maximum(1-y*y,0)**3
 raise ValueError(mode)
def measure(mode):
 eps=1e-4; xs=np.linspace(-.8,.8,17)
 seams=[]
 for s in [-1,1]:
  y=s
  # extrapolate one-sided trace to seam; compare independent finite differences each side.
  vm=surface(xs,y-eps,mode); vp=surface(xs,y+eps,mode)
  dm=(vm-surface(xs,y-2*eps,mode))/eps; dp=(surface(xs,y+2*eps,mode)-vp)/eps
  km=(vm-2*surface(xs,y-2*eps,mode)+surface(xs,y-3*eps,mode))/eps**2
  kp=(surface(xs,y+3*eps,mode)-2*surface(xs,y+2*eps,mode)+vp)/eps**2
  seams.append([np.max(abs((vm+dm*eps)-(vp-dp*eps))),np.max(abs(dm-dp)),np.max(abs(km-kp))])
 a=np.max(seams,axis=0)
 crest=float(surface(0,0,mode)-.0)
 # thresholds synthetic dimensionless only
 gates={'C0_trace':float(a[0])<.001,'C1_slope':float(a[1])<.002,'C2_curvature':float(a[2])<.02,'positive_feature':crest>.1}
 return dict(trace_gap=float(a[0]),slope_jump=float(a[1]),curvature_jump=float(a[2]),center_relief=crest,gates=gates,pass_all=all(gates.values()))
modes=['pasted','crease','connected','inverted'];r={m:measure(m) for m in modes}
assert r['connected']['pass_all'] and not any(r[m]['pass_all'] for m in modes if m!='connected')
assert not r['pasted']['gates']['C0_trace'] and not r['crease']['gates']['C1_slope'] and not r['inverted']['gates']['positive_feature']
y=np.linspace(-1.6,1.6,321);x=np.linspace(-.85,.85,121);X,Y=np.meshgrid(x,y)
fig=plt.figure(figsize=(13,9),layout='constrained')
titles=['A：段差貼り付け','B：境界だけつなぐ','C：曲率まで接続','D：凹凸の向き逆']
for i,m in enumerate(modes):
 ax=fig.add_subplot(2,4,i+1,projection='3d');Z=surface(X,Y,m)
 ax.plot_surface(X,Y,Z,cmap='cividis',linewidth=0,vmin=-.25,vmax=.44);ax.view_init(28,-55);ax.set_zlim(-.25,.45);ax.set_title(titles[i]);ax.set_xticks([]);ax.set_yticks([]);ax.set_zticks([])
 ax=fig.add_subplot(2,4,i+5)
 for j,xx in enumerate([-.7,0,.7]): ax.plot(y,surface(xx,y,m),label=f'x={xx:.1f}',lw=2 if xx==0 else 1,alpha=1 if xx==0 else .55)
 ax.axvline(-1,ls='--',color='gray');ax.axvline(1,ls='--',color='gray');ax.set_ylim(-.25,.45);ax.set_title('合格' if r[m]['pass_all'] else '不合格：'+','.join(k.split('_')[0] for k,v in r[m]['gates'].items() if not v));ax.set_xlabel('接続面を横切る y');ax.grid(alpha=.2)
 if i==0:ax.set_ylabel('断面の高さ z');ax.legend(fontsize=8)
fig.suptitle('WORLD132｜局所曲面の比較治具（非人体／無次元）\n外側の輪郭・高さだけでなく、境界の接線・曲率・凹凸の正負を分離',fontsize=16)
fig.savefig(P/'WORLD132-face-interface.png',dpi=140);plt.close(fig)
(P/'diagnostic-results.json').write_text(json.dumps({'status':'artificial_nonhuman_only','epsilon':1e-4,'seam_samples_per_side':17,'thresholds':{'trace_gap':.001,'slope_jump':.002,'curvature_jump':.02,'crest_min':.1},'cases':r,'expected_pass':['connected'],'negative':['pasted','crease','inverted'],'human_visual_pass':False},indent=2)+'\n')
print(r)
