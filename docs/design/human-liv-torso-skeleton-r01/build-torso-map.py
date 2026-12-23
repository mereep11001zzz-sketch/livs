# Skeletal topology + illustrative centroid curves, not measured anatomy.
from pathlib import Path
import csv, numpy as np, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon, Ellipse
p=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
navy='#173846';teal='#007e78';orange='#cb783b';grey='#7d959d';bg='#f4f7f7';bone='#eadfc8';cart='#8bbac2'
plt.rcParams['svg.fonttype']='path'
# Prior V-L01 candidate anchors; retain heights, independent provisional depth.
persons={'M01':dict(height=1800,c7=(0,-44,1450),t12=(0,-63,1190),l5s1=(0,-25,1015),sac=(0,-45,955),hip=(111,-5,925),asis=(110,65,1030),ac=(215,3,1430),sc=(24,83,1446),gh=(194,-3,1400),ribwidth=177,ribdepth=116,pelwidth=151),
'F01':dict(height=1700,c7=(0,-32,1372),t12=(0,-42,1130),l5s1=(0,-17,968),sac=(0,-35,914),hip=(102,-3,868),asis=(122,70,980),ac=(165,2,1330),sc=(21,68,1355),gh=(145,-3,1308),ribwidth=139,ribdepth=102,pelwidth=157)}
def bez(q):
 a,b,c,d=map(np.array,q);t=np.linspace(0,1,50)[:,None]
 return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
def build(d):
 c7,t12,l5s1=np.array(d['c7']),np.array(d['t12']),np.array(d['l5s1'])
 vertebrae={}
 # Explicit 7 cervical placeholders; C7 is prior point, C1 not same as AO. Only lower neck shown in torso figure.
 for i in range(1,8):
  t=(i-1)/6; vertebrae[f'C{i}']=[0,c7[1]+16*(1-t),c7[2]+117*(1-t)]
 for i in range(1,13):
  t=(i-1)/11; vertebrae[f'T{i}']=[0,c7[1]*(1-t)+t12[1]*t-19*math.sin(t*math.pi),c7[2]-14+(t12[2]-c7[2]+14)*t]
 for i in range(1,6):
  t=i/6; vertebrae[f'L{i}']=[0,t12[1]*(1-t)+l5s1[1]*t+28*math.sin(t*math.pi),t12[2]*(1-t)+l5s1[2]*t]
 ribs={}
 # Independent design curves (not extracted or fitted to a dataset).
 for i in range(1,13):
  t=(i-1)/11;_,y,z=vertebrae[f'T{i}']
  shape=[.55,.68,.78,.87,.94,.99,1,.98,.91,.80,.67,.51][i-1]
  width=d['ribwidth']*shape;depth=d['ribdepth']*(.7+.3*math.sin((.12+t*.8)*math.pi))
  end_z=z-(18+30*t);stern_y=depth
  # actual terminal rib bone point near front; cartilage continues either to sternum or costal margin.
  start=(17,y,z);side=(width,y+depth*.36,z-9-11*t)
  if i<=10:
   end=(26+max(i-6,0)*15,stern_y*.82,end_z)
  else:
   end=(width*.63,y+depth*.7,end_z+5)
  back=bez([start,(width*.45,y-18,z+3),(width,y+depth*.03,z+1),side])
  front=bez([side,(width,y+depth*.91,z-16), (end[0]+width*.22,end[1],end[2]+4),end])
  path=np.vstack([back,front[1:]])
  if i<=7: target=(0,d['ribdepth'],end_z-10)
  elif i<=10: target=tuple(ribs[i-1][1][0])
  else: target=None
  cartilage=np.array([end,target]) if target else None
  ribs[i]=(path,cartilage)
 return vertebrae,ribs
def proj(arr,view):
 x,y,z=np.array(arr).T
 return np.stack([-x if view=='Front' else -y if view=='Left' else x,z],axis=-1)
def plot(ax,arr,view,**kwargs):
 q=proj(arr,view); ax.plot(q[:,0],q[:,1],**kwargs)
