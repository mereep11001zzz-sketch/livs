import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,ax=plt.subplots(figsize=(10,14),dpi=150)
fig.patch.set_facecolor('#f7f9fc');ax.set_facecolor('#f7f9fc');ax.set_xlim(0,10);ax.set_ylim(0,14);ax.axis('off')
def box(x,y,w,h,title,desc,fill,edge='#48556d'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.12,rounding_size=0.12",facecolor=fill,edgecolor=edge,linewidth=1.5))
 ax.text(x+.22,y+h-.23,title,fontsize=14,weight='bold',va='top',color='#162c46')
 ax.text(x+.22,y+h-.72,desc,fontsize=10.5,va='top',color='#253a50',linespacing=1.35)
def arrow(a,b):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color='#64758d',lw=1.8))
ax.text(.3,13.7,'LIVS｜全体工程の見直し案',fontsize=24,weight='bold',color='#162c46')
ax.text(.3,13.28,'設計の採用 ≠ 実装の合格 ≠ 本人の試遊・受入れ',fontsize=14,color='#40536b')
box(.5,11.45,9,1.4,'A｜共通規格・体験設計　基準あり','32章／280詳細度／18基盤・保存・権限・時間・操作\n既決内容を維持し、変更は差分台帳へ','#d9ecdd','#4a9362')
arrow((5,11.42),(5,11.1))
box(.5,9.3,4.3,1.65,'B｜世界成立条件　進行中','177国・地理・経済・自然\n気候 → 水・農業・物流\n未達：全球物理・供給','#ffe8c7','#c18028')
box(5.2,9.3,4.3,1.65,'C｜制作入力　並行準備','参照・寸法・素材・UI\n採用済みEX01・D200・L01〜07\n未達：実原本・合格条件','#fff0d8','#c18028')
arrow((2.65,9.27),(2.65,8.97)); arrow((7.35,9.27),(7.35,8.97))
box(.5,7.65,9,1.15,'D｜本人による本制作の再開承認（AUTH）','設計・入力・合格条件を照合。現時点では未承認。','#e6e9f0')
for x in [2,5,8]:arrow((x,7.6),(x,7.22))
box(.5,5.45,2.8,1.6,'E1｜ヒトリヴ','人体・関節・運動\n知覚・表情・学習','#e1e9f8')
box(3.6,5.45,2.8,1.6,'E2｜世界・生活','自然・物・施設\n経済・交通・社会','#e1e9f8')
box(6.7,5.45,2.8,1.6,'E3｜独自基盤','入力・描画・物理\nAI・同期・保存','#e1e9f8')
for x in [2,5,8]:arrow((x,5.4),(x,5.04))
box(.5,3.35,9,1.6,'F｜代表街区＋Windows実機','相互動作・正常／境界／失敗試験、入力・保存復元・実FPS\n実際に遊べる状態を本人が確認。全世界合格とは別。','#e1e9f8')
arrow((5,3.3),(5,2.94))
box(.5,1.25,9,1.6,'G｜全世界拡張・最終合格','177国／5億恒久ID／100人マルチ／遠隔粗処理・詳細復元\n規模検証はFと並行可。最終合格はF・G双方が必要。','#e1e9f8')
ax.text(.5,.68,'見直しの焦点：Bの粒子研究だけを無期限に続けない。Cを並行し、世界に必要な精度へ戻す。',fontsize=10.5,color='#40536b')
fig.savefig('roadmap-review.png',bbox_inches='tight',pad_inches=.25)
