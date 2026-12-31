from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
P=Path(__file__).parent
data=list(csv.DictReader((P/'timing-score.tsv').open(),delimiter='\t'))
rows=[q for q in data if float(q['real_minutes_per_world_day']) in (120,150,165,180,185,240)]
im=Image.new('RGB',(1080,1440),'#F3F6FA');d=ImageDraw.Draw(im)
def t(x,y,s,h=32,c='#162B3E',b=False,anchor='la'):
    file='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
    d.text((x,y),s,font=ImageFont.truetype(file,h,index=0),fill=c,anchor=anchor)
def rect(box,c,r=18):d.rounded_rectangle(box,radius=r,fill=c)
t(48,30,'LIVS  /  世界時計 × 全リヴの活動',26,'#087E8B',True)
t(48,88,'体験の成立から逆算',52,b=True)
t(48,162,'日常8場面＋拡張3場面・自由操作30分を比較',30,'#4E6274')
rect((45,225,1035,1215),'white',28)
t(78,254,'1世界日の長さ',27,b=True);t(1000,254,'世界1年の現実日数',25,b=True,anchor='ra')
t(80,303,'日常',24,'#247A52',True);t(228,303,'拡張',24,'#58718D',True)
for i,q in enumerate(rows):
    mins=int(float(q['real_minutes_per_world_day']));y=365+i*130
    hours,minute=divmod(mins,60)
    label=f'{hours}時間'+(f'{minute:02}分' if minute else '')
    ordinary=int(q['ordinary_pass']);ext=int(q['extended_pass']);days=float(q['world_1_year_real_days'])
    if mins==185:rect((66,y-14,1013,y+110),'#E3F3EA',16)
    t(80,y,label,34,'#162B3E',True)
    t(990,y,f'{days:.1f}日',36,'#162B3E',True,anchor='ra')
    xx=84
    for j in range(8):
        rect((xx+j*42,y+52,xx+j*42+33,y+82),'#247A52' if j<ordinary else '#E4EAF0',5)
    xx=455
    for j in range(3):
        rect((xx+j*42,y+52,xx+j*42+33,y+82),'#58718D' if j<ext else '#E4EAF0',5)
    t(630,y+52,f'{ordinary+ext}/11 成立',28,'#247A52' if ordinary+ext==11 else '#4E6274',True)
    if mins==185:t(990,y+52,'推奨候補',25,'#247A52',True,anchor='ra')
rect((78,1149,1002,1196),'#F9E9D5',12)
t(540,1173,'3時間5分：全11場面成立＋ログイン時刻が循環',26,'#A35B13',True,anchor='mm')
t(48,1248,'※試算シナリオでの合格。交通・AIの実機結果ではない。',26,'#4E6274')
t(48,1290,'※長距離の全車行程は複数日扱い（上の11場面から除外）。',26,'#4E6274')
t(48,1332,'※世界1年が現実30日という希望に近い候補も残す。',26,'#4E6274')
im.save(P/'LIVS-学習と時間の逆算.png')
