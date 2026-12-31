from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
P=Path(__file__).resolve().parent
F='/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc'
def font(n,b=False):return ImageFont.truetype(F.format('Bold' if b else 'Regular'),n,index=0)
def txt(d,x,y,s,size=28,fill='#ecf4fc',b=False):d.text((x,y),s,font=font(size,b),fill=fill)
def box(d,xy,fill='#152638'):d.rounded_rectangle(xy,15,fill=fill)
def fig(title,subtitle,H=1420):
 im=Image.new('RGB',(1080,H),'#0a1623');d=ImageDraw.Draw(im);txt(d,42,27,'LIVS / WORLD TIME  R02',24,'#5be1c4',True);txt(d,42,70,title,44,b=True);txt(d,42,135,subtitle,25,'#a8bacd');return im,d
rows=list(csv.DictReader(open(P/'grid-score.tsv'),delimiter='\t'))
def get(D,k):return next(r for r in rows if float(r['D'])==D and float(r['factor'])==k)
cand=[120,150,165,185,216,222]
im,d=fig('世界1日を何時間にする？','1年365日固定。152候補・3条件の再比較')
box(d,(35,191,1045,890))
txt(d,55,210,'通常入力：代表体験の成立数',34,b=True)
cols=[('chapter_fit',32,'32章'),('life_fit',13,'生活'),('event_flex_fit',26,'行事'),('learning_unique_fit',10,'学習等')]
for i,(_,_,label) in enumerate(cols):txt(d,410+i*148,282,label,25,'#a8bacd',True)
txt(d,55,282,'1日',25,'#a8bacd');txt(d,220,282,'1年（現実）',25,'#a8bacd')
for i,D in enumerate(cand):
 r=get(D,1);y=330+i*79
 if D==185:box(d,(48,y-6,1030,y+65),'#1e4547')
 txt(d,62,y,f'{D//60}h{D%60:02d}',32,'#5be1c4' if D==185 else '#ecf4fc',True)
 txt(d,220,y+4,f"{float(r['year_real_days']):.1f}日",29)
 for j,(field,total,_) in enumerate(cols):
  v=int(r[field]);x=410+j*148
  txt(d,x,y+5,f'{v}/{total}',26,'#5be1c4' if v==total else '#ed9c8d',True)
 d.line((58,y+62,1020,y+62),fill='#2e4152')
txt(d,58,821,'3h05が通常の4条件を満たす最短（1分刻み）',28,'#5be1c4',True)
box(d,(35,915,1045,1355));txt(d,55,934,'操作・移動など20％長い場合',34,b=True)
for i,(_,_,label) in enumerate(cols):txt(d,410+i*148,1001,label,25,'#a8bacd',True)
for i,D in enumerate([185,216,222]):
 r=get(D,1.2);y=1050+i*79
 if D==222:box(d,(48,y-5,1030,y+65),'#1e4547')
 txt(d,62,y,f'{D//60}h{D%60:02d}',32,'#5be1c4' if D==222 else '#ecf4fc',True)
 txt(d,220,y+4,f"{float(r['year_real_days']):.1f}日",29)
 for j,(field,total,_) in enumerate(cols):
  v=int(r[field]);txt(d,410+j*148,y+5,f'{v}/{total}',26,'#5be1c4' if v==total else '#ed9c8d',True)
txt(d,58,1294,'3h42が長めの4条件を満たす最短。',28,'#5be1c4',True)
txt(d,44,1375,'仮想入力の時間予算のみ。睡眠・交通網・気候・実機の合格ではない。',24,'#a8bacd')
im.save(P/'LIVS-time-final-comparison.png')
im,d=fig('人生の長さと遊ぶ時間','連続稼働する世界と、遊ぶ時だけ動く世界は別')
box(d,(35,190,1045,696));txt(d,58,212,'誕生から18歳まで：暦年齢1倍',34,b=True)
for i,D in enumerate([120,165,185,222]):
 r=get(D,1);y=288+i*82;age=float(r['age18_continuous_real_days']);xd=250+int(age*.58)
 txt(d,60,y+4,f'{D//60}h{D%60:02d}',31,b=True)
 d.rounded_rectangle((250,y+7,xd,y+49),8,fill='#5be1c4' if D==185 else '#6b9fe0')
 txt(d,856,y+4,f'{age:.0f}日',29,'#5be1c4' if D==185 else '#ecf4fc',True)
txt(d,58,629,'3h05＝約2.31現実年（常時稼働の世界）',31,'#5be1c4',True)
box(d,(35,721,1045,1019));txt(d,58,743,'3h05：現実2時間遊ぶと',33,b=True)
txt(d,58,804,'世界 約15時間34分 進む',38,'#5be1c4',True)
txt(d,58,866,'常時稼働：1世界年＝現実約46.9日',31)
txt(d,58,922,'毎日2時間だけ稼働：現実約562.7日',31,'#f5c56e',True)
txt(d,58,971,'ログアウト後も生きるリヴ／世界停止設定で変わる。',26,'#a8bacd')
box(d,(35,1044,1045,1355));txt(d,58,1066,'長距離移動：485.71kmの仮経路',33,b=True)
for i,(label,real,world,c) in enumerate([('車','5時間28分','42.5世界時間','#f5c56e'),('高速鉄道','2時間12分','17.2世界時間','#5be1c4')]):
 y=1140+i*64;txt(d,58,y,label,30,b=True);txt(d,330,y,real,30,c,True);txt(d,675,y,world,29)
txt(d,58,1276,'自律運転でも経過は同じ。乗車中に会話や休息。',26)
txt(d,58,1317,'実路線・運行速度は未検証。瞬間移動なし。',24,'#a8bacd')
txt(d,44,1375,'出生から再生を強制せず、既存リヴ選択・自律生活と両立。',24,'#a8bacd')
im.save(P/'LIVS-time-life-travel.png')
