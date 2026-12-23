import csv,json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
plt.rcParams['axes.unicode_minus']=False
P=Path(__file__).parent
N=np.load(P/'input/aligned-masks.npz')
R=list(csv.DictReader(open(P/'projection-samples.csv',encoding='utf-8')))
C=json.load(open(P/'audit-result.json'))
BG='#F3F4EE';INK='#203F43';GREEN='#00796F';RED='#BC4B35'
V=[('front-back','A','front','正面'),('front-back','B','back_mirrored_aligned','背面（反転・整列）'),('left-right','A','left','解剖学的左側'),('left-right','B','right_mirrored_aligned','右側（反転・整列）')]
for person,H in [('M01',1800),('F01',1700)]:
 fig,axes=plt.subplots(1,4,figsize=(16,9.8),facecolor=BG)
 for ax,(pair,ab,v,lab) in zip(axes,V):
  m=N[f'{person}_{pair}_{ab}']
  rr=[r for r in R if r['individual']==person and r['view']==v]
  ax.imshow(m.astype(float),extent=[-600,600,-1,H+1],cmap=matplotlib.colors.ListedColormap(['#F8F8F4','#CCD6D0']),aspect='equal',interpolation='nearest')
  for r in rr:
   x=(int(r['col_at_best'])-299.5)*2;z=float(r['z_mm']);v=float(r['clearance_best_mm']);col=GREEN if v>0 else RED
   ax.scatter(x,z,s=21 if v>0 else 90,color=col,marker='o' if v>0 else 'x',linewidths=2,zorder=4)
   if v<0:ax.annotate(r['point_id']+' '+str(int(v))+'mm',(x,z),xytext=(x+35,z+55),color=RED,fontsize=10,weight='bold',arrowprops={'arrowstyle':'->','color':RED})
  n=sum(float(r['clearance_best_mm'])>0 for r in rr)
  off=rr[0]['global_offset_mm']
  ax.set_title(f'{lab}\n{n}/28点  一括横移動 {int(off):+d}mm',fontsize=13,color=INK,pad=12)
  ax.set_ylim(0,1850);ax.set_xlim(-380,380);ax.set_yticks(range(0,1801,200));ax.set_xticks([-300,0,300]);ax.tick_params(labelsize=9,colors=INK);ax.grid(color='#8BAAA6',alpha=.22)
  if ax is axes[0]:ax.set_ylabel('仮身長換算 mm',color=INK)
  else:ax.set_yticklabels([])
  for s in ax.spines.values():s.set_color('#96AEAA')
 js=next(r for r in C['joint_summary'] if r['person']==person)
 fig.suptitle(f'{person}｜旧仮骨点を四面候補の占有マスクへ投影   全4面内 {js["inside_all_four"]}/28点',fontsize=24,color=INK,weight='bold',y=.97)
 fig.text(.5,.05,'緑＝その面の輪郭内のみ。赤＝輪郭外。すべて未確定の旧仮骨点。横の共通移動だけを検査し、骨点・画像・高さ・形状は修正しない。',ha='center',fontsize=13,color=INK)
 fig.text(.5,.021,'同一3D投影・骨の位置・局所形状・素材・採用原画との一致を意味しない。服を含む補完画像。',ha='center',fontsize=12,color=RED)
 fig.tight_layout(rect=(.02,.085,.98,.91));fig.savefig(P/f'{person}-joint-projection.png',dpi=150,facecolor=BG);plt.close(fig)
# Focus on one conflict and the fact uncertainty is enough to alter it.
fig,axs=plt.subplots(1,3,figsize=(15,5.8),facecolor=BG,gridspec_kw={'width_ratios':[1.12,1.5,1.2]})
a=N['F01_front-back_A'];b=N['F01_front-back_B']
ax=axs[0]
mix=np.zeros((*a.shape,3),float);mix[:]=[.96,.96,.93];mix[a & b]=[.73,.83,.79];mix[a&~b]=[.39,.64,.78];mix[~a&b]=[.92,.70,.58]
ax.imshow(mix,extent=[-600,600,-1,1701],interpolation='nearest')
for row in R:
 if row['individual']=='F01' and row['view']=='front' and row['point_id'] in ['TM_R','TM_L']:
  xx=(int(row['col_at_best'])-299.5)*2;zz=float(row['z_mm']);co=GREEN if float(row['clearance_best_mm'])>0 else RED
  ax.scatter(xx,zz,c=co,s=75,marker='o' if co==GREEN else 'x',linewidth=2.5)
  ax.annotate(row['point_id'],(xx,zz),xytext=(xx+(-60 if row['point_id']=='TM_R' else 12),zz-35),fontsize=11,color=co,weight='bold',arrowprops={'arrowstyle':'->','color':co})
