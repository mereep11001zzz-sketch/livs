import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from PIL import Image
from pathlib import Path
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(12.6,8.8),facecolor='#f3f5f5')
fig.text(.045,.945,'LIVS / WORLD74　少し進んだ未来',fontsize=23,weight='bold',color='#15354b')
fig.text(.045,.906,'現代の延長（2030年代〜2040年頃の雰囲気）｜ 172国の地域差・新旧の暮らしを維持',fontsize=13,color='#476171')
ax=fig.add_axes([.045,.365,.91,.49]);ax.axis('off');ax.set_xlim(0,1);ax.set_ylim(0,1)
rows=[('暮らし','スマートフォン・家電・手仕事','AIの予定補助・限定的な家事ロボット'),('移動','自家用車・電車・バス・船','一部区域で条件付き自動運転・運行支援'),('仕事','工場・店舗・倉庫・人による作業','協働ロボット・搬送支援・少量生産'),('健康・福祉','病院で診療・検査・介助','早期発見支援・身体に合わせた補助機器'),('教育・創作','学校・書籍・映像・音楽・ゲーム','AI教材・軽量XR・共同制作'),('自然・設備','電気・水道・農業・修理','地域電力網・農業観測・設備診断')]
ax.text(.02,.96,'分野',fontsize=12,weight='bold',color='#173149');ax.text(.23,.96,'今に近い生活',fontsize=13,weight='bold',color='#173149');ax.text(.60,.96,'少し先の技術（条件付き）',fontsize=13,weight='bold',color='#146a70')
for i,(label,a,b) in enumerate(rows):
 y=.82-i*.14
 ax.add_patch(FancyBboxPatch((.005,y-.062),.99,.115,boxstyle='round,pad=.006,rounding_size=.014',fc='#e4ecec' if i%2==0 else '#eaf0f0',ec='none'))
 ax.text(.02,y,label,fontsize=12,color='#173149',va='center',weight='bold')
 ax.text(.23,y,a,fontsize=11,color='#173149',va='center')
 ax.text(.60,y,b,fontsize=11,color='#146a70',va='center')
fig.text(.045,.32,'リヴが実際に使える条件',fontsize=16,weight='bold',color='#15354b')
ax2=fig.add_axes([.045,.146,.91,.155]);ax2.axis('off');ax2.set_xlim(0,1);ax2.set_ylim(0,1)
steps=[('発明・研究','技術が存在'),('製造・供給','実物と事業者'),('地域設備','電力・通信・交通'),('利用条件','資格・費用・契約'),('実際の体験','操作・失敗・代替')]
for i,(t,s) in enumerate(steps):
 x=i*.20
 ax2.add_patch(FancyBboxPatch((x+.01,.24),.175,.60,boxstyle='round,pad=.008,rounding_size=.02',fc='#d6e9e7' if i==4 else '#e2e9ed',ec='none'))
 ax2.text(x+.097,.63,t,ha='center',va='center',fontsize=12,weight='bold',color='#15354b')
 ax2.text(x+.097,.41,s,ha='center',va='center',fontsize=10,color='#476171')
 if i<4:ax2.annotate('',xy=(x+.211,.54),xytext=(x+.184,.54),arrowprops=dict(arrowstyle='->',color='#4a6d7b',lw=1.7))
fig.text(.045,.11,'技術24分野・172国の産業候補・8つの製品/サービス価値連鎖を準備。',fontsize=13,color='#15354b',weight='bold')
fig.text(.045,.065,'万能技術を前提にしない。古い製品・手動操作も使え、停電・故障・未導入時には別の方法が必要になる。',fontsize=11,color='#476171')
fig.text(.045,.025,'設計候補。実際の各国の普及率、施設・事業者・ブランド、交通・水供給およびゲーム実装は未確定。',fontsize=9.5,color='#476171')
fn=P/'LIVS-WORLD-TECHNOLOGY-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
