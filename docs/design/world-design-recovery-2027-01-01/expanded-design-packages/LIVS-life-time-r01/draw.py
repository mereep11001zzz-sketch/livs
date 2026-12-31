from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv
P=Path(__file__).parent
data=list(csv.DictReader((P/'day-comparisons.tsv').open(),delimiter='\t'))
src={q['id']:q for q in csv.DictReader((P/'daily-scenarios.tsv').open(),delimiter='\t')}
data={q['id']:q for q in data if q['factor']=='1.0' and q['day_real_min']=='185.0'}
im=Image.new('RGB',(1080,1450),'#F3F6FA');d=ImageDraw.Draw(im)
def t(x,y,s,h=30,c='#162B3E',b=False,an='la'):
 path='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
 d.text((x,y),s,font=ImageFont.truetype(path,h,index=0),fill=c,anchor=an)
def rect(b,col,r=14):d.rounded_rectangle(b,radius=r,fill=col)
def m(s):
 h,mi=map(int,s.split('+')[0].split(':'));return h*60+mi+(1440 if '+1日' in s else 0)
t(48,30,'LIVS  /  生活時間割の逆算',26,'#087E8B',True)
t(48,86,'1日の予定が本当に入る？',48,b=True)
t(48,153,'世界1日＝現実3時間05分、365日制の仮比較',28,'#526678')
rect((48,218,1032,1331),'#FFFFFF',26)
for x,c,lab in [(78,'#087E8B','日常・移動'),(365,'#58718D','学校・勤務'),(665,'#247A52','残り時間')]:
 rect((x,250,x+24,276),c,5);t(x+35,248,lab,26,b=True)
x0,x1=80,1000
start,end=330,1830
def px(z):return x0+(z-start)*(x1-x0)/(end-start)
for z in [360,540,720,900,1080,1260,1440,1620,1800]:
 xx=px(z);d.line((xx,355,xx,1125),fill='#DAE2E8',width=2)
 t(xx,340,f'{z//60%24:02}',23,'#526678',an='ms')
t(1000,282,'世界内の時刻（翌日まで）',24,'#526678',an='ra')
for i,ident in enumerate(['L02','L05','L06','L07']):
 s=src[ident];q=data[ident]
 yy=382+i*190
 a=m(s['anchor_w']);arrival=m(q['morning_arrival']);b=m(s['appointment_start_w']);e=m(s['appointment_end_w']);qend=m(q['after_tasks_complete']);endday=a+1440
 t(80,yy,s['name'],32,b=True)
 if ident=='L06':
  t(1000,yy,'09:45 到着 / 45分遅刻',27,'#AE3D36',True,'ra')
 else:
  t(1000,yy,f'{q["morning_arrival"]} 到着',27,'#087E8B',True,'ra')
 by=yy+54
 rect((x0,by,x1,by+51),'#EDF1F5',10)
 rect((px(a),by,px(arrival),by+51),'#087E8B',8)
 if arrival<=b:
  rect((px(b),by,px(e),by+51),'#58718D',8)
  rect((px(e),by,px(qend),by+51),'#087E8B',8)
  rect((px(qend),by,min(x1,px(endday)),by+51),'#247A52',8)
  t((px(b)+px(e))/2,by+25,f'{s["appointment_start_w"]}–{s["appointment_end_w"]}',21,'white',True,'mm')
  t(80,by+66,f'日常終了 {q["after_tasks_complete"]}  /  残り自由 {float(q["free_after_tasks_real_min"]):.0f}分（現実）',25,'#526678')
 else:
  rect((px(b),by,px(arrival),by+51),'#AE3D36',4)
  d.line((px(arrival),by+25,px(e),by+25),fill='#AE3D36',width=3)
  t(80,by+66,'予定時間を超過。勤務が完了した扱いにはしない。',25,'#AE3D36',True)
rect((80,1196,1000,1285),'#E3F3EA',13)
t(98,1210,'通学・通勤は時計だけでなく距離と出発時刻で最適化',26,'#247A52',True)
t(98,1249,'通常休息の時間を選んだ場合、緑の余りは減る。',24,'#526678')
t(48,1364,'※生活操作は仮の所要時間。実機計測ではない。',24,'#526678')
t(48,1402,'※早起きや長時間待機を強制する設計にはしない。',24,'#526678')
im.save(P/'LIVS-生活時間割.png')
