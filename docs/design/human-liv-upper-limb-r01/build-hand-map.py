# Original conceptual hand topology; sizes are illustrative, not source anthropometry.
from pathlib import Path
import numpy as np, math,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Ellipse, FancyArrowPatch
P=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
navy='#173846'; te='#057f81';bone='#efe5cf'; orange='#c86832';grey='#718892'; bg='#f5f7f7'
plt.rcParams['svg.fonttype']='path'
# Anatomical local u: thumb side positive, v: distal, w: palm-facing. Articulation coordinates are not measured.
# Preserve representative wrist-to-tip target from whole-body scheme approximately. 
individuals={
'M01':{'finger':{1:[(16,27,-2),(38,66,1),(48,94,3),(59,112,4)],2:[(17,30,0),(25,91,0),(29,131,0),(30,154,0),(31,170,0)],3:[(1,29,0),(3,94,0),(3,138,0),(3,162,0),(3,178,0)],4:[(-13,28,0),(-20,91,0),(-23,132,0),(-25,151,0),(-27,167,0)],5:[(-25,25,1),(-36,77,1),(-44,109,2),(-47,125,2),(-50,139,2)]},'carpal_size':1.0},
'F01':{'finger':{1:[(14,24,-2),(34,59,1),(43,83,3),(53,101,4)],2:[(15,28,0),(22,84,0),(25,121,0),(27,144,0),(28,159,0)],3:[(1,28,0),(2,87,0),(2,129,0),(2,153,0),(2,168,0)],4:[(-12,26,0),(-18,84,0),(-21,122,0),(-22,144,0),(-24,157,0)],5:[(-23,24,1),(-32,72,1),(-39,101,2),(-42,117,2),(-44,130,2)]},'carpal_size':.9}
}
# 8 wrist bones; pisiform sits palmar to triquetrum, not a fourth proximal-row side-by-side element.
carpals=[('SC','舟状骨',16,11,0),('LU','月状骨',0,10,0),('TR','三角骨',-16,11,0),('PI','豆状骨',-16,11,8),('TZ','大菱形骨',22,24,0),('TD','小菱形骨',10,24,0),('CA','有頭骨',-3,24,0),('HA','有鉤骨',-19,24,0)]
digits={1:'親指',2:'人差し指',3:'中指',4:'薬指',5:'小指'}
def bones(d):
 out=[]
 for n,chain in d['finger'].items():
  ids=[f'MC{n}',f'PP{n}']+([f'MP{n}'] if n!=1 else [])+[f'DP{n}']
  for id,a,b in zip(ids,chain,chain[1:]):out.append((id,n,a,b))
 return out
def draw(ax,d,side,view):
 # palms toward viewer: right thumb at page right, left thumb at page left. Dorsal the reverse.
 sg=(1 if side=='R' else -1)*(1 if view=='PALMAR' else -1)
 ax.set_aspect('equal');ax.set_xlim(-67,67);ax.set_ylim(-32,185);ax.axis('off')
 for y in range(0,181,20):ax.axhline(y,zorder=0,color='#dce6e8',lw=.55)
 if side=='R' and view=='PALMAR':
  for y in range(0,181,40):ax.text(-66,y+1,f'{y}',fontsize=6,color=grey)
 def render_seg(a,b,w):
  x1,y1=sg*a[0],a[1];x2,y2=sg*b[0],b[1]
  ax.plot([x1,x2],[y1,y2],lw=w,color=navy,solid_capstyle='round',zorder=2)
  ax.plot([x1,x2],[y1,y2],lw=w-1.3,color=bone,solid_capstyle='round',zorder=3)
 def dot(q):ax.scatter(sg*q[0],q[1],s=11,fc=orange,ec='white',lw=.4,zorder=5)
 s=d['carpal_size']
 for id,name,u,v,w in carpals:
  if id=='PI' and view!='PALMAR': continue
  ax.add_patch(Ellipse((sg*u*s,v*s),12*s,10*s,fc=bone,ec=navy,lw=.7,zorder=4))
  if id!='PI':ax.text(sg*u*s,v*s,id,fontsize=5.4,ha='center',va='center',color=navy,zorder=6)
  else: ax.annotate('PI',(sg*u*s,v*s),(sg*u*s-13*sg,v*s-6),fontsize=5,color=te,arrowprops={'arrowstyle':'-','lw':.55,'color':te},zorder=7)
 for a,b,lw in [((15*s,-31,0),(15*s,3,0),8),((-14*s,-31,0),(-14*s,3,0),5)]:render_seg(a,b,lw)
 ax.text(sg*15*s,-22,'橈',fontproperties=font,fontsize=6,ha='center',color=navy,zorder=8)
 ax.text(sg*-14*s,-22,'尺',fontproperties=font,fontsize=6,ha='center',color=navy,zorder=8)
 for id,n,a,b in bones(d):
  render_seg(a,b,4.2 if id.startswith('MC') else 3.4);dot(a)
  if view=='PALMAR' and side=='R':
   x=(a[0]+b[0])*.5;y=(a[1]+b[1])*.5
   ax.text(sg*x+3,y,id,fontsize=5,color=te,zorder=9)
 for n,chain in d['finger'].items():
  x,y,_=chain[-1];ax.text(sg*x,y+4,str(n),color=navy,fontsize=8,ha='center',fontproperties=font)
 ax.set_title(('右手' if side=='R' else '左手')+('・掌側' if view=='PALMAR' else '・手背側'),fontproperties=font,fontsize=11,color=navy)
