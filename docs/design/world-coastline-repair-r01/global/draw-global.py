#!/usr/bin/env python3
"""Draw actual fictional geography and original geographic reference overlap, not state borders."""
import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
S,O=map(Path,sys.argv[1:3]);old=np.load(S/'effective-physical.npz')['landmask'];new=np.load(O/'combined-land-topology.npz')['landmask'];v=json.load(open(O/'global-review.json'));font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
j={'PSX':'パレスチナ地理参照（対応未定）','ARE':'アラブ首長国連邦（対応未定）','QAT':'カタール（対応未定）','KWT':'クウェート（対応未定）','OMN':'オマーン（対応未定）','ISR':'イスラエル → イェラド','PAN':'パナマ → イスタリア','YEM':'イエメン → ヤムラール','CRI':'コスタリカ → セリコスタ','IRN':'イラン → オルザーン（統合参照）','SOL':'ソマリランド → ソルマラ','JOR':'ヨルダン → ヤルダン','AZE':'アゼルバイジャン → アゼラン','SAU':'サウジアラビア → アルハディ','EGY':'エジプト → ケメラ'}
try:
 from matplotlib import rcParams
 rcParams['axes.unicode_minus']=False
except:pass
fig=plt.figure(figsize=(17,11),facecolor='#F3F2EB')
fig.text(.05,.949,'LIVS  |  3地域の海峡・国形状回復候補',fontproperties=font,fontsize=24,color='#183743',weight='bold')
fig.text(.05,.910,f"旧陸地 {v['land_pct_old']:.3f}% → 比較候補 {v['land_pct_candidate']:.3f}%  /  追加 {v['added_cells']:,} セル  /  除去 {v['removed_cells']:,} セル  /  既存世界は未変更",fontproperties=font,fontsize=13,color='#47606a')
delta=np.zeros(old.shape,np.uint8);delta[old]=1;delta[new&~old]=2;delta[old&~new]=3
for pos,mask,title in [([.05,.52,.44,.355],old.astype(np.uint8),'従来のR04 + W71世界'),([.52,.52,.44,.355],delta,'WORLD106 合成比較候補（橙＝回復、赤＝除去）')]:
 ax=fig.add_axes(pos);ax.imshow(mask,cmap=ListedColormap(['#dbe8ed','#b8cdb9','#dd953d','#b9423d']),vmin=0,vmax=3,interpolation='nearest');ax.set_title(title,fontproperties=font,fontsize=14,color='#183743',loc='left');ax.set_xticks([]);ax.set_yticks([]);ax.spines[:].set_visible(False)
 if mask is delta:
  for p in v['patches']:
   if p['bounding_box_inclusive'] is None:continue
   y0,y1,x0,x1=p['bounding_box_inclusive']; ax.add_patch(Rectangle((x0-10,y0-10),x1-x0+20,y1-y0+20,fill=False,lw=.9,edgecolor='#395668'))
for r in v['reference_comparison']:
 if r['code'] in j:r['label']=j[r['code']]
q=[r for r in v['reference_comparison'] if r['code'] in j]
q.sort(key=lambda r:(r['candidate_overlap_pct'],r['old_overlap_pct'],r['code']))
ax=fig.add_axes([.29,.11,.66,.38]);ax.set_facecolor('#F3F2EB');y=np.arange(len(q));ax.barh(y-.18,[r['old_overlap_pct'] for r in q],height=.32,color='#aeb9bd',label='旧地形との重なり');ax.barh(y+.18,[r['candidate_overlap_pct'] for r in q],height=.32,color='#41968b',label='回復候補との重なり')
ax.set_yticks(y,[r['label'] for r in q],fontproperties=font,fontsize=10);ax.set_xlim(0,109);ax.set_xticks(np.arange(0,101,20));ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
ax.set_xlabel('R03変換後の参照輪郭と陸の重なり（%）',fontproperties=font,fontsize=11);ax.legend(prop=font,loc='lower right',frameon=False)
for i,r in enumerate(q):ax.text(r['candidate_overlap_pct']+1,i+.18,f"{r['candidate_overlap_pct']:.1f}",va='center',ha='left',fontsize=9,color='#275c57')
fig.text(.05,.035,'注：現実の国境・主権を決める図ではない。LIVSの地理参考形と陸地の適合のみ。新地形の標高・水深・航行・都市や供給の成立は別検証。',fontproperties=font,fontsize=11,color='#47606a')
fig.savefig(O/'world106-coastline-review.png',dpi=140)
