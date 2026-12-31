from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,json
p=Path(__file__).resolve().parent;b=p.parent
im=Image.new('RGB',(1380,1150),'#f4f7fa');d=ImageDraw.Draw(im)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(x,y,s,n=27,c='#17283a',heavy=False):d.text((x,y),s,font=ImageFont.truetype(bold if heavy else font,n,index=0),fill=c)
def panel(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=20,fill='white')
t(50,28,'LIVS  建国・国境・国際史',46,heavy=True);t(54,94,'現在の国を固定し、過去の国家と出来事を別々に記録する',28,'#52677b')
for j,(n,s) in enumerate([('177国','制度転換年案'),('327対','現在の陸接触候補'),('15件','両国交流・会議案')]):
 x=50+j*433;panel(x,150,412,110);t(x+22,160,n,40,'#0c7669',True);t(x+22,213,s,26)
panel(50,282,1280,440)
t(76,298,'事例：ラヴェリエ（P011）・コスタリノ（P012）',30,heavy=True)
z=np.load(b/'livs-history-society-r05/geo-source/territory.npz');a=z['territorial_index_candidate'];land=z['physical_land_candidate']
ys,xs=np.where((a==41)|(a==42));y0,y1=max(0,int(ys.min())-4),min(a.shape[0],int(ys.max())+5);x0,x1=max(0,int(xs.min())-4),min(a.shape[1],int(xs.max())+5)
sub=a[y0:y1,x0:x1];ll=land[y0:y1,x0:x1];rgb=np.zeros(sub.shape+(3,),dtype=np.uint8);rgb[:]=[205,224,240];rgb[ll]=[193,203,202];rgb[sub==41]=[32,139,126];rgb[sub==42]=[197,124,70];m=Image.fromarray(rgb);m.thumbnail((540,250)) if False else None
scale=min(500/m.width,240/m.height);m=m.resize((int(m.width*scale),int(m.height*scale)),Image.Resampling.NEAREST);im.paste(m,(80,359));d.rectangle((80,359,80+m.width,359+m.height),outline='#c6d6e3',width=2)
t(80,610,'■ ラヴェリエ  312セル',23,'#208b7e');t(80,647,'■ コスタリノ  524セル',23,'#b86e36')
t(620,350,'環暦761年',31,heavy=True);t(620,394,'二市交流の別々の草案（同一性未確定）',25)
t(620,440,'1982年 / 1994年',31,heavy=True);t(620,483,'各国の制度転換年案。建国か改革かは別。',25)
t(620,529,'2289年',31,heavy=True);t(620,573,'両国の共同学習・加工記録会案',25)
t(620,627,'現在の候補境界29辺 ≠ 過去国境・通行権',24,'#a46130',True)
panel(50,748,1280,344);t(75,765,'家族・企業・土地の履歴を壊さない',32,heavy=True)
d.rounded_rectangle((80,830,620,904),radius=15,fill='#e4f0ed');d.rounded_rectangle((710,830,1250,904),radius=15,fill='#f9eadb')
t(104,842,'Tより前：旧管轄',30,'#29776d',True);t(735,842,'Tから：新管轄',30,'#a46130',True);t(636,843,'→',37)
t(90,930,'人物ID・家族・家の座標・企業・所有・出生時の管轄はそのまま。',27)
t(90,985,'国籍・所有権・居住資格などは明示的な遷移ルールがある場合だけ変更。',25,'#52677b')
t(58,1108,'草案と地理照合、合成契約27/27。実際の建国・国境・条約・製品の合格ではない。',22,'#52677b')
im.save(p/'LIVS-founding-history-r01.png')