with (P/'hand-bone-ledger.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['individual','side','bone_id','bone_name','start_u_v_w_mm_candidate','end_u_v_w_mm_candidate','length_mm_candidate','status'])
 for id,d in individuals.items():
  for side in ['R','L']:
   for k,n,u,v,z in carpals:w.writerow([id,side,k,n,f'center:{u*d["carpal_size"]:.1f}/{v*d["carpal_size"]:.1f}/{z*d["carpal_size"]:.1f}','','','PROVISIONAL_NOT_MEASURED'])
   for key,n,a,b in bones(d):w.writerow([id,side,key,digits[n]+('中手骨' if key.startswith('MC') else '基節骨' if key.startswith('PP') else '中節骨' if key.startswith('MP') else '末節骨'),'/'.join(map(str,a)),'/'.join(map(str,b)),round(math.dist(a,b),1),'PROVISIONAL_NOT_MEASURED'])
with (P/'hand-joint-ledger.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['individual','side','joint_id','adjacent_segments','center_u_v_w_mm_candidate','movement','status'])
 for id,d in individuals.items():
  for side in ['R','L']:
   for n,chain in d['finger'].items():
    js=['CMC','MCP']+(['IP'] if n==1 else ['PIP','DIP'])
    for j,k in enumerate(js):w.writerow([id,side,k+str(n),('carpus/MC' if k=='CMC' else 'MC/PP' if k=='MCP' else 'PP/DP' if k=='IP' else 'PP/MP' if k=='PIP' else 'MP/DP'),'/'.join(map(str,chain[j])),('opposition with rotation' if n==1 and k=='CMC' else 'flexion extension ab/adduction and constraints' if k=='MCP' else 'differential movement' if k=='CMC' else 'flexion extension and coupling'),'PROVISIONAL_NOT_MEASURED'])
for id,d in individuals.items():
 fig=plt.figure(figsize=(12,8),facecolor=bg)
 fig.text(.04,.946,'LIVS  /  '+id+' 手指27骨・関節の接続模式',fontproperties=font,fontsize=21,color=navy)
 fig.text(.04,.902,'手根骨8・中手骨5・指骨14。親指は中節骨を持たない。左右と掌背の向きを明示。',fontproperties=font,fontsize=10,color=te)
 for j,(side,view) in enumerate([('R','PALMAR'),('R','DORSAL'),('L','PALMAR'),('L','DORSAL')]):
  ax=fig.add_axes([.03+.238*j,.22,.23,.60]);draw(ax,d,side,view)
 fig.text(.04,.16,'手根骨　SC 舟状　LU 月状　TR 三角　PI 豆状　TZ 大菱形　TD 小菱形　CA 有頭　HA 有鉤',fontproperties=font,fontsize=10,color=navy)
 fig.text(.04,.115,'MC 中手骨　PP 基節　MP 中節　DP 末節　｜　橙の点は指の関節候補。PIは掌側にある。',fontproperties=font,fontsize=10,color=navy)
 fig.text(.04,.065,'寸法・座標は全身位置模式からの初期候補。骨形状・接面・軸・個体固有の左右差は未測定。',fontproperties=font,fontsize=9,color=grey)
 fig.savefig(P/f'{id}-hand-map.png',dpi=150,facecolor=bg);fig.savefig(P/f'{id}-hand-map.svg',facecolor=bg);plt.close(fig)
