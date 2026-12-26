from pathlib import Path
import numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
z=np.load(P/'visual-data.npz');r=json.load(open(P/'review.json'));codes=json.load(open(P/'reference-summary.json'))['codes'];b=z['bbox'];y0,y1,x0,x1=b
L=z['land'];ref=z['warped'];target=list(r['variants']['C']['target_coverage']);route=z['route'];rr,cc=np.where(route)
colors={'sea':'#d4e4e9','land':'#819b7d','lost':'#cc927f','add':'#f0c365'}
fig=plt.figure(figsize=(15,10),dpi=130,facecolor='#f7f5ed');fig.text(.04,.95,'LIVS / 南方海峡・アラビア半島・アフリカの角',fontsize=24,color='#263d40',weight='bold');fig.text(.04,.91,'南方切取 south_cut の比較｜現海岸の維持・参照形状の回復・水路連続性を同時検証',fontsize=12,color='#435a5e')
import matplotlib.colors as mc
for i,(v,title) in enumerate([('B','B：海岸維持＋参照点のみ'),('A','A：局所海岸修復'),('C','C：広めの水路を残す修復＋参照点')]):
 ax=fig.add_axes([.035+i*.324,.23,.30,.64]);add=z[v] if v!='B' else np.zeros_like(L);rgb=np.empty((*L.shape,3));rgb[:]=mc.to_rgb(colors['sea']);rgb[L]=mc.to_rgb(colors['land']);rgb[z['cut']&~L&(ref>0)]=mc.to_rgb(colors['lost']);rgb[add]=mc.to_rgb(colors['add'])
 ax.imshow(rgb,extent=(x0,x1,y1,y0),interpolation='nearest',aspect='auto');ax.set_title(title,fontsize=13,weight='bold',loc='left');ax.set_xticks([]);ax.set_yticks([])
 ax.plot(cc+x0,rr+y0,'.',markersize=.7,color='#355c9a',alpha=.7)
 for k in target:
  m=ref==codes.index(k)
  if not m.any():continue
  yy,xx=np.where(m);y,x=yy.mean()+y0,xx.mean()+x0
  ax.text(x,y,k,fontsize=7.5,ha='center',va='center',color='#263d40',bbox=dict(fc='#fff8e9',ec='none',alpha=.84,pad=1))
 if v=='B':
  for a in r['variants'][v]['reanchor_markers']:
   if not a['reference_matches']:ax.scatter(a['col'],a['row'],s=30,marker='x',color='#af2a35',lw=1.5)
 d=r['variants'][v];ax.set_xlabel(f"新規陸セル {d['added_cells']:,}　旧陸・ID変更なし",fontsize=10)
fig.text(.04,.18,'■ 既存陸地　■ 失われた参照セル（赤褐）　■ 恢復候補（金）　青線＝最大海域と連続する水セル経路　×＝別領域に重なるB参照点',fontsize=11,color='#263d40')
fig.text(.04,.125,'C：9参照の失われた27,839セルのうち26,091を回復。水路中心から新規陸地まで5セル超の余地を維持。',fontsize=13,weight='bold',color='#264544')
fig.text(.04,.086,'実際の最狭点は既存地形により中心から陸地まで1セル。船・港・深度・供給・国境の成立は未検証。',fontsize=11,color='#435a5e')
fig.text(.04,.052,'R04東岸湾の削除セルは復元しない。国境・国名・現実の主権を示す図ではなく、参照コードの診断図。',fontsize=10,color='#435a5e')
fig.savefig(P/'arabia-comparison.png');plt.close(fig)
