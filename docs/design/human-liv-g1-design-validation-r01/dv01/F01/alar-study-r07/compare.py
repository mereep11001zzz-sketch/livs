"""Compare observed light, perspective curvature and depth, no texture fitting."""
from pathlib import Path
import csv,os,sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, map_coordinates
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import argparse
jp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
ap=argparse.ArgumentParser()
ap.add_argument('reference',type=Path)
ap.add_argument('gray',type=Path)
ap.add_argument('out',type=Path)
ap.add_argument('variants',nargs='+')
ap.add_argument('--trial-image',type=Path,default=None,help='full D render from the registered camera')
cfg=ap.parse_args()
cfg.out.mkdir(exist_ok=True)
variants=cfg.variants
ref=np.asarray(Image.open(cfg.reference).convert('L')).astype(float)
gray=np.asarray(Image.open(cfg.gray).convert('L')).astype(float)
trial=np.asarray(Image.open(cfg.trial_image).convert('L')).astype(float) if cfg.trial_image else None
if trial is not None:assert trial.shape==gray.shape==(1000,1000) and 'D' in variants
d={v:np.load(v+'/depth.npz',allow_pickle=False) for v in variants}
u,b=d['base']['u'],d['base']['v']
p={v:s['position'] for v,s in d.items()}
k={v:s['curvature'] for v,s in d.items()}
theta={v:np.degrees(s['tangent']) for v,s in d.items()}

def luma(img,y,x,ref=False):
    # Projected image coordinates use the top-left border as the origin.
    xx=x if ref else 500.+2.5*(x-174.5)
    yy=y if ref else 500.+2.5*(y-161.)
    h=1. if ref else 2.5
    ys=yy+h*np.linspace(-.6,.6,5)
    yi,xi=np.meshgrid(ys-.5,xx-.5,indexing='ij')
    return map_coordinates(img,[yi,xi],order=1).mean(axis=0)

def event(a,lo,hi,opt):
    mask=np.flatnonzero((u>=lo)&(u<=hi))
    return mask[opt(a[mask])]

def export(name,rows):
    with (cfg.out/name).open('w') as f:csv.writer(f,lineterminator='\n').writerows(rows)

defs=[['variant','v_px','edge','projected_u','render_x','x_mm','y_front_mm','z_mm','theta_deg','k_per_mm']]
regions=[('left',141.,158.),('right',191.,207.)]
for v in variants:
    for j,y in enumerate(b):
        if not 202<=y<=213:continue
        for side,lo,hi in regions:
            outer=event(abs(theta[v][j]),lo,hi,np.argmax)
            inner_lim=u[outer]
            if side=='left':hi=inner_lim
            else:lo=inner_lim
            bend=event(k[v][j],lo,hi,np.argmax)
            face=event(abs(theta[v][j]),lo,hi,np.argmin)
            for label,i in [('max_slope',outer),('root_bend',bend),('cheek_min_slope',face)]:
                nums=[u[i],500.+(u[i]-174.5)*2.5,*p[v][j,i],theta[v][j,i],k[v][j,i]]
                defs.append([v,y,side+'_'+label]+[f'{x:.6f}' for x in nums])
export('marks.csv',defs)
sample=[['v_px','art_u','render_x','ref_light_8bit','render_light_8bit']+(['D_light_8bit'] if trial is not None else [])+
        [v+'_'+n for v in variants for n in ['X_mm','Y_mm','Z_mm','theta_deg','k_per_mm']]]
for y in (205.,207.,209.,211.,213.):
    j=abs(b-y).argmin()
    a=luma(ref,y,u,True);q=luma(gray,y,u)
    r=luma(trial,y,u) if trial is not None else None
    for i,x in enumerate(u):
        sample.append([f'{value:.6f}' for value in [y,x,500.+(x-174.5)*2.5,a[i],q[i]]]+([f'{r[i]:.6f}'] if r is not None else [])+
            [f'{value:.6f}' for v in variants for value in [*p[v][j,i],theta[v][j,i],k[v][j,i]]])
export('columns.csv',sample)
colors={'base':'#252e44','A':'#168977','B':'#b86c27','C':'#5249ac','D':'#c04c68','E':'#2573b7'}
fig,axes=plt.subplots(4,2,figsize=(13.5,9.7),sharex=True,sharey='row')
fig.subplots_adjust(left=.079,right=.965,top=.89,bottom=.115,hspace=.20,wspace=.04)
fig.patch.set_facecolor('#fbfaf7')
for pos,y in enumerate([207.,209.]):
    j=abs(b-y).argmin()
    axset=axes[:,pos]
    for ax in axset:
        ax.set_facecolor('#fbfaf7')
        ax.grid(visible=True,axis='y',alpha=.27)
        ax.spines[['top','right','left']].set_visible(False)
        ax.spines['bottom'].set_color('#c4c9c8')
        ax.tick_params(length=0,labelsize=9,pad=5)
        for loc in (156.5,196.1):ax.axvline(loc,color='#ba8c33',lw=1.2,ls='--',zorder=0)
        for loc in (146.5,201.3):ax.axvline(loc,color='#668ab2',lw=1.2,ls=':',zorder=0)
        ax.set_xlim(140.,208.)
    axset[0].set_title('V = '+str(int(y))+' px',fontsize=11,pad=9,color='#24334f')
    axset[0].plot(u,luma(ref,y,u,True),color='#985538',lw=1.9,label='art')
    axset[0].plot(u,luma(gray,y,u),color='#252e44',lw=1.9,label='06')
    if trial is not None:
        axset[0].plot(u,luma(trial,y,u),color=colors['D'],lw=1.7,label='D')
    for v in variants:
        for ax,values in zip(axset[1:],(p[v][j,:,1],abs(theta[v][j]),k[v][j])):
            ax.plot(u,values,color=colors[v],lw=2 if v=='base' else 1.65,label='06' if v=='base' else v)
    axset[2].set_ylim(-4.,83.)
    axset[3].set_ylim(-.62,1.02)
    axset[-1].set_xlabel('U  /  px',fontsize=9)
for n,lab in enumerate(['明るさ  /  8 bit','前後 Y  /  mm','傾斜の絶対値  /  °','符号付き曲率  /  (1/mm)']):
    axes[n,0].set_ylabel(lab,fontproperties=jp,fontsize=10,labelpad=10)
for i in (0,1):
    axes[i,0].legend(frameon=False,loc='upper left',bbox_to_anchor=(.001,.51 if i==0 else 1.),ncol=1,fontsize=8)
fig.text(.078,.955,'F01   鼻翼の丸みと頬への折り返し',fontproperties=jp,size=17,color='#1e2d45')
desc='原画（茶）と第6稿' + ('、候補D' if trial is not None else '')
fig.text(.078,.922,'上段は'+desc+'の輝度。下3段は同じ画角の体表。破線は原画の鼻翼外端、点線は第6稿の頬寄りの目視位置。',fontproperties=jp,size=10,color='#506174')
fig.text(.078,.049,'原画の登録座標で同じ画素列を通り、各Uで最前面の奥行を取得。傾斜・曲率は横方向にσ 0.6 pxで平滑化した投影断面の推定。光の反転と肌色の差は幾何に含めない。',fontproperties=jp,size=9,color='#506174')
fig.savefig(cfg.out/'sections.png',dpi=104)