def draw(ax,d,v,ribs,view):
 ax.set_aspect('equal');ax.set_xlim(-265,265);ax.set_ylim(780,1515);ax.axis('off')
 for z in range(800,1520,100):
  ax.axhline(z,color='#e0e7e9',lw=.7,zorder=0)
  if view=='Front':ax.text(-260,z+6,str(z),fontsize=6,color=grey)
 ax.axvline(0,color='#d6e1e5',lw=.7)
 for k,xyz in v.items():
  x,z=proj([xyz],view)[0]
  if z<1510: 
   w=19 if k.startswith('C') else 31 if k.startswith('T') else 42
   ax.add_patch(Ellipse((x,z),w,15,fc=bone,ec=navy,lw=.7,zorder=2))
 for i,(curve,cartilage) in ribs.items():
  for sg in ([1] if view=='Left' else [1,-1]):
   c=curve*np.array([sg,1,1])
   plot(ax,c,view,color=navy,lw=1.5,zorder=3)
   plot(ax,c,view,color=bone,lw=.85,zorder=4)
   if cartilage is not None:plot(ax,cartilage*np.array([sg,1,1]),view,color=cart,lw=2,zorder=5)
  if view=='Left':
   u,z=proj([curve[0]],view)[0];ax.annotate(str(i),(u,z),(u+39,z+3),fontsize=7,color=teal,va='center',arrowprops={'arrowstyle':'-','color':teal,'lw':.5})
 # sternum in approximate position; distinguish body / xiphoid schematic.
 z0=d['c7'][2]-29;z1=ribs[7][1][-1,2]
 stern=np.array([(0,d['ribdepth'],z0),(0,d['ribdepth'],z1)])
 if view!='Back':plot(ax,stern,view,color=navy,lw=4,zorder=6);plot(ax,stern,view,color=bone,lw=2.6,zorder=7)
 # clavicle and scapular outline, and head of humerus, prior anchors.
 for sg in ([1] if view=='Left' else [1,-1]):
  def side(x):return np.array(x)*[sg,1,1]
  plot(ax,[side(d['sc']),side(d['ac'])],view,color=bone,lw=5,solid_capstyle='round',zorder=7)
  plot(ax,[side(d['sc']),side(d['ac'])],view,color=navy,lw=.9,zorder=8)
  if view!='Front':
   sca=[side(d['ac']),side((d['ribwidth']*.43,-88,d['c7'][2]-48)),side((d['ribwidth']*.74,-76,d['c7'][2]-191)),side(d['gh'])]
   ax.add_patch(Polygon(proj(sca,view),closed=True,fc=bone,ec=navy,lw=1,zorder=7,alpha=.85))
  gh=side(d['gh']);x,z=proj([gh],view)[0];ax.add_patch(Ellipse((x,z),32,32,fc='white',ec=navy,lw=1,zorder=9));ax.scatter(x,z,color=orange,s=11,zorder=10)
  # Pelvis ring schematic: outline, acetabulum, obturator space
  w=d['pelwidth'];h=d['hip'][2];H=d['asis'][2]
  q=[side(x) for x in [(10,-48,H-20),(w*.68,-29,H+26),(w,18,H-3),(w*.95,40,h+35),(w*.67,58,h-26),(w*.30,71,h-50),(0,84,h-28),(10,-48,H-20)]]
  if view=='Left':q=[(0,y,z) for y,z in [(-55,H+17),(-78,H-18),(-65,h-5),(-36,h-49),(30,h-48),(86,h-28),(75,h+35),(52,H+6),(14,H+24),(-55,H+17)]]
  ax.add_patch(Polygon(proj(q,view),closed=True,fc=bone,ec=navy,lw=1.1,zorder=8))
  x,z=proj([side(d['hip'])],view)[0];ax.add_patch(Ellipse((x,z),43,43,fc='white',ec=navy,lw=1,zorder=9));ax.scatter(x,z,color=orange,s=12,zorder=10)
  if view!='Left':
   u,z=proj([side((w*.44,64,h-22))],view)[0];ax.add_patch(Ellipse((u,z),28,22,fc=bg,ec=navy,lw=.8,zorder=9))
  else:
   u,z=proj([(0,53,h-25)],view)[0];ax.add_patch(Ellipse((u,z),30,22,fc=bg,ec=navy,lw=.8,zorder=9))
 # sacrum and coccyx schematic; connect lumbar region to sacrum with disc mark.
 h=d['hip'][2];sac=np.array(d['sac']);l5=np.array(d['l5s1']);
 if view=='Left':sq=[(0,l5[1]-16,l5[2]),(0,l5[1]+17,l5[2]-4),(0,sac[1]+11,sac[2]-7),(0,sac[1]-8,h-2),(0,sac[1]-25,sac[2]+6)]
 else:sq=[(-35,l5[1],l5[2]),(35,l5[1],l5[2]),(11,sac[1],h+2),(0,sac[1],h-12),(-11,sac[1],h+2)]
 ax.add_patch(Polygon(proj(sq,view),closed=True,fc=bone,ec=navy,lw=1,zorder=9));ax.scatter(*proj([d['l5s1']],view)[0],s=10,color=teal,zorder=10)
 x,z=proj([(0,sac[1],h-19)],view)[0];ax.add_patch(Ellipse((x,z),10,16,fc=bone,ec=navy,lw=.6,zorder=9))
 ax.set_title({'Front':'正面','Left':'左側面（前←）','Back':'背面'}[view],fontproperties=font,fontsize=12,color=navy)
