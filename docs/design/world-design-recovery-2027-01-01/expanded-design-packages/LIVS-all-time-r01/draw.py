import csv
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
r=list(csv.DictReader((P/'rate-score.tsv').open(),delimiter='\t'))
rates=[120,150,165,185,195,210,216,240]
by={(float(q['day_real_min']),float(q['duration_factor'])):q for q in r}
im=Image.new('RGB',(1080,1500),'#F3F6FA');d=ImageDraw.Draw(im)
def t(x,y,s,h=32,c='#152B3D',b=False,an='la'):
 f='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
 d.text((x,y),s,font=ImageFont.truetype(f,h,index=0),fill=c,anchor=an)
def rr(box,col,rad=18):d.rounded_rectangle(box,radius=rad,fill=col)
t(48,30,'LIVS / 365日制・全32章の逆算',27,'#087E8B',True)
t(48,91,'時間の余裕と成長の速さ',47,b=True)
t(48,164,'標準操作量／20%長引いた場合　自由30分の比較',27,'#4C6175')
rr((48,225,1032,1375),'white',24)
t(82,255,'世界1日の実時間',26,b=True)
t(1000,255,'世界1年',26,b=True,an='ra')
for x,c,s in [(82,'#087E8B','標準'),(300,'#7D91A4','20%増')]:
 rr((x,308,x+25,333),c,5);t(x+38,306,s,26,'#152B3D')
x0=84;sc=21
for i,D in enumerate(rates):
 y=372+i*118;v=by[(float(D),1.)];a=int(v['chapter_fit']);b=int(by[(float(D),1.2)]['chapter_fit']);days=float(v['year_real_days'])
 if D==185:rr((66,y-10,1014,y+98),'#E3F3EA',15)
 if D==216:rr((66,y-10,1014,y+98),'#F9E9D5',15)
 hr,m=divmod(D,60)
 t(82,y,f'{hr}時間'+(f'{m:02}分' if m else ''),29,b=True)
 t(999,y,f'{days:.1f}日',31,b=True,an='ra')
 for k,n,color in [(0,a,'#087E8B'),(1,b,'#7D91A4')]:
  yy=y+38+k*27
  rr((x0,yy,x0+32*sc,yy+20),'#E6EBEF',5)
  if n:rr((x0,yy,x0+n*sc,yy+20),color,5)
  t(1000,yy+10,f'{n}/32',23,color,True,'rm')
t(78,1320,'3時間05分：標準32/32　3時間36分：長20%も32/32',24,'#087E8B',True)
t(48,1403,'※32章ごとに代表的な一日を試算。全要素や実機の合格ではない。',23,'#4C6175')
t(48,1441,'※長時間公演・短い授業・長距離車旅は別に調整が必要。',23,'#4C6175')
im.save(P/'LIVS-全32章・時間逆算.png')
