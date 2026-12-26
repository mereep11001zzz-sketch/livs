#!/usr/bin/env python3
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
P=Path(__file__).resolve().parent
a=json.load(open(P/'front-review.json'));b=json.load(open(P/'balanced-review.json'))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(10,10),facecolor='#f6f3ec')
fig.text(.06,.956,'LIVS  |  前線・降水の比較',fontsize=24,weight='bold',color='#183f4a')
fig.text(.06,.911,'地形・気温・風・海陸比は共通  /  降水条件のみ変更',fontsize=12,color='#526d73')
fig.text(.06,.855,f"基準 15/17   →  試験1 {a['after_count']}/17   →  試験2 {b['after_count']}/17",fontsize=20,weight='bold',color='#183f4a')
fig.text(.06,.815,f"既成立地域の退行：試験1 {len(a['regressed'])}地域 / 試験2 {len(b['regressed'])}地域　地域間差：ともに5/5",fontsize=12,color='#526d73')
names=['C2-M','C5-S','C3-S']
for i,k in enumerate(names):
    row=next(x for x in a['regions'] if x['id']==k);rb=next(x for x in b['regions'] if x['id']==k)
    values=[row['before']['p'],row['after']['p'],rb['after']['p']]
    low,high=row['criteria']['p']
    ax=fig.add_axes([.25,.595-i*.181,.66,.108])
    ax.axvspan(low,high,color='#cde4cf',alpha=.5)
    ax.axvline(low,color='#528566',linestyle='--',lw=1)
    ax.barh([2,1,0],values,color=['#84999a','#c18b58','#377d83'],height=.55)
    for j,v in enumerate(values):ax.text(v+10,2-j,f'{v:.0f}',va='center',fontsize=11,color='#203b42')
    xmax=max(high if high<800 else max(values)*1.2, max(values)*1.16,low*1.25)
    ax.set_xlim(0,xmax);ax.set_yticks([2,1,0],['基準','試験1','試験2'],fontsize=10)
    ax.set_title(row['name']+f'  |  最低 {low} mm',loc='left',fontsize=13,weight='bold',color='#183f4a')
    ax.tick_params(axis='x',labelsize=9);ax.set_facecolor('#fbfaf6');ax.spines[['top','right','left']].set_visible(False)
fig.text(.06,.117,'試験1：前線・風の収束に応じ降水を追加',fontsize=11,color='#526d73')
fig.text(.06,.087,'試験2：前線の強さを緩和し、従来の海上降水との二重計算を調整',fontsize=11,color='#526d73')
result='比較条件を満たす候補（正式採用ではない）' if b['candidate_usable'] else '既成立地域を守るため、基準を維持する'
fig.text(.06,.05,result,fontsize=13,weight='bold',color='#247354' if b['candidate_usable'] else '#a44c3c')
fig.text(.06,.016,'mm/比較年。気象の物理実証・ゲーム内の気候・生態の確定ではない。',fontsize=10,color='#526d73')
f=P/'LIVS-WORLD-CLIMATE-FRONTS-01.png';fig.savefig(f,dpi=125,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(f,optimize=True)
