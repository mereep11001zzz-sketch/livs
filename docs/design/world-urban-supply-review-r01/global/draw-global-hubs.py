#!/usr/bin/env python3
"""Static project review, using the original fictional atlas raster only."""
import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
D,P,O=map(Path,sys.argv[1:4]); fp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
A=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];U=np.load(P)['urban_population']
C=np.load(O/'catchment-maps.npz'); hubs=json.load(open(O/'hubs.json'));rows=json.load(open(O/'countries.json'));v=json.load(open(O/'validation.json'))
fig=plt.figure(figsize=(17,10),facecolor='#F3F0E9');gs=fig.add_gridspec(2,2,width_ratios=[1,1],height_ratios=[1,.66],left=.045,right=.965,bottom=.07,top=.88,wspace=.07,hspace=.2)
ret=[r for r in hubs if r['kind']=='retained'];new=[r for r in hubs if r['kind']!='retained']
for ax,which,title,hs,num in [(fig.add_subplot(gs[0,0]),'old_hub_index','既存拠点のみ',ret,v['old_unconnected_urban']),(fig.add_subplot(gs[0,1]),'new_hub_index','追加拠点候補を加えた場合',hubs,v['new_unconnected_urban'])]:
 ax.set_facecolor('#dfeaf0');img=np.zeros(A.shape,np.uint8);img[A>0]=1;img[(A>0)&(U>0)&(C[which]==0)]=2
 ax.imshow(img,cmap=ListedColormap(['#dfeaf0','#cddac8','#d77463']),interpolation='nearest',vmin=0,vmax=2)
 for kind,col,marker,size in [('retained','#17384b','o',10),('candidate','#e89c2e','^',35)]:
  q=[r for r in hs if (r['kind']=='retained')==(kind=='retained')]
  if q:
   y,x=np.divmod([r['cell_id'] for r in q],A.shape[1]);ax.scatter(x,y,c=col,marker=marker,s=size,edgecolors='#fff' if kind=='candidate' else 'none',linewidths=.35,zorder=4)
 ax.set_title(f'{title}  |  陸続き拠点なし {num/10000:,.1f}万人',fontproperties=fp,fontsize=15,color='#183545',loc='left',pad=9)
 ax.set_xticks([]);ax.set_yticks([]);ax.spines[:].set_visible(False)
 ax.set_xlim(0,A.shape[1]);ax.set_ylim(A.shape[0],0)
ax=fig.add_subplot(gs[1,:]);ax.set_position([.24,.12,.725,.275]);q=sorted(rows,key=lambda r:r['new_unconnected_urban'],reverse=True)[:10][::-1]; yy=np.arange(len(q))
ax.set_facecolor('#F3F0E9');ax.barh(yy+.17,[r['old_unconnected_urban']/10000 for r in q],height=.30,color='#aebfbe',label='既存のみ');ax.barh(yy-.17,[r['new_unconnected_urban']/10000 for r in q],height=.30,color='#c86a55',label='追加候補込み')
ax.set_yticks(yy,[f"{r['real_model']} → {r['livs_name']}  ({r['country_id']})" for r in q],fontproperties=fp,fontsize=10);ax.set_xlabel('陸続きの同国内拠点に未接続の都市人口（万人）',fontproperties=fp,fontsize=11);ax.tick_params(axis='x',labelsize=10);ax.spines[['top','right','left']].set_visible(False);ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True);ax.legend(prop=fp,loc='lower right',frameon=False)
fig.text(.045,.945,'LIVS  |  都市拠点候補・陸地接続の比較',fontproperties=fp,fontsize=25,color='#183545',weight='bold')
fig.text(.045,.905,'世界人口5億・都市人口3.5億を維持  /  既存356拠点のID・セルを保持  /  三角＝新規候補  /  赤＝同国内に陸続きの拠点がない都市人口セル',fontproperties=fp,fontsize=13,color='#4c626a')
fig.text(.045,.026,'注：陸地4近傍の接続のみ。道路・航路・勾配・通行権・交通容量・都市成立性を証明しない。地図はLIVS架空地形。',fontproperties=fp,fontsize=11,color='#4c626a')
fig.savefig(O/'hub-connectivity-review.png',dpi=145)
