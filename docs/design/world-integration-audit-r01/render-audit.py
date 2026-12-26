import json,matplotlib
matplotlib.use('Agg')
from pathlib import Path
from matplotlib import pyplot as plt,font_manager
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
r=json.loads((D/'gap-summary.json').read_text())
fig,ax=plt.subplots(figsize=(13,7));fig.patch.set_facecolor('#f9fafb')
keys=['候補・部分具体化（未閉鎖）','既存方針/詳細不足（未閉鎖）','原本欠落・再現阻害（未閉鎖）','実物/実機・技術ゲート未達（未閉鎖）'];labels=['候補・部分具体化','詳細不足','原本欠落','実物・技術の証拠不足'];colors=['#3d8d88','#8b9db6','#d99a3c','#b76c69']
chapters=['E','W','L','N','O','A','S','T','U'];names=['序｜体験','共通基盤','01｜リヴ','02｜自然','03｜物・場所','04｜暮らし','05｜社会','06｜継続性','UI・エンジン等']
for y,k in enumerate(chapters):
 left=0
 for s,c in zip(keys,colors):
  n=r['by_chapter'][k].get(s,0)
  if n:
   ax.barh(y,n,left=left,height=.66,color=c)
   ax.text(left+n/2,y,str(n),ha='center',va='center',fontweight='bold',color='white')
  left+=n
ax.set_yticks(range(9),names);ax.invert_yaxis();ax.set_xlim(0,16);ax.set_xticks(range(0,17,2));ax.set_xlabel('旧未決台帳の作業束（99束）');ax.grid(axis='x',alpha=.16)
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in colors],labels,loc='lower center',bbox_to_anchor=(.5,-.25),ncol=4,frameon=False)
fig.suptitle('LIVS WORLD100 ｜ 世界設計・全章の統合監査',x=.035,y=.975,ha='left',fontsize=22,fontweight='bold')
fig.text(.035,.895,'11,922件の保存データ照合に合格 ／ 自然計算の22候補配列は現行版から未回収',fontsize=13)
fig.text(.035,.035,'束の主状態：44 部分具体化 / 33 詳細不足 / 7 原本欠落 / 15 実物・技術証拠不足。完成率ではない。',fontsize=11,color='#596477')
fig.subplots_adjust(left=.18,right=.96,top=.82,bottom=.23)
fig.savefig(D/'world100-audit.png',dpi=150,facecolor=fig.get_facecolor())
