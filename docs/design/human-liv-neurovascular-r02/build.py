from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
P=Path(__file__).parent
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def read(p):
 with (P/p).open() as g:return list(csv.DictReader(g))
m=read('surface-sensory.csv');nums=read('measurements.csv')
blue='#397e92';orange='#bc7952';c='#17394a';light='#72939f'
fig,axs=plt.subplots(1,2,figsize=(14,7.5),facecolor='#f4f3ed')
a=axs[0];y=np.arange(len(m))
a.barh(y-.17,[float(r['P14_fig2_approx_touch_cm']) for r in m],height=.31,color=blue,label='触覚')
a.barh(y+.17,[float(r['P14_fig2_approx_pain_cm']) for r in m],height=.31,color=orange,label='痛覚')
a.set_yticks(y,[r['area'] for r in m],fontproperties=f,fontsize=11);a.invert_yaxis();a.grid(axis='x',alpha=.25);a.set_xlim(0,4.3)
a.set_title('触覚と痛覚の空間分解能を分ける',fontproperties=f,fontsize=17,color=c);a.set_xlabel('同時2点識別の距離 (cm)',fontproperties=f);a.legend(prop=f,loc='lower right')
a=axs[1]
r=[x for x in nums if x['measure']=='血液量/除脂肪体重'];y=np.arange(len(r))
labels=['若年活動者 女性','若年活動者 男性','広い年齢層 女性','広い年齢層 男性']
# Data rows B19 F/M, B23 F/M
for i,x in enumerate(r):
 val=float(x['value']);sd=float(x['SD']);a.errorbar(val,i,xerr=sd,fmt='o',markersize=8,capsize=5,color=blue if i<2 else light,lw=2)
 a.text(val,i-.19,f'{val:.1f} ± {sd:.1f}',ha='center',va='bottom',color=c,fontsize=10)
a.set_yticks(y,labels,fontproperties=f,fontsize=11);a.set_ylim(-.55,3.55);a.invert_yaxis();a.set_xlim(80,135);a.grid(axis='x',alpha=.25)
a.set_title('血液量は除脂肪体重とも比較する',fontproperties=f,fontsize=17,color=c)
a.set_xlabel('mL / kg 除脂肪体重',fontproperties=f)
fig.suptitle('感覚・循環の個体差｜身体の部位・構造と結び付ける',fontproperties=f,fontsize=23,color=c,y=.96)
fig.text(.5,.085,'左：Mancini 2014 図2の棒の概算（16名・同時刺激）。右：血液量研究2019/2023の平均±SD。',fontproperties=f,fontsize=11,ha='center',color=c)
fig.text(.5,.05,'測定条件・年齢・身体構成を分ける。これらはゲーム上の個体の固定値・臨床判定・人体3Dの証明ではない。',fontproperties=f,fontsize=10.5,ha='center',color='#9c4e26')
fig.subplots_adjust(left=.10,right=.96,top=.79,bottom=.22,wspace=.48)
fig.savefig(P/'sense-circulation-review.png',dpi=145)
