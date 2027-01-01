import json, pathlib,csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
P=pathlib.Path(__file__).parent;S=P.parent/'supply';R=P.parent/'representative';C=P.parent/'climate'
plt.rcParams['font.family']='Noto Sans CJK JP'
a=json.load(open(S/'audit-results.json'))
b=a['consumed_food_candidate_world'];p0=b['PRIORITY_TRADE_NO_NEW_SOURCE'];pwater=b['PRIORITY_TRADE_WATER25'];p1=a['P1_fixed_P0_deliveries_sensitivity']
fig,axs=plt.subplots(1,2,figsize=(12,6),dpi=150,gridspec_kw={'width_ratios':[1,1.2]})
fig.suptitle('177国の食料供給｜設計候補と人口感度（実供給ではない）',fontsize=17,weight='bold')
labels=['P0\n新水源なし','P0\n仮の追加水源','P1人口\nP0配送固定']
vals=[p0['served_pct'],pwater['served_pct'],p1['served_pct']]
cols=['#4b88b3','#dca149','#b85e61']
ax=axs[0];ax.scatter(range(3),vals,c=cols,s=160,zorder=3);ax.plot(range(3),vals,color='#acafb7',lw=1.3,ls=':',zorder=1)
for i,z in enumerate(vals):ax.annotate(f'{z:.2f}%',(i,z),xytext=(0,9),textcoords='offset points',ha='center',fontsize=12)
ax.set_xticks(range(3),labels);ax.set_ylim(89,101);ax.set_ylabel('需要に対する供給候補率 (%)');ax.axhline(100,color='#555',ls='--');ax.grid(axis='y',alpha=.28);ax.set_title('同じ5億人でも人口配置で変化',fontsize=13)
rows=list(csv.DictReader(open(S/'priority-shortage-top20.tsv'),delimiter='\t'))[:5];ax=axs[1];v=[int(r['gap_kg'])/1e9 for r in rows];lab=[r['country_id']+' '+r['name'] for r in rows];bars=ax.barh(lab[::-1],v[::-1],color=['#7da8c8']*3+['#d58956']*2);ax.bar_label(bars,fmt='%.3f',padding=3);ax.set_xlabel('P0の年間不足量（十億kg）');ax.set_title('不足量の上位国（候補）',fontsize=13);ax.grid(axis='x',alpha=.25);ax.set_xlim(0,max(v)*1.18)
fig.text(.04,.025,'P0の不足の57.54%はN03・N06に集中。P1は配送量を再最適化せず固定した感度試験。いずれも実気候・実供給は未成立。',fontsize=10,color='#334155')
fig.tight_layout(rect=(0,.06,1,.92));fig.savefig(P/'supply-review.png');fig.savefig(P/'supply-review.svg');plt.close(fig)

# Three actual streams, figures not completion percentages.
fig,ax=plt.subplots(figsize=(11,7.5),dpi=150);fig.patch.set_facecolor('#f7f9fc');ax.set_xlim(0,11);ax.set_ylim(0,7.5);ax.axis('off')
def box(x,y,w,h,title,text,col,edge):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.08,rounding_size=.10',facecolor=col,edgecolor=edge,lw=1.6))
 ax.text(x+.17,y+h-.22,title,fontsize=13,weight='bold',va='top',color='#162c46')
 ax.text(x+.17,y+h-.68,text,fontsize=10.3,va='top',linespacing=1.5,color='#253a50')
def arrow(a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color='#64758d',lw=1.5))
ax.text(.3,7.15,'LIVS｜並行設計 R01の実証境界',fontsize=22,weight='bold',color='#162c46')
ax.text(.3,6.73,'保存された原本からの設計・限定検証。実装の完成率ではない。',fontsize=13,color='#40536b')
box(.35,4.7,3.2,1.65,'自然・世界','177国×12月、20取水点\n1・7月の流域再計算\n未達：実全球気候','#dcecf7','#4b88b3')
box(3.9,4.7,3.2,1.65,'人口・供給','同一5億人・P0/P1分離\n旧計画の供給・物流再評価\n未達：実供給・受領','#ffe9cc','#dca149')
box(7.45,4.7,3.2,1.65,'代表実証','2配置・各3席／8候補ID\n寸法・接近・合成予約\n未達：実人体・実着座','#e7efdc','#8ca65d')
for x in [1.95,5.5,9.05]:arrow((x,4.66),(x,4.28))
box(.35,2.9,10.3,1.32,'共通参照解決・入出力境界','既存134型（116＋18）／85型の合成参照テスト／49型は権威アダプタが必要\n177国ID結合・2364候補行の実供給拒否・8候補物体の実行拒否','#e1e7f0','#64758d')
arrow((5.5,2.84),(5.5,2.46))
box(.35,.83,10.3,1.57,'次に進む条件（制作承認AUTHはまだ）','全球の物理再統合 → 独立気候検証 → 容量・供給条件／参照・人体・物体入力・生活UIを並行\nテスト結果を権威台帳と結び、実装・Windows・本人試遊を別ゲートで検証。','#f1e4ee','#9671a4')
ax.text(.35,.38,'既決32章・18基盤・全177国・採用済みEX01/D200/L01〜L07は維持。',fontsize=11,color='#40536b')
fig.savefig(P/'parallel-review.png',bbox_inches='tight',pad_inches=.2);fig.savefig(P/'parallel-review.svg',bbox_inches='tight',pad_inches=.2);plt.close(fig)
