# Candidate local foot skeleton graph, not measured anatomy; no borrowed meshes.
from pathlib import Path
import numpy as np, math, csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Ellipse
P=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
navy='#173846'; te='#057f81';bone='#efe5cf'; orange='#c86832';grey='#718892';bg='#f5f7f7'
plt.rcParams['svg.fonttype']='path'
# Foot local u medial, v distal, w superior; independent candidate inputs, not anthropometric values.
# Approximate heel-to-tip sizes align with earlier whole-body schematic (268/248).
D={
'M01':{'f':{1:[(21,125,33),(32,198,24),(35,239,16),(35,265,10)],2:[(7,132,32),(13,211,22),(15,237,14),(16,254,11),(17,267,9)],3:[(-5,126,28),(-5,204,21),(-5,229,13),(-5,245,10),(-5,257,8)],4:[(-17,117,25),(-23,190,20),(-25,212,13),(-26,226,10),(-28,237,8)],5:[(-29,102,22),(-40,174,19),(-44,195,12),(-45,209,9),(-46,219,8)]},'t':[('CAL','踵骨',-4,38,27,38,66),('TAL','距骨',3,54,58,32,39),('NAV','舟状骨',17,96,44,31,28),('CUB','立方骨',-18,98,28,30,36),('CM','内側楔状骨',22,122,34,24,33),('CI','中間楔状骨',7,122,32,18,27),('CL','外側楔状骨',-8,119,30,22,30)]},
'F01':{'f':{1:[(19,116,32),(29,181,23),(31,221,15),(31,246,9)],2:[(6,122,30),(11,194,21),(13,220,13),(14,235,10),(15,248,8)],3:[(-5,118,26),(-5,187,20),(-5,210,13),(-5,225,10),(-5,236,8)],4:[(-15,109,24),(-21,175,19),(-22,196,12),(-23,209,9),(-25,220,8)],5:[(-26,94,21),(-36,159,18),(-39,180,11),(-40,193,9),(-41,203,8)]},'t':[('CAL','踵骨',-3,35,25,35,60),('TAL','距骨',3,50,54,30,36),('NAV','舟状骨',15,89,42,28,26),('CUB','立方骨',-17,91,26,27,32),('CM','内側楔状骨',20,113,33,21,30),('CI','中間楔状骨',6,113,30,17,25),('CL','外側楔状骨',-7,110,28,20,27)]}}
digits={1:'母趾',2:'第2趾',3:'第3趾',4:'第4趾',5:'第5趾'}
def bones(d):
 out=[]
 for n,ch in d['f'].items():
  ids=[f'MT{n}',f'PP{n}']+([f'MP{n}'] if n!=1 else [])+[f'DP{n}']
  out.extend((k,n,a,b) for k,a,b in zip(ids,ch,ch[1:]))
 return out
def draw(ax,d,side,view):
 sg=(1 if side=='L' else -1)*(1 if view=='DORSAL' else -1)
 ax.set_aspect('equal');ax.set_xlim(-62,62);ax.set_ylim(-8,279);ax.axis('off')
 for y in range(0,280,20):
  ax.axhline(y,zorder=0,color='#dce6e8',lw=.55)
  if side=='R' and view=='DORSAL' and y%40==0:ax.text(-60,y+1,str(y),fontsize=6,color=grey)
 for k,name,u,v,w,b,l in d['t']:
  if k=='TAL' and view=='PLANTAR':continue
  ax.add_patch(Ellipse((sg*u,v),b,l,fc=bone,ec=navy,lw=.8,zorder=2))
  ax.text(sg*u,v,k,fontsize=6.5,ha='center',va='center',color=navy,zorder=4)
 for id,n,a,b in bones(d):
  w=5.3 if id.startswith('MT') else 4.0
  xx=[sg*a[0],sg*b[0]];yy=[a[1],b[1]]
  ax.plot(xx,yy,lw=w,solid_capstyle='round',color=navy,zorder=5)
  ax.plot(xx,yy,lw=w-1.2,solid_capstyle='round',color=bone,zorder=6)
  ax.scatter(sg*a[0],a[1],s=9,fc=orange,ec='white',lw=.35,zorder=7)
  if view=='DORSAL' and side=='R':ax.text((xx[0]+xx[1])/2+3,(yy[0]+yy[1])/2,id,fontsize=5, color=te,zorder=8)
 for n,ch in d['f'].items():
  x,y,_=ch[-1];ax.text(sg*x,y+3,str(n),fontsize=8,color=navy,ha='center')
 if view=='PLANTAR':
  x,y,z=d['f'][1][1]
  for du in [-4,4]:ax.add_patch(Ellipse((sg*(x+du),y-4),6,9,fc='white',ec=te,lw=.8,zorder=9))
 ax.set_title(('右足' if side=='R' else '左足')+('・足背' if view=='DORSAL' else '・足底'),fontproperties=font,fontsize=11,color=navy)
