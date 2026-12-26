import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
import numpy as np,json
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'household-review.json'))
fig=plt.figure(figsize=(12.9,8.8),facecolor='#f3f5f5')
fig.text(.045,.949,'LIVS / WORLD76　ミナシロの生活費候補',fontsize=23,weight='bold',color='#173149')
fig.text(.045,.909,'1世界月＝14日 ｜ 1リン（MNR）は整数 ｜ 飲料150リン・食事800リンの額面感',fontsize=13,color='#476171')
fig.text(.045,.856,'1世界月の収入と支出（5家計の試算）',fontsize=15,weight='bold',color='#173149')
ax=fig.add_axes([.23,.51,.67,.30]);ax.set_facecolor('#f3f5f5')
y=np.arange(len(r));income=[x['baseline']['net_income']/10000 for x in r];spend=[x['baseline']['expenditure']/10000 for x in r]
ax.barh(y-.15,income,.25,color='#29918c');ax.barh(y+.15,spend,.25,color='#e5a05d')
for yi,v1,v2 in zip(y,income,spend):
 ax.text(v1+.12,yi-.15,f'{v1:.2f}',va='center',fontsize=10,color='#173149')
 ax.text(v2+.12,yi+.15,f'{v2:.2f}',va='center',fontsize=10,color='#173149')
ax.set_yticks(y,[x['label'] for x in r],fontsize=11);ax.invert_yaxis();ax.set_xlim(0,20.5);ax.set_xlabel('万リン / 14日',fontsize=10)
ax.xaxis.grid(True,alpha=.18);ax.set_axisbelow(True);ax.tick_params(axis='y',length=0)
for s in ax.spines.values():s.set_visible(False)
ax.legend(handles=[Patch(color='#29918c',label='手取り・援助等の収入'),Patch(color='#e5a05d',label='支出')],loc='lower right',frameon=False,fontsize=10)
fig.text(.045,.44,'残額を比較：通常条件と負担が重なった場合',fontsize=14,weight='bold',color='#173149')
ax2=fig.add_axes([.23,.13,.67,.27]);ax2.set_facecolor('#f3f5f5')
a=[x['baseline']['remaining']/10000 for x in r];b=[x['stress']['combined']['remaining']/10000 for x in r]
ax2.barh(y-.15,a,.24,color='#29918c');ax2.barh(y+.15,b,.24,color='#c46158');ax2.axvline(0,color='#55717f',lw=.8)
for yi,v1,v2 in zip(y,a,b):
 for v,dy in [(v1,-.15),(v2,.15)]: ax2.text(v+(.10 if v>=0 else -.10),yi+dy,f'{v:+.2f}',ha='left' if v>=0 else 'right',va='center',fontsize=9.5,color='#173149')
ax2.set_yticks(y,[x['label'] for x in r],fontsize=11);ax2.invert_yaxis();ax2.set_xlim(-7.2,5.2);ax2.set_xlabel('万リン / 14日',fontsize=10);ax2.tick_params(axis='y',length=0);ax2.xaxis.grid(True,alpha=.18);ax2.set_axisbelow(True)
for s in ax2.spines.values():s.set_visible(False)
ax2.legend(handles=[Patch(color='#29918c',label='通常の残額'),Patch(color='#c46158',label='家賃・食費+20% / 勤務16h減')],loc='lower right',frameon=False,fontsize=9)
fig.text(.045,.046,'通常の標準単身：手取り104,960 − 生活費78,060 ＝ 26,900リン。条件が悪化すると不足も生じる。',fontsize=11,color='#173149',weight='bold')
fig.text(.045,.02,'架空の設計価格・比較用控除、学費・特殊費用などは一部未計上。実際の物価・税・供給・ゲームプレイ未検証。',fontsize=9,color='#476171')
fn=P/'LIVS-MINASHIRO-BUDGET-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
