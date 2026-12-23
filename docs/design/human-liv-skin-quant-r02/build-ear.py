import csv,json,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
p=pathlib.Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.loads((p/'input.json').read_text())
with (p/'ear-measurements.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['site','quantity','unit','mean','SD_if_reported','sample_method','source']);w.writerows(d['ear'])
fig,axs=plt.subplots(3,1,figsize=(10,9.5),dpi=130,facecolor='#f8f7f4',gridspec_kw={'height_ratios':[1,1,1.2]})
fig.subplots_adjust(left=.25,right=.94,top=.85,bottom=.12,hspace=.6)
fig.text(.07,.965,'LIVS | 耳の構造と部位差',fontsize=23,weight='bold',color='#142838')
fig.text(.07,.925,'外形・耳甲介の深さ・軟骨厚・圧縮応答は別の量。耳の再現には複数面が必要。',fontsize=11,color='#415467')
def plot(ax,rows,title,xlabel):
    y=np.arange(len(rows));v=[r[3] for r in rows];err=[r[4] for r in rows]
    ax.barh(y,v,color=['#d89768' if '女性' in r[0] else '#5c8292' for r in rows],height=.54)
    if all(x is not None for x in err): ax.errorbar(v,y,xerr=err,fmt='none',color='#334958',capsize=4,linewidth=1.2)
    for i,x in enumerate(v):ax.text(x-.035,i-.15,f'{x:g}',va='center',ha='right',fontsize=9,color='#142838',weight='bold')
    ax.set_yticks(y,[r[0] for r in rows]);ax.invert_yaxis();ax.set_title(title,loc='left',fontsize=13,weight='bold')
    ax.set_xlabel(xlabel);ax.spines[['top','right']].set_visible(False);ax.grid(axis='x',alpha=.2)
plot(axs[0],d['ear'][3:5],'01 | 耳甲介の最大深さ（2014年・標本）','mm（平均 ± SD）')
plot(axs[1],d['ear'][5:9],'02 | 軟骨の厚さ（2014・2015年、別研究）','mm（平均 ± SD）')
plot(axs[2],d['ear'][9:],'03 | 軟骨の圧縮応答（2016年・標本）','MPa（平均 ± SD）')
fig.text(.07,.055,'注：異なる測定法・集団を混ぜて一つの耳の厚さにしない。耳の輪郭や付け根は未計測。',fontsize=10)
fig.text(.07,.032,'出典：PMID 25438278 / 25857686 / 27417940。実物の耳の形状・ゲーム動作は未検証。',fontsize=9)
fig.savefig(p/'ear-reference.png',bbox_inches='tight',dpi=130)
print('ear_reference: 14 numeric rows, reference only')