ax.set_xlim(-170,170);ax.set_ylim(1460,1690);ax.set_title('F01 顎関節付近\n正面・反転背面マスク',color=INK,weight='bold');ax.set_xlabel('画像上の横位置 (mm換算)');ax.text(.02,-.33,'青：正面のみ  橙：背面のみ  緑灰：共通',transform=ax.transAxes,fontsize=9,color=INK)
ax=axs[1];ax.hlines(1,-20,86,color=GREEN,linewidth=15,label='TM_R');ax.hlines(0,-130,-24,color=RED,linewidth=15,label='TM_L')
ax.axvline(-10,color=INK,ls='--',lw=1.7);ax.text(-10,1.27,'全28点比較の最適位置 −10',fontsize=9.5,ha='center',color=INK)
ax.set_yticks([0,1],['左顎関節候補','右顎関節候補']);ax.set_xlim(-160,110);ax.set_ylim(-.5,1.6);ax.set_xlabel('1つの共通横移動量 (mm)');ax.set_title('旧仮高のままでは共通範囲なし',color=INK,weight='bold');ax.grid(axis='x',alpha=.25)
ax=axs[2];js=C['jaw_sensitivity'];x=[k['common_vertical_shift_mm'] for k in js];y=[k['shared_count'] for k in js]
ax.bar(x,y,color=[GREEN if v else '#B8C5BE' for v in y],width=1.6);ax.axvline(0,color=RED,ls='--');ax.set_xlabel('仮高さを2点共通で変更 (mm)');ax.set_ylabel('共通横移動候補の個数（2mm刻み）');ax.set_title('高さ +4mmで共通候補が出る\n※感度検査のみ',color=INK,weight='bold');ax.set_xticks([-10,-6,-2,2,6,10])
fig.suptitle('「片方だけ輪郭に合う」を検出｜ただし真の顎関節位置はまだ決まらない',fontsize=20,color=INK,weight='bold')
fig.text(.5,.045,'前後輪郭から求めた必要条件。旧仮骨点の数mm差・投影/姿勢・補完画像の誤差で結果は変わる。採用原画や骨格をこの結果で変更しない。',ha='center',fontsize=11,color=RED)
fig.tight_layout(rect=[.02,.085,.98,.87]);fig.savefig(P/'F01-jaw-conflict.png',dpi=150,facecolor=BG);plt.close(fig)
# Ambiguity example: two different cross sections with same spans
fig,axs=plt.subplots(1,2,figsize=(8,4.4),facecolor=BG)
arr=np.ones((9,13),bool);plus=np.zeros_like(arr);plus[:,6]=True;plus[4,:]=True
for ax,d,title in zip(axs,[arr,plus],['117セル','21セル']):
 ax.imshow(d.astype(int),cmap=matplotlib.colors.ListedColormap(['#F7F7F4','#2B837B']),vmin=0,vmax=1);ax.set_title(title,color=INK,weight='bold');ax.set_xticks([]);ax.set_yticks([]);ax.set_xlabel('前後・左右の占有長は同じ')
fig.suptitle('外側の投影範囲が同じでも断面積は違う',fontsize=17,color=INK,weight='bold');fig.text(.5,.025,'人工格子例。人体の形や組織の比率を表す図ではない。',ha='center',fontsize=10,color=RED)
fig.tight_layout(rect=[0,.08,1,.9]);fig.savefig(P/'section-ambiguity.png',dpi=150,facecolor=BG);plt.close(fig)
