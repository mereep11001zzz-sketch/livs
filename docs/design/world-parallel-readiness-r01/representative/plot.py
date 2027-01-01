from pathlib import Path
import json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
P=Path(__file__).resolve().parent
x=json.loads((P/'candidate-input.json').read_text())
plt.rcParams['font.family']='Noto Sans CJK JP'
fig, axs=plt.subplots(2,2,figsize=(13,9),gridspec_kw={'height_ratios':[1.45,1]})
colors=['#2166ac','#1a9850','#bd4d99']
def rect(ax,b,fc,ec='#333333',style='-',alpha=.8,lw=1,label=None):
 ax.add_patch(Rectangle((b[0],b[1]),b[2]-b[0],b[3]-b[1],facecolor=fc,edgecolor=ec,linestyle=style,linewidth=lw,alpha=alpha,label=label))
for ax,v in zip(axs[0],x['variants']):
 r=v['source_room_bbox_xz']; rect(ax,r,'none',lw=1.5)
 rect(ax,v['source_table_bbox'],'#d2af75',label='食卓')
 rect(ax,v['source_kitchen_bbox'],'#999999',label='台所')
 if v['variant_id']=='A-alt78':
  rect(ax,x['source_ALT78_W131_table'],'none','#d17819','--',lw=1.5,label='W131 ALT旧位置')
 else:
  rect(ax,x['original_W131']['bbox'],'none','#d17819','--',lw=1.5,label='W131 現行原本位置')
 for i,(s,rt) in enumerate(zip(v['seats'],v['routes'])):
  rect(ax,s['outer_bbox_xz'],colors[i],colors[i],alpha=.65,label=['アヤ候補席','レン候補席','ミオ候補席'][i])
  rect(ax,s['actual_pulled_bbox_xz'],'none',colors[i],style='--',lw=1.8)
  path=rt['path_xz_m'];ax.plot([q[0] for q in path],[q[1] for q in path],color=colors[i],lw=1,alpha=.8)
  ax.scatter(*path[-1],s=18,color=colors[i])
  if s['footrest_box_XYZ_m']:
   b=s['footrest_box_XYZ_m'];rect(ax,[b[0],b[2],b[3],b[5]],'#666666',alpha=.8)
 door=v['source_door_center'];ax.scatter(*door,marker='D',s=40,color='black',label='候補入口')
 ax.set_xlim(r[0]-.25,r[2]+.25);ax.set_ylim(r[1]-.25,r[3]+.25);ax.set_aspect('equal')
 ax.set_xlabel('X [m]');ax.set_ylabel('Z [m]');ax.set_title(v['variant_id']+'（比較版、原本に上書きなし）')
 ax.legend(fontsize=7,ncol=2,loc='upper right')
ax=axs[1,0]
v=x['variants'][0];parts=v['table_parts']
for p in parts:
 b=p['local_box'];rect(ax,[b[0],b[2],b[3],b[5]],'#d2af75',alpha=.95)
ax.axhline(0,color='black');ax.set_aspect('equal');ax.set_xlim(-.1,1.5);ax.set_ylim(-.04,.83);ax.set_title('FX16 食卓候補 正面 1.40×0.80m／高さ0.70m')
ax.set_xlabel('local u [m]');ax.set_ylabel('height [m]')
ax=axs[1,1];s=v['seats'][2]
for p in s['world_parts']:
 b=p['local_box'];rect(ax,[b[1],b[2],b[4],b[5]],'#bd4d99',alpha=.75)
ax.axhline(0,color='black');ax.axvline(s['settings']['depth'],color='black',linestyle='--',label='座面奥行0.35m')
ax.annotate('背部構造 +0.05m',xy=(.40,.55),xytext=(.48,.6),arrowprops=dict(arrowstyle='->'))
ax.set_xlim(-.05,.68);ax.set_ylim(-.04,.86);ax.set_aspect('equal')
ax.set_title('ミオ人工包絡用候補 側面（子供の実測ではない）');ax.set_xlabel('local back [m]');ax.set_ylabel('height [m]');ax.legend(fontsize=8)
fig.suptitle('LIVS 代表実証入力 R01｜固定W132/W133食卓比較の部品・配置・無人経路',fontsize=15)
fig.text(.5,.015,'点線=引出し位置／線=無人・静的矩形包絡の到達経路。実姿勢・全員同時移動・荷重・ゲーム実装の合格ではない。',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.04,1,.95]);fig.savefig(P/'representative-dining.png',dpi=160)
