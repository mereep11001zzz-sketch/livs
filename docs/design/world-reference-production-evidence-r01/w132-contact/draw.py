from pathlib import Path
import json,csv
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib import font_manager
P=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
prof=list(csv.DictReader(open(P/'profiles.csv')))
result=list(csv.DictReader(open(P/'contact-results.csv')))
fig,(ax,bx,cx)=plt.subplots(1,3,figsize=(17,6),layout='constrained')
# Side-view seat with seat/under-table relationships
ax.add_patch(Rectangle((.1,.41),.50,.04,color='#a27d4f'))
ax.add_patch(Rectangle((.10,0),.05,.41,color='#a27d4f'))
ax.add_patch(Rectangle((.55,0),.05,.41,color='#a27d4f'))
ax.add_patch(Rectangle((.05,.45),.05,.45,color='#a27d4f'))
ax.add_patch(Rectangle((.64,.70),.60,.04,color='#364b5e'))
ax.add_patch(Rectangle((1.18,0),.06,.70,color='#364b5e'))
for i,p in enumerate((prof[0],prof[3])):
 h=float(p['thigh_thickness']);k=float(p['buttock_knee_length'])
 col=['#1a856d','#be7850'][i]
 ax.add_patch(Rectangle((.12,.45),k,h,fill=False,linewidth=2,edgecolor=col))
 ax.plot([.12+k-.04,.12+k-.04],[.45,.015],ls='--',color=col)
 ax.text(.10,.97+i*.10,f"{p['id']} 膝上余裕",color=col,fontsize=12)
ax.text(.67,.77,'FX03 下面0.70m')
ax.text(.12,.33,'FX02 座面0.45m')
ax.set(xlim=(0,1.30),ylim=(0,1.18),aspect='equal',xlabel='奥行 m',ylabel='高さ m',title='着席の側面包絡（接触の証明ではない）')
# 3D reach projection (y,z only); bars illustrate independent reach
for p,col in [(prof[1],'#1a856d'),(prof[5],'#be7850')]:
 bx.add_patch(Circle((0,float(p['shoulder_h'])),float(p['arm_reach']),fill=False,lw=2,edgecolor=col,label=p['id']))
bx.scatter([.30,.725,.30,1.00],[1.45,1.45,.9,.9],marker='x',s=80,color='#263b53',label='対象点')
bx.add_patch(Rectangle((.30,0),.45,1.80,fill=False,ls=':'))
bx.set(xlim=(-.1,1.15),ylim=(.4,2.25),aspect='equal',xlabel='前方距離 m',ylabel='高さ m',title='同身長でも腕長が異なる候補')
bx.legend(loc='lower right')
# result heatmap
import numpy as np
cases=['FX02 hip clearance','FX02 seat height mismatch abs','FX02 nominal static mass','FX03 under-table thigh height','FX01 body width','FX01 carry_side width','FX06 near reach','FX13 grasp aperture','FX15 full box simple carry','STEP .16m rise + .03 clearance','RAMP static mu=0.02','RAMP static mu=0.1']
names=['尻幅','座面高','荷重','机下','戸通過','横持ち','台への到達','容器幅','箱重量','段差','坂 μ=.02','坂 μ=.10']
mapr={(x['body'],x['case']):x['condition_pass']=='True' for x in result}
mat=np.array([[mapr[p['id'],c] for p in prof] for c in cases],int)
from matplotlib.colors import ListedColormap
cx.imshow(mat,cmap=ListedColormap(['#d48a74','#79ac97']),aspect='auto',vmin=0,vmax=1)
cx.set_xticks(range(len(prof)),[p['id'] for p in prof],rotation=40,ha='right')
cx.set_yticks(range(len(cases)),names)
for y in range(mat.shape[0]):
 for x in range(mat.shape[1]):cx.text(x,y,'○' if mat[y,x] else '×',ha='center',va='center')
cx.set_title('代表12条件（全23条件/人）')
fig.suptitle('WORLD132｜寸法候補と人体包絡を分離した設計診断',fontsize=20)
fig.text(.5,.01,'緑＝候補式を満たす　赤＝条件不足。実人体寸法、力、動作、構造強度、ゲーム合格は未検証。',ha='center',fontsize=12)
fig.savefig(P/'WORLD132-contact.png',dpi=150)
