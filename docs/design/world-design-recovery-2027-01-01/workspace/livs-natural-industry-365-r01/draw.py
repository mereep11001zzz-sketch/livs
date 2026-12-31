from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
P=Path(__file__).resolve().parent
F='/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc'
def font(n,b=False):return ImageFont.truetype(F.format('Bold' if b else 'Regular'),n,index=0)
def txt(d,x,y,s,size=31,fill='#e8edf4',b=False):d.text((x,y),s,font=font(size,b),fill=fill)
def box(d,xy,fill='#162637'):d.rounded_rectangle(xy,18,fill=fill)
def fig(title,subtitle):
 im=Image.new('RGB',(1080,1420),'#0a1623');d=ImageDraw.Draw(im);txt(d,45,32,'LIVS  /  TIME DESIGN',25,'#5be1c4',True);txt(d,45,77,title,45,b=True);txt(d,45,143,subtitle,25,'#a8bacd');return im,d
im,d=fig('365日制で変わる自然と生活','1日＝現実3時間05分を比較候補として換算')
box(d,(40,198,1040,510))
txt(d,65,215,'1年の暦：365日 / 12か月 / 7日週',35,b=True)
seasons=[('1–3月','90日','#6ba7ec'),('4–6月','91日','#5ec898'),('7–9月','92日','#f3bb62'),('10–12月','92日','#d6a0f0')]
x=65
for month,days,col in seasons:
 d.rounded_rectangle((x,285,x+226,357),9,fill=col);txt(d,x+12,291,month,29,'#0b1721',True);txt(d,x+12,325,days,24,'#0b1721');x+=237
txt(d,65,384,'現実 約11.6–11.8日 × 4区間',31,'#5be1c4',True);txt(d,65,436,'季節は緯度・南北半球・気候帯で変わる。',27,'#c7d6e6')
box(d,(40,535,1040,970));txt(d,65,555,'人口5億・都市化70%の年間需要',34,b=True)
vals=[('家庭水','30.24億 m³','197.1億 m³'),('家庭電力','85.4 TWh','556.625 TWh'),('食事','840億食','5,475億食'),('穀物（仮）','1,120万t','7,300万t')]
txt(d,63,620,'需要',25,'#a8bacd');txt(d,365,620,'旧56日',25,'#a8bacd');txt(d,710,620,'新365日',25,'#a8bacd')
for i,(a,b,c) in enumerate(vals):
 y=668+i*64;txt(d,65,y,a,28);txt(d,365,y,b,27);txt(d,710,y,c,31,'#5be1c4',True)
 d.line((65,y+49,1010,y+49),fill='#2e4152',width=1)
txt(d,65,928,'日次需要は同じ。年累計は6.52倍。供給力は未検証。',25,'#f3bb62')
box(d,(40,995,1040,1355));txt(d,65,1014,'現実の経過時間（連続稼働）',35,b=True)
for i,(a,b) in enumerate([('1週間','21時間35分'),('1か月（30世界日）','3日20時間30分'),('作物120世界日','15日10時間'),('1世界年','46日21時間25分')]):
 y=1080+i*58;txt(d,65,y,a,29);txt(d,625,y,b,30,'#5be1c4',True)
txt(d,65,1374,'設計上の比較値・正式採用前',24,'#9aadc1')
im.save(P/'LIVS-365-natural.png')
im,d=fig('産業と経済の時間を逆算','作業の物理時間・営業日・給与日を別々に設計')
box(d,(40,198,1040,755));txt(d,65,215,'工場：機械2台、1個2分、8世界時間稼働',32,b=True)
txt(d,65,277,'1日50個を必要とする工場（仮想例）',26,'#a8bacd')
data=[(120,40),(150,50),(165,54.997),(185,61.666),(216,72),(222,74)]
for i,(D,v) in enumerate(data):
 y=336+i*58;txt(d,65,y-7,f'{D//60}h{D%60:02d}',27)
 x=240;end=x+int(v*7.6);d.rounded_rectangle((x,y,end,y+35),6,fill=('#e68777' if v<50 else '#5be1c4'));txt(d,850,y-5,f'{v:.1f}個',27,b=True)
d.line((620,320,620,678),fill='#f3bb62',width=4)
txt(d,630,683,'需要50個/日',27,'#f3bb62',True);txt(d,65,717,'毎日稼働・保管無制限の上限。実際は有限在庫とシフト。',24,'#a8bacd')
box(d,(40,780,1040,1072));txt(d,65,797,'3h05でも、人員・休日の設定で変わる',33,b=True)
for i,(a,b,c) in enumerate([('2台・平日営業','年2,168個不足','#e68777'),('2台・交代制7日営業','不足0','#5be1c4'),('3台・平日営業','不足0','#5be1c4')]):
 y=865+i*57;txt(d,65,y,a,29);txt(d,665,y,b,29,c,True)
txt(d,65,1036,'3年目・日50個・上限150個・初期100個の仮想計算',24,'#a8bacd')
box(d,(40,1097,1040,1355));txt(d,65,1117,'生活：給料・家賃は日付を持つ',33,b=True)
txt(d,65,1179,'月給20万リン / 1月支出15.21万リン',29)
txt(d,65,1227,'初期資金10万 → 25日支給まで3.74万不足',29,'#f3bb62',True)
txt(d,65,1277,'月末黒字でも、支払日にお金がない場合がある。',26)
txt(d,65,1374,'すべて仮想入力・製品や経済制度の正式値ではない',24,'#9aadc1')
im.save(P/'LIVS-365-industry.png')
