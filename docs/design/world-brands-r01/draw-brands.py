from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
from PIL import Image
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
companies={x['id']:x for x in json.load(open(P/'organization-candidates.json'))}
fig=plt.figure(figsize=(13.2,8.8),facecolor='#f3f5f5')
fig.text(.045,.95,'LIVS / WORLD78　企業とブランドの原型',fontsize=23,weight='bold',color='#173149')
fig.text(.045,.907,'国際企業32候補 ＋ 172国それぞれの事業原型 ＋ ミナシロ地域事業20候補',fontsize=14,color='#476171')
fig.text(.045,.852,'世界に広がる企業の名前・得意分野（8例）',fontsize=15,weight='bold',color='#173149')
ax=fig.add_axes([.04,.448,.92,.365]);ax.axis('off');ax.set_xlim(0,1);ax.set_ylim(0,1)
rows=[('G01','端末・PC','#305e77'),('G04','自動車','#42626f'),('G07','食品・飲料','#b56e3e'),('G11','衣料・布製品','#726672'),('G14','家電','#43847e'),('G16','医療機器','#416e88'),('G19','電力設備','#57846a'),('G22','創作・ゲーム','#7b6294')]
for i,(id,typ,co) in enumerate(rows):
 row=i//4;col=i%4;x=col*.25+.008;y=.51-row*.48
 ax.add_patch(FancyBboxPatch((x,y),.233,.42,boxstyle='round,pad=.005,rounding_size=.016',fc='#e6eded',ec='none'))
 ax.add_patch(FancyBboxPatch((x+.006,y+.295),.221,.117,boxstyle='round,pad=.005,rounding_size=.011',fc=co,ec='none'))
 v=companies[id];ax.text(x+.1165,y+.354,v['brand_en'],fontsize=16,weight='bold',ha='center',va='center',color='white')
 ax.text(x+.02,y+.212,v['brand_ja'],fontsize=13,weight='bold',color='#173149')
 ax.text(x+.02,y+.112,typ,fontsize=11,color='#476171')
 ax.text(x+.02,y+.045,v['city_name_ja']+' 本拠候補',fontsize=9.6,color='#476171')
fig.text(.045,.408,'実際の暮らしの中のブランド（ミナシロ）',fontsize=15,weight='bold',color='#173149')
examples=[('凪乃','澄波 500mL','150リン','しおそらマート'),('環路食堂','日替わり定食','800リン','地域飲食店'),('VEYORA','Lira 1 端末','38,000リン','千凪通信サービス'),('KINAGI','Everyday Tシャツ','1,800リン','青帆衣料'),('KISORA','Chill 冷蔵庫','45,000リン','栞谷修理工房（取次）'),('暮森木工','基本机','12,000リン','地域家具工房')]
ax2=fig.add_axes([.045,.138,.9,.23]);ax2.axis('off');ax2.set_xlim(0,1);ax2.set_ylim(0,1)
for i,(brand,prod,price,store) in enumerate(examples):
 row=i//3;col=i%3;x=col/3+.005;y=.54-row*.49
 ax2.add_patch(FancyBboxPatch((x,y),.315,.44,boxstyle='round,pad=.008,rounding_size=.016',fc='#e0ebea',ec='none'))
 ax2.text(x+.02,y+.30,brand,fontsize=12,weight='bold',color='#173149')
 ax2.text(x+.02,y+.18,prod,fontsize=11,color='#173149')
 ax2.text(x+.02,y+.062,store,fontsize=9,color='#476171')
 ax2.text(x+.30,y+.30,price,ha='right',fontsize=11,weight='bold',color='#16727a')
fig.text(.045,.094,'メーカー・ブランド → 実物/サービス → 流通・店舗 → 購入/使用 → 修理/履歴',fontsize=14,weight='bold',color='#173149')
fig.text(.045,.047,'名称は候補の表記見本で、ロゴデザインや正式採用ではない。36商品/サービスの価格例、28供給関係も整理済み。',fontsize=10.5,color='#476171')
fig.text(.045,.022,'実物・実店舗・実工場・在庫・市場シェア・実ゲームは未検証。',fontsize=9,color='#476171')
fn=P/'LIVS-WORLD-BRANDS-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
