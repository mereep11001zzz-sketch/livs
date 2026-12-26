from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
P=Path(__file__).resolve().parent
j=json.load(open(P/'results.json')); qpath=P.parent/'w132-district/design-candidate.json'
if not qpath.exists():qpath=P.parent.parent/'world-reference-production-evidence-r01/w132-district/design-candidate.json'
d=json.load(open(qpath))
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(1,3,figsize=(13,5),layout='constrained')
for i,tag in enumerate(['A-alt78','B-full-test-room']):
 f=next(x for x in j['family'] if x['layout']==tag and x['mode']=='adaptive'); ax=axs[i]
 q=next(x for x in d['dining_candidates'] if x['tag']==tag)
 def box(b,col,alpha=1,ls='-'):
  ax.add_patch(Rectangle((b[0],b[1]),b[2]-b[0],b[3]-b[1],fc=col,ec='#304557',alpha=alpha,ls=ls,lw=1.2))
 box(q['room_bbox'],'#efe6d3',.7);box(q['table_bbox'],'#d0a878');box(q['kitchen_bbox'],'#94adbb')
 for k,c in enumerate(f['settings']):
  box(c['sweep'],'#8da8ba',.3,'--');box(c['fixture_bbox'],['#3a806c','#587b95','#ce8850'][k],.9)
  b=c['fixture_bbox'];cx=(b[0]+b[2])/2;cz=(b[1]+b[3])/2
  ax.annotate(['成人A','成人B','子の仮定'][k]+f" {c['seat']:.2f}m",(cx,cz),xytext=[(-34,-28),(34,-28),(20,26)][k],textcoords='offset points',ha='center',fontsize=8,arrowprops={'arrowstyle':'-','color':'#405366','lw':.7},bbox={'fc':'white','alpha':.85,'ec':'none','pad':1})
 ax.set_title(('一般住戸 A案' if i==0 else '試験室 B案')+'\n天板共通 '+str(f['settings'][0]['table_height'])+'m')
 ax.set_xlim(q['room_bbox'][0]-.1,q['room_bbox'][2]+.1);ax.set_ylim(q['room_bbox'][1]-.1,q['room_bbox'][3]+.1);ax.set_aspect('equal');ax.grid(alpha=.15)
 ax.set_xlabel('X東 m');ax.set_ylabel('Z北 m')
ax=axs[2];ax.bar([0,1,2],[27,1,80],color=['#a9b2bc','#c18065','#4a8874'])
ax.set_ylim(0,216); ax.set_xticks([0,1,2],['旧判定\n(W132)','新条件\n固定','新条件\n調整'])
for i,n in enumerate([27,1,80]):ax.text(i,n+3,f'{n}/216',ha='center')
ax.set_title('成人だけの216通り×各案\n両案で同数・新旧の条件は異なる');ax.set_ylabel('条件成立組数')
fig.suptitle('WORLD133｜食卓の体格差・同じ部屋で調整範囲を検証（人体接触ではない）',fontsize=16)
fig.savefig(P/'WORLD133-dining-adjustment.png',dpi=150)
