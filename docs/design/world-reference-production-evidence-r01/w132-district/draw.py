from pathlib import Path
import json
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent
d=json.load(open(P/'design-candidate.json'))
jp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='sans-serif';plt.rcParams['font.sans-serif']=['Noto Sans CJK JP','DejaVu Sans']
def rect(ax,b,color,edge='#31475a',alpha=1,ls='-',lw=1.3,label=None):
 a,z,c,t=b
 ax.add_patch(Rectangle((a,z),c-a,t-z,facecolor=color,edgecolor=edge,alpha=alpha,linestyle=ls,linewidth=lw))
 if label:ax.text((a+c)/2,(z+t)/2,label,ha='center',va='center',fontsize=9,fontproperties=jp)
def bounds(ax,bb):
 ax.set_xlim(bb[0]-.15,bb[2]+.15);ax.set_ylim(bb[1]-.15,bb[3]+.15);ax.set_aspect('equal')
 ax.set_xlabel('X east [m]');ax.set_ylabel('Z north [m]');ax.grid(alpha=.18)
def plotd(ax,dc,title):
 bb=dc['room_bbox'];rect(ax,bb,'#efe5d4')
 rect(ax,dc['kitchen_bbox'],'#a2b8c2',label='台所')
 rect(ax,dc['table_bbox'],'#c79b70',label='食卓\n1.4 × 0.8m')
 for i,c in enumerate(dc['chairs']):
  rect(ax,c['swept_AABB'],'none','#774837',ls='--')
  rect(ax,c['seated'],'#d9b493',label=['西','東','北'][i])
  rect(ax,c['pulled'],'#86adcb',alpha=.55)
 pc=dc['path_cases'][2];ax.scatter(*pc['start'],s=42,marker='>',c='#237a53')
 for p in pc['approach_goals']:ax.scatter(*p,s=36,c='#237a53',marker='o')
 bounds(ax,bb);ax.set_title(title,fontproperties=jp,fontsize=15)
fig,axs=plt.subplots(1,2,figsize=(13,5.8),constrained_layout=False,facecolor='#f9f8f4')
plotd(axs[0],d['dining_candidates'][0],'A｜一般住戸 78.4㎡の食卓区画')
plotd(axs[1],d['dining_candidates'][1],'B｜旧試験施設の広い居間')
fig.suptitle('WORLD132｜食卓3席と引き出し軌跡の比較',fontproperties=jp,fontsize=21)
fig.text(.5,.005,'青：引出し0.35m  破線：椅子の移動予約域  緑：0.75m幅の接近目標（同時着席姿勢は未検証）',ha='center',fontproperties=jp,fontsize=11)
fig.subplots_adjust(bottom=.15,top=.86,wspace=.28);fig.savefig(P/'WORLD132-dining.png',dpi=160);plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(13,6),constrained_layout=False,facecolor='#f9f8f4')
w=d['wet_area_alt_candidate'];ax=axs[0];rect(ax,w['room_bbox'],'#efe5d4')
for i,a in enumerate(w['fixtures']):
 rect(ax,a['service_clear'],'none','#55a1a1',ls='--');rect(ax,a['bbox'],'#9bb9c6',label=['シャワー','洗面','便器'][i])
ax.scatter(w['door_center'][0],w['room_bbox'][1],marker='^',s=70,c='#237a53')
bounds(ax,w['room_bbox']);ax.set_title('A住戸｜湿式設備・接近余地',fontproperties=jp,fontsize=15)
ax=axs[1];r=d['garden_ramp'];rect(ax,[168.8,55,171.2,64],'#e2dacc',label=None)
for k,col in [('link_bbox','#e2dacc'),('low_landing','#9bb9c6'),('surface_bbox','#d3b184'),('high_landing','#9bb9c6')]:
 rect(ax,r[k],col)
ax.annotate('',xy=(190,58),xytext=(180,58),arrowprops={'arrowstyle':'->','color':'#753f0d','lw':2})
ax.text(185,58.25,'0.4m / 10m = 4%',ha='center',fontsize=10,fontproperties=jp)
ax.text(179,56.8,'2m',ha='center');ax.text(190.9,56.8,'1.8m',ha='center')
ax.text(170.4,62.5,'N入口へ',fontproperties=jp)
bounds(ax,[168.5,55,192.2,64]);ax.set_title('既存N経路から坂への分岐候補',fontproperties=jp,fontsize=15)
fig.suptitle('WORLD132｜住居の水まわり・庭の坂接続',fontproperties=jp,fontsize=21)
fig.text(.5,.005,'設備・歩行面の幾何を検査した候補。排水・湿潤時の滑り・身体接触・避難性能は未検証。',ha='center',fontproperties=jp,fontsize=11)
fig.subplots_adjust(bottom=.15,top=.86,wspace=.28);fig.savefig(P/'WORLD132-wet-ramp.png',dpi=160);plt.close(fig)
fig,axs=plt.subplots(5,3,figsize=(10,14),facecolor='#f9f8f4')
axes=[(0,1,'正面 X–Y'),(2,1,'側面 Z–Y'),(0,2,'上面 X–Z')]
for rr,(k,f) in enumerate(d['fixture_types'].items()):
 dims=f['size_WHD_m']
 for c,(a,b,title) in enumerate(axes):
  ax=axs[rr,c]
  for p in f['parts']:
   o=p['origin_XYZ_m'];s=p['dimensions_WHD_m'];rect(ax,[o[a],o[b],o[a]+s[a],o[b]+s[b]],'#c9b59b',alpha=.75)
  ax.set_xlim(-.15,dims[a]+.15);ax.set_ylim(-.15,dims[b]+.15);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
  ax.set_title((k+' '+f['label']+'　' if c==0 else '')+title+'\n'+f'{dims[a]:.2f} × {dims[b]:.2f}m',fontproperties=jp,fontsize=11)
fig.suptitle('WORLD132｜不足設備の部品・寸法設計候補',fontproperties=jp,fontsize=20)
fig.subplots_adjust(left=.08,right=.97,top=.90,bottom=.05,hspace=.48,wspace=.27)
fig.text(.5,.013,'部品外形の模式図。実物の曲面・接合強度・給排水・材質・可動域は未検証。',fontproperties=jp,ha='center')
fig.savefig(P/'WORLD132-fixtures.png',dpi=140);plt.close(fig)