with (P/'foot-bone-ledger.csv').open('w',encoding='utf-8-sig',newline='') as f,(P/'toe-joint-ledger.csv').open('w',encoding='utf-8-sig',newline='') as g:
 w=csv.writer(f);w.writerow(['individual','side','bone_id','name','local_position_or_start_mm_candidate','end_mm_candidate','length_mm_candidate','status'])
 j=csv.writer(g);j.writerow(['individual','side','joint_id','adjacent_segments','candidate_local_uvw_mm','status'])
 for id,d in D.items():
  for side in ['R','L']:
   for k,n,u,v,h,b,l in d['t']:w.writerow([id,side,k,n,f'center:{u}/{v}/{h}','','','PROVISIONAL_NOT_MEASURED'])
   for key,n,a,b in bones(d):w.writerow([id,side,key,digits[n]+('中足骨' if key.startswith('MT') else '基節骨' if key.startswith('PP') else '中節骨' if key.startswith('MP') else '末節骨'),'/'.join(map(str,a)),'/'.join(map(str,b)),round(math.dist(a,b),1),'PROVISIONAL_NOT_MEASURED'])
   for n,ch in d['f'].items():
    ids=['TMT','MTP']+(['IP'] if n==1 else ['PIP','DIP'])
    for idx,k in enumerate(ids):
     j.writerow([id,side,k+str(n),('tarsal/MT' if k=='TMT' else 'MT/PP' if k=='MTP' else 'PP/DP' if k=='IP' else 'PP/MP' if k=='PIP' else 'MP/DP'),'/'.join(map(str,ch[idx])),'PROVISIONAL_NOT_MEASURED'])
for id,d in D.items():
 fig=plt.figure(figsize=(12,8.1),facecolor=bg)
 fig.text(.04,.947,f'LIVS  /  {id}  足部26骨・足趾関節の接続模式',fontproperties=font,fontsize=19,color=navy)
 fig.text(.04,.905,'足根骨7・中足骨5・趾骨14。母趾は2節、他趾は各3節。典型成人の構成を番号管理。',fontproperties=font,fontsize=10,color=te)
 for i,(side,view) in enumerate([('R','DORSAL'),('R','PLANTAR'),('L','DORSAL'),('L','PLANTAR')]):
  ax=fig.add_axes([.025+i*.24,.23,.235,.59]);draw(ax,d,side,view)
 fig.text(.04,.17,'CAL 踵骨　TAL 距骨　NAV 舟状骨　CUB 立方骨　CM/CI/CL 内/中間/外側楔状骨',fontproperties=font,fontsize=10,color=navy)
 fig.text(.04,.12,'MT 中足骨　PP 基節　MP 中節　DP 末節　橙＝趾関節候補　青緑の小円＝母趾種子骨（基本26骨に別加算）',fontproperties=font,fontsize=9.5,color=navy)
 fig.text(.04,.065,'寸法・座標は全身図からの初期候補。各骨の厚み/立体形状/接面/左右差/アーチの採用値は未測定。',fontproperties=font,fontsize=9,color=grey)
 fig.savefig(P/f'{id}-foot-map.png',dpi=150,facecolor=bg);fig.savefig(P/f'{id}-foot-map.svg',facecolor=bg);plt.close(fig)