with (p/'rib-numbered-centrelines.csv').open('w',encoding='utf-8-sig',newline='') as f, (p/'vertebral-centres.csv').open('w',encoding='utf-8-sig',newline='') as g:
 w=csv.writer(f);w.writerow(['individual','rib_id','side','vertebral_ref','cartilage_connection_class','curve_length_mm_candidate','status'])
 s=csv.writer(g);s.writerow(['individual','vertebra_id','x_mm','y_mm','z_mm','status'])
 for id,d in persons.items():
  v,r=build(d)
  for k,xyz in v.items():s.writerow([id,k,*[round(float(x),2) for x in xyz],'PROVISIONAL_NOT_MEASURED'])
  for i,(path,cartg) in r.items():
   for side in ['R','L']:w.writerow([id,f'RIB{i:02}_{side}',side,f'T{i}',('DIRECT_STERNAL' if i<=7 else 'INDIRECT_COSTAL_MARGIN' if i<=10 else 'FREE_ANTERIOR_END'),round(np.linalg.norm(np.diff(path,axis=0),axis=1).sum(),1),'SCHEMATIC_NOT_MEASURED'])
  fig=plt.figure(figsize=(12,8.1),facecolor=bg)
  fig.text(.04,.944,f'LIVS  /  {id}  肋骨・脊椎・骨盤　位置と接続の設計模式',fontproperties=font,fontsize=20,color=navy)
  fig.text(.04,.90,'12対の肋骨を別ID化。青緑＝肋軟骨の接続分類、橙＝肩・股関節。断面や接面形状は未確定。',fontproperties=font,fontsize=10,color=teal)
  for j,view in enumerate(['Front','Left','Back']):
   ax=fig.add_axes([.025+j*.33,.19,.31,.64]);draw(ax,d,v,r,view)
  fig.text(.04,.13,'肋骨1〜7：胸骨へ　　8〜10：肋骨弓を介する　　11〜12：前端自由（典型成人構造）',fontproperties=font,fontsize=10,color=navy)
  fig.text(.04,.085,'座標・曲線は全身模式図R01の暫定位置を引き継いだ新規概念値。実測骨長や形状ではなく、関節面の検証も未実施。',fontproperties=font,fontsize=9,color=grey)
  fig.savefig(p/f'{id}-torso-topology.png',dpi=150,facecolor=bg);fig.savefig(p/f'{id}-torso-topology.svg',facecolor=bg)
  plt.close(fig)
