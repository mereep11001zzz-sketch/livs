from pathlib import Path
import csv,numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
p=Path(__file__).parent;root=p.parent
ink='#173747';bg='#f6f5ef'
def resolve(repo_rel,local_rel):
 q=root/repo_rel
 return q if q.exists() else root/local_rel
rows=list(csv.DictReader((p/'face-landmarks.csv').open()))
metrics=[]
for person in ['M01','F01']:
 vals={}
 for s in ['original','candidate']:
  d={r['feature']:(float(r['x_px']),float(r['y_px'])) for r in rows if r['individual']==person and r['source']==s}
  eye=d['pupil_screen_right'][0]-d['pupil_screen_left'][0]
  vals[s]={'瞳孔間距離比・顎高':(d['chin_tip'][1]-d['pupil_screen_left'][1])/eye,'鼻幅':(d['nose_wing_right'][0]-d['nose_wing_left'][0])/eye,'口幅':(d['mouth_corner_right'][0]-d['mouth_corner_left'][0])/eye,'頬外形幅':(d['cheek_outline_right'][0]-d['cheek_outline_left'][0])/eye}
 for m,v in vals['original'].items():
  k=vals['candidate'][m];metrics.append([person,m,v,k,k-v,'目視暫定／原画一致未合格'])
with (p/'face-ratios.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['個体','項目','原画比','候補比','差','判定']);w.writerows(metrics)
body=list(csv.DictReader((p/'body-landmarks.csv').open()))
out=[]
for r in body:
 h=float(r['floor_px'])-float(r['top_px']);person=r['individual'];target=1800 if person=='M01' else 1700
 for m,l in [('肩幅','shoulder'),('腰外形幅','waist')]:
  if r[l+'_left_px']:ratio=(float(r[l+'_right_px'])-float(r[l+'_left_px']))/h;out.append([person,r['source'],r['view'],m,ratio,ratio*target,'見かけの換算値／実寸未検証'])
 for m,l in [('顎高','chin'),('肘高','elbow'),('手首高','wrist'),('膝高','knee')]:
  if r[l+'_y_px']:ratio=(float(r['floor_px'])-float(r[l+'_y_px']))/h;out.append([person,r['source'],r['view'],m,ratio,ratio*target,'見かけの換算値／関節中心ではない'])
with (p/'body-ratios.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['個体','元画像','方向','項目','身長比','仮身長換算mm','判定']);w.writerows(out)
# Analytic face comparison: raw artwork only displayed at a common pupil spacing
fig,axs=plt.subplots(2,2,figsize=(10,10),facecolor=bg)
im=Image.open(resolve('human-liv-style-alignment-r01/head-turnaround-style-draft.png','livs-style-alignment-r01/head-turnaround-style-draft.png'))
for i,person in enumerate(['M01','F01']):
 for j,s in enumerate(['original','candidate']):
  ax=axs[i,j];d={r['feature']:(float(r['x_px']),float(r['y_px'])) for r in rows if r['individual']==person and r['source']==s}
  pic=Image.open(p/('approved-M01-face-crop.png' if i==0 else 'approved-F01-face-crop.png')) if s=='original' else im.crop((25,70 if i==0 else 522,389,504 if i==0 else 956))
  x0=(d['pupil_screen_left'][0]+d['pupil_screen_right'][0])/2;y0=d['pupil_screen_left'][1];scale=d['pupil_screen_right'][0]-d['pupil_screen_left'][0]
  ax.imshow(pic,extent=[-x0/scale,(pic.width-x0)/scale,(pic.height-y0)/scale,-y0/scale]);ax.set_xlim(-1.65,1.65);ax.set_ylim(2.12,-1.45);ax.axhline(0,c='#7292a1',lw=1)
  for name,(x,y) in d.items():ax.scatter((x-x0)/scale,(y-y0)/scale,c='#2a7b98',s=20,edgecolors='white',linewidths=.4)
  ax.set_title(person+'　'+('採用原画' if j==0 else '頭部候補（不合格）'),color=ink,fontweight='bold');ax.axis('off')
fig.suptitle('原画と髪なし候補の顔照合｜瞳孔間距離で整列',fontsize=19,weight='bold',color=ink);fig.text(.5,.02,'点は目視位置。肌・顔の変形や補正は行っていない。髪で隠れた部分は未確定。',ha='center',fontsize=11,color=ink)
fig.tight_layout(rect=[0,.05,1,.95]);fig.savefig(p/'face-landmark-comparison.png',dpi=145)
# Whole-body display with floor and target height ratio preserved, explicitly 2D only.
fig,axs=plt.subplots(2,2,figsize=(10,12),facecolor=bg)
original=Image.open(resolve('human-liv-adult-reference-r02/original-hair-off-draft.png','generated_images/exec-3101698e-cee1-4367-926d-2fcf30f23b16.png'))
cand=Image.open(resolve('human-liv-style-alignment-r01/body-hairless-style-draft.png','livs-style-alignment-r01/body-hairless-style-draft.png'))
for i,(person,target,origbox,cbox) in enumerate([('M01',1800,(180,90,540,985),(160,120,400,665)),('F01',1700,(530,140,820,985),(185,688,375,1176))]):
 for j,(pic,top,floor) in enumerate([(original.crop(origbox),105 if i==0 else 153,973),(cand.crop(cbox),125 if i==0 else 693,661 if i==0 else 1173)]):
  ax=axs[i,j];boxy=(origbox if j==0 else cbox)[1];floorrel=floor-boxy;scale=target/(floor-top)
  ax.imshow(pic,extent=[-pic.width*scale/2,pic.width*scale/2,(floorrel-pic.height)*scale,floorrel*scale]);ax.set_xlim(-400,400);ax.set_ylim(-20,1850);ax.axhline(0,c=ink,lw=.9)
  for h in range(200,1801,200):ax.axhline(h,c='#5c8d9c',lw=.5,alpha=.5)
  ax.set_title(person+'　'+('原画髪なし補完' if j==0 else '全身候補（不合格）'),fontsize=13,color=ink);ax.set_ylabel('仮身長換算 mm');ax.set_xticks([]);ax.set_yticks(range(0,1801,200))
fig.suptitle('全身照合｜M01=1800mm/F01=1700mmの仮換算',fontsize=18,weight='bold',color=ink);fig.text(.5,.017,'画像の表示倍率だけを調整。骨格/衣服下の真の実寸を確定する図ではない。',ha='center',fontsize=10,color=ink)
fig.tight_layout(rect=[0,.04,1,.96]);fig.savefig(p/'body-landmark-comparison.png',dpi=145)
