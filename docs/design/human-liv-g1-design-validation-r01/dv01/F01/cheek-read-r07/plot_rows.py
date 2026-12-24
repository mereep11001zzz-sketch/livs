"""Half-profile diagrams and selected rows from the matched numerical traces."""
from pathlib import Path
import csv
import numpy as np
from matplotlib import use
use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties


jp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
assert Path('edges-06.csv').read_bytes()==Path('edges-07.csv').read_bytes()
edges=list(csv.DictReader(Path('edges-07.csv').open()))
d=np.load('r07.npz',allow_pickle=False)
b=np.load('r06.npz',allow_pickle=False)
U=d['R']+174.5
V=d['V']
Y=d['Y']
X=d['X']
Z=d['Z']
F=d['F']
counts=d['count']
lateral=(abs(d['R'])>=40.)
for label in ('Y','F','X','Z','count'):
    assert np.array_equal(b[label][:,lateral],d[label][:,lateral],equal_nan=True),label
with open('half-profiles.csv','w') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['screen','V','U','count','X_mm','Z_mm','Y_first','Y_second','Y_third','Y_fourth','first_triangle'])
    for y in [189.2,192.,193.,194.,194.5,195.,195.5,196.,196.5,197.,198.,216.4]:
        j=int(np.where(V==y)[0][0])
        for side,s in [('left',-1),('right',1)]:
            for k in np.where(s*d['R']>=40.)[0][::s]:
                if counts[j,k]==0:continue
                nums=['' if np.isnan(q) else f'{q:.6f}' for q in [X[j,k],Z[j,k],*Y[j,k]]]
                writer.writerow([side,y,f'{U[k]:.2f}',counts[j,k],*nums,F[j,k,0]])
fig,axs=plt.subplots(3,2,figsize=(12.6,9.5),sharex='col',sharey=True)
fig.subplots_adjust(left=.075,right=.975,top=.824,bottom=.11,hspace=.24,wspace=.081)
bg='#fbfbf8'
ink='#27344a'
accent='#bd5536'
light='#63848a'
fig.patch.set_facecolor(bg)
fig.text(.074,.95,'F01    頬の手前の面が途切れ、奥の耳が見える位置',size=17,color=ink,fontproperties=jp)
fig.text(.074,.913,'同じ原画角で第6稿と第7稿の交点・三角形IDが一致。画面中央側から耳へ向かう順で、左の横軸はUが減少する。',fontproperties=jp,color=ink,size=10)
fig.text(.074,.882,'紺は最初の交点、灰緑はさらに奥の3交点まで。橙は投影上の手前の2面が消える境界。背景へ抜ける点は含めない。',fontproperties=jp,color=ink,size=10)
for r,y in enumerate([189.2,195.,216.4]):
    j=int(np.where(V==y)[0][0])
    for c,(side,s) in enumerate([('left',-1),('right',1)]):
        ax=axs[r,c]
        ax.set_facecolor(bg)
        ax.set_xlim(*(174.5+s*np.array([46.,79.])))
        ax.set_ylim(-10.,140.)
        ax.grid(visible=True,axis='both',lw=.55,color='#cdd7d7',alpha=.7)
        ax.spines[['top','left','right','bottom']].set_visible(False)
        ax.tick_params(length=0,pad=4,labelsize=9)
        if c==0:ax.set_ylabel('Y   /   mm',fontsize=9)
        if r==0:ax.set_title(['画面左    本人の右','画面右    本人の左'][c],fontsize=11,pad=8,color=ink,fontproperties=jp)
        if r==2:ax.set_xlabel('U   /   px',fontsize=10)
        part=np.flatnonzero((s*d['R']>=46)&(s*d['R']<=79))[::s]
        for layer in (3,2,1,0):
            a=U[part]
            q=Y[j,part,layer].copy()
            # Break at depth jumps rather than draw an artificial wall.
            q[np.where(abs(np.diff(q))>6.)[0]+1]=np.nan
            ax.plot(a,q,color=(ink if layer==0 else light),lw=(1.9 if layer==0 else .9),
                    alpha=(1. if layer==0 else .62),zorder=(4 if layer==0 else 2))
        events=[q for q in edges if float(q['V'])==y and q['screen']==side]
        for row in events:
            x=float(row['U'])
            top=float(row['tangent_Y'])
            under=float(row['revealed_Y'])
            ax.plot([x,x],[under,top],lw=1.4,ls=':',color=accent,zorder=5)
            ax.scatter([x,x],[top,under],s=20,c=accent,edgecolor='none',zorder=6)
        ax.text(.03,.10,'V = '+str(y),fontsize=10,transform=ax.transAxes,color=ink)
        v='  /  '.join(f"{float(q['U']):.5f}" for q in events)
        ax.text(.975,.85,'U = '+v,fontsize=10,ha='right',transform=ax.transAxes,color=accent)
fig.text(.074,.038,'多重の境界は両方を表記。小数はメッシュ上の位置確認用で、原画から同じ精度で読めることを示さない。視点上の境界と解剖上の耳の付着位置は区別する。',fontproperties=jp,size=9,color=ink)
fig.savefig('profiles.png',dpi=112)
