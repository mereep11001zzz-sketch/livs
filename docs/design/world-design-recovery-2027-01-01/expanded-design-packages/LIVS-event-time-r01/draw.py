from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
P=Path(__file__).parent
def t(d,x,y,s,h=30,c='#152B3D',b=False,an='la'):
 f='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
 d.text((x,y),s,font=ImageFont.truetype(f,h,index=0),fill=c,anchor=an)
def rect(d,b,c,r=16):d.rounded_rectangle(b,radius=r,fill=c)
def hhmm(w):
 n=round(w);h,m=divmod(n,60);return f'{h%24:02}:{m:02}'+(' 翌日' if h>=24 else '')
im=Image.new('RGB',(1080,1300),'#F3F6FA');d=ImageDraw.Draw(im)
t(d,48,30,'LIVS / 会議・公演の時間設計',26,'#087E8B',True)
t(d,48,86,'同じ18時開始でも…',51,b=True)
t(d,48,159,'世界1日＝現実3時間05分、実内容の長さは変えない',27,'#526678')
rect(d,(48,225,1032,1150),'white',24)
x0,x1=82,996;lo=18*60;hi=30*60;sc=(x1-x0)/(hi-lo)
def xp(x):return x0+(x-lo)*sc
rect(d,(x0,290,xp(22*60),359),'#E2F1EA',8)
t(d,(x0+xp(22*60))/2,323,'当初の18〜22時枠',24,'#247A52',True,'mm')
for h in [18,20,22,24,26,28,30]:
 x=xp(h*60);d.line((x,365,x,1022),fill='#D8E0E8',width=2);t(d,x,292-14,f'{h%24:02}:00',23,'#526678',an='ms')
for i,(minutes,name) in enumerate([(15,'短いライブ・会議'),(30,'本格ライブ・会議'),(60,'長い公演'),(90,'フル形式の作品・競技')]):
 y=405+i*154;end=lo+minutes*1440/185
 t(d,x0,y,f'{name}　現実{minutes}分',30,b=True)
 t(d,1000,y,hhmm(end),33,'#087E8B' if end<=22*60 else '#A35B13',True,'ra')
 rect(d,(x0,y+52,x1,y+111),'#ECF0F4',9)
 rect(d,(x0,y+52,xp(end),y+111),'#087E8B' if end<=22*60 else '#58718D',9)
 t(d,(x0+xp(end))/2,y+81,f'世界{(end-lo)/60:.1f}h',27,'white',True,'mm')
 if end>22*60:d.line((xp(22*60),y+46,xp(22*60),y+52),fill='#A35B13',width=4);d.line((xp(22*60),y+111,xp(22*60),y+119),fill='#A35B13',width=4)
rect(d,(80,1063,1000,1120),'#F9E9D5',12)
t(d,540,1091,'長い公演は開催枠を延長する。作品を速めない。',29,'#A35B13',True,'mm')
t(d,48,1191,'※18時同時開催の意味ではなく、各形式の別比較。',24,'#526678')
t(d,48,1230,'※作品・競技の長さは仮の形式例。準備/移動は別。',24,'#526678')
im.save(P/'LIVS-イベント時間比較.png')
# flexible vs nominal.
rs=list(csv.DictReader((P/'event-rate-score.tsv').open(),delimiter='\t'))
by={(float(q['day_real_min']),float(q['factor'])):q for q in rs}
im=Image.new('RGB',(1080,1270),'#F3F6FA');d=ImageDraw.Draw(im)
t(d,48,30,'LIVS / 時間設計の再比較',27,'#087E8B',True)
t(d,48,86,'開催枠を柔軟にする効果',46,b=True)
t(d,48,159,'一日完結型26場面、自由30分を残す仮比較',29,'#526678')
rect(d,(48,222,1032,1139),'white',24)
for xx,c,lab in [(80,'#58718D','初期固定枠'),(410,'#087E8B','内容に枠を合わせる')]:
 rect(d,(xx,258,xx+25,283),c,5);t(d,xx+38,255,lab,28,b=True)
x0,xmax=85,800;sc=(xmax-x0)/26
for i,(r,k) in enumerate([(120,1),(150,1),(165,1),(185,1),(185,1.2),(216,1.2)]):
 q=by[(float(r),float(k))];a=int(q['all_one_day_fixed_fit']);b=int(q['all_one_day_flex_fit']);y=330+i*124
 if r==185:rect(d,(67,y-6,1013,y+104),'#E5F3EF',12)
 label=f'{r//60}時間'+(f'{r%60:02}分' if r%60 else '')+('（20%長引く）' if k>1 else '')
 t(d,82,y,label,31,b=True);t(d,1000,y,f'年{float(q["year_real_days"]):.1f}日',29,'#526678',True,'ra')
 for j,n,col in [(0,a,'#58718D'),(1,b,'#087E8B')]:
  yy=y+44+j*27
  rect(d,(x0,yy,xmax,yy+20),'#E5EAF0',4)
  if n:rect(d,(x0,yy,x0+n*sc,yy+20),col,4)
  t(d,1000,yy+10,f'{n}/26',23,col,True,'rm')
t(d,82,1091,'2時間30分でも枠の調整で 6 → 21場面に改善',27,'#087E8B',True)
t(d,48,1176,'※全て仮の所要時間。長距離の公演・耐久競技は複数日扱い。',22,'#526678')
t(d,48,1212,'※生活・交通・自然の制約も合わせて時計を決定する。',24,'#526678')
im.save(P/'LIVS-開催枠の柔軟化比較.png')
