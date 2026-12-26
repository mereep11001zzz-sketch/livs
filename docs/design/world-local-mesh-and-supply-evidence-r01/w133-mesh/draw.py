"""Measured geometry cross-sections, no simulated human rendering."""
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv,json
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
r=list(csv.DictReader(open(P/'profiles.csv')));r+=list(csv.DictReader(open(P/'C-profiles.csv')));a=list(csv.DictReader(open(P/'area-profiles.csv')));seam=json.load(open(P/'seam-results.json'))
s=np.load(P.parent/'w132-body/parallel/field-local.npz');f=s['pelvis_3_f']
colors={'M':'#444B54','A':'#C47445','B':'#247F71','C':'#4265A1'}
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
for m in 'MABC':
 p=[x for x in r if x['candidate']==('A' if m=='M' else m)]
 x=[float(t['z_mm']) for t in p];y=[float(t['old_width_mm' if m=='M' else 'width_mm']) for t in p]
 axs[0,0].plot(x,y,label=m,color=colors[m]); q=[x for x in a if x['candidate']==m]
 axs[0,1].plot([float(t['height_mm']) for t in q],[10000*float(t['area_m2']) for t in q],label=m,color=colors[m])
 v=s['pelvis_3_v'] if m=='M' else np.load(P/f'candidate-{m}.npz')['pelvis_3_v']
 h=.9805;tri=v[f];z=tri[:,:,2];sel=(z.min(1)<h)&(z.max(1)>h);tri=tri[sel];z=z[sel];ep=np.zeros((len(tri),2,2));c=np.zeros(len(tri),int)
 for i,j in [(0,1),(1,2),(2,0)]:
  ix=np.where((z[:,i]<h)!=(z[:,j]<h))[0];t=(h-z[ix,i])/(z[ix,j]-z[ix,i]);ep[ix,c[ix]]=tri[ix,i,:2]+t[:,None]*(tri[ix,j,:2]-tri[ix,i,:2]);c[ix]+=1
 from matplotlib.collections import LineCollection
 axs[1,0].add_collection(LineCollection(ep*1000,colors=colors[m],linewidths=1.5,label=m));axs[1,0].autoscale()
 heights=[950,1015,1080];y=[seam[m]['seam_angles'][str(h/1000)]['max_deg'] for h in heights]
 axs[1,1].plot(heights,y,'o-',label=m,color=colors[m])
axs[0,0].set(title='骨盤全幅：外側くびれの比較',xlabel='高さ mm',ylabel='幅 mm')
axs[0,1].set(title='外包断面積：Bは旧線形条件と相違',xlabel='高さ mm',ylabel='面積 cm²')
axs[1,0].set(title='実三角形から抽出：高さ980.5mm',xlabel='左右 mm',ylabel='前後 mm',aspect='equal')
axs[1,1].set(title='分岐接続の共有辺最大法線角',xlabel='高さ mm',ylabel='角度 °')
for a in axs.flat:a.legend();a.grid(alpha=.18)
fig.suptitle('WORLD133｜G2a 旧Mと局所立体A/B/C：数値と外観は別判定',fontsize=17)
fig.savefig(P/'WORLD133-profile.png',dpi=130)
