from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
p=Path(__file__).parent
root=p.parent
src=root/'human-liv-adult-reference-r02/original-hair-off-draft.png'
if not src.exists():src=root/'generated_images/exec-3101698e-cee1-4367-926d-2fcf30f23b16.png'
original=Image.open(src)
bg='#f6f5ef';ink='#173747'
fig,axes=plt.subplots(2,4,figsize=(18,12),facecolor=bg)
# Crop extents recorded in source coordinates. Keep image aspect ratio; no shape deformation.
for i,(person,height,orig_box,ht,fl,boxes,tops,floors) in enumerate([
 ('M01',1800,(188,90,535,985),105,973,[(170,15,465,995),(610,15,890,995),(985,15,1415,995)],[26,26,26],[983,984,985]),
 ('F01',1700,(533,140,815,985),153,973,[(245,20,465,975),(635,20,865,975),(980,20,1360,975)],[32,32,32],[963,963,964])]):
 hidden=Image.open(p/(person+'-hidden-angle-draft.png'))
 for j,ax in enumerate(axes[i]):
  if j==0:im=original.crop(orig_box);top=ht-orig_box[1];floor=fl-orig_box[1];title='正面：髪なし原画補完'
  else:
   box=boxes[j-1];im=hidden.crop(box);top=tops[j-1]-box[1];floor=floors[j-1]-box[1];title=['解剖学的左（鼻←）','解剖学的右（鼻→）','背面'][j-1]+'：新規候補'
  r=height/(floor-top);ax.imshow(im,extent=[-im.width*r/2,im.width*r/2,(floor-im.height)*r,floor*r]);ax.set_xlim(-430,430);ax.set_ylim(-30,1850);ax.axhline(0,color=ink,lw=1.1)
  for z in range(200,1801,200):ax.axhline(z,color='#6792a1',alpha=.45,lw=.7)
  ax.set_title(person+' '+title,fontsize=12,color=ink,weight='bold');ax.set_yticks(range(0,1801,200));ax.set_xticks([]);ax.tick_params(labelsize=8)
  if j==0:ax.set_ylabel('仮身長換算 mm',fontsize=10)
fig.suptitle('成人男女の四面図照合｜正面を描き直さず、未知の角度のみ補完',fontsize=21,weight='bold',color=ink)
fig.text(.5,.02,'全図を共通のmm表示倍率で並べた2D候補。見えていた原画の顔と身体を正本とし、側背面・髪なし・衣服下は未確定。実測・同一3Dの投影ではない。',ha='center',fontsize=11,color=ink)
fig.tight_layout(rect=[0,.04,1,.95]);fig.savefig(p/'turnaround-aligned-r03.png',dpi=150)
