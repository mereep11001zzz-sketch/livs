from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json
P=Path(__file__).parent
def rr(d,box,c,r=16):d.rounded_rectangle(box,radius=r,fill=c)
def t(d,x,y,s,h=30,c='#152B3D',b=False,an='la'):
 f='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc'
 d.text((x,y),s,font=ImageFont.truetype(f,h,index=0),fill=c,anchor=an)
def hm(v):
 n=round(float(v));h,m=divmod(n,60);return (f'{h}時間' if h else '')+(f'{m}分' if m or not h else '')
data=list(csv.DictReader((P/'journey-time-comparison.tsv').open(),delimiter='\t'))
d0={(q['pair'],q['mode']):q for q in data if q['day_real_min']=='185' and q['physical_speed_factor']=='1.0'}
im=Image.new('RGB',(1080,1340),'#F3F6FA');d=ImageDraw.Draw(im)
t(d,48,30,'LIVS / 既存地形を使った交通時間比較',27,'#087E8B',True)
t(d,48,87,'交通機関を使う価値',50,b=True)
t(d,48,161,'世界1日＝現実3時間05分の仮比較',28,'#506478')
rr(d,(48,225,1032,744),'white',22)
t(d,78,254,'01  オルメイラ国内',35,b=True)
t(d,78,309,'旧地形回廊 485.7km（同じ候補距離）',26,'#506478')
x0=82;x1=707;scale=(x1-x0)/330
for i,(mode,name,col) in enumerate([('road_car','車','#58718D'),('conventional_rail','在来線','#7D91A4'),('highspeed_rail','高速鉄道','#087E8B')]):
 q=d0['P08',mode];v=float(q['total_real_min']);y=371+i*110
 t(d,x0,y,name,31,b=True);t(d,998,y,hm(v),32,col,True,'ra')
 t(d,998,y+46,f'世界内 {float(q["world_elapsed_hours"]):.1f}時間',22,'#506478',an='ra')
 rr(d,(x0,y+46,x1,y+76),'#E8EDF2',7)
 rr(d,(x0,y+46,x0+v*scale,y+76),col,7)
rr(d,(80,697,1000,732),'#E0F2E9',10)
t(d,540,714,'高速鉄道なら約3時間15分短縮（現実の経過）',25,'#247A52',True,'mm')
rr(d,(48,768,1032,1212),'white',22)
t(d,78,797,'02  ヘイロク → ミナシロ',35,b=True)
t(d,78,853,'国をまたぐ海路・空路候補',26,'#506478')
for i,(mode,name,col) in enumerate([('road_ferry','陸接続＋船 184.8km','#58718D'),('air','航空直線 151.9km','#087E8B')]):
 q=d0['P10',mode];v=float(q['total_real_min']);y=906+i*110
 t(d,x0,y,name,30,b=True);t(d,998,y,hm(v),32,col,True,'ra')
 t(d,998,y+46,f'世界内 {float(q["world_elapsed_hours"]):.1f}時間',22,'#506478',an='ra')
 rr(d,(x0,y+46,x1,y+76),'#E8EDF2',7)
 rr(d,(x0,y+46,x0+v*scale,y+76),col,7)
rr(d,(80,1146,1000,1190),'#E0F2E9',10)
t(d,540,1168,'航空：候補間の現実経過は約33分',27,'#247A52',True,'mm')
t(d,48,1240,'※地形の候補距離＋仮速度・待ち・乗降の計算。',24,'#506478')
t(d,48,1276,'※路線建設・空港・運行・国境許可は未確認。',24,'#506478')
im.save(P/'LIVS-都市間の交通比較.png')
# Neighborhood planning: true relative lengths based on route allowance; not circle around point.
im=Image.new('RGB',(1080,1280),'#F3F6FA');d=ImageDraw.Draw(im)
t(d,48,30,'LIVS / 通勤通学の距離を逆算',27,'#087E8B',True)
t(d,48,85,'9時までに到着するには？',46,b=True)
t(d,48,157,'6:30起床＋朝の生活10分、現実3時間05分／世界日',26,'#506478')
rr(d,(48,220,1032,1117),'white',24)
t(d,82,252,'通勤に使える現実時間：約9分16秒',34,b=True)
t(d,82,305,'移動経路の上限距離（接続や待機も含む）',26,'#506478')
r={q['id']:q for q in csv.DictReader((P/'commute-access-inverse.tsv').open(),delimiter='\t') if q['day_real_min']=='185'}
entries=[('D03','徒歩'),('D04','自転車'),('D05','市街車（駐車2分）'),('D07','市街バス（アクセス4分）'),('D08','都市鉄道（アクセス4分）'),('D12','駅近の都市鉄道（アクセス2分）')]
x0=84;x1=800;sc=(x1-x0)/5
for i,(id,name) in enumerate(entries):
 q=r[id];v=float(q['max_route_km_by_0900_given_access']);y=381+i*113
 t(d,x0,y,name,29,b=True);t(d,998,y,f'{v:.2f}km',30,'#087E8B',True,'ra')
 rr(d,(x0,y+42,x1,y+76),'#E4EAF0',8);rr(d,(x0,y+42,x0+v*sc,y+76),'#087E8B' if id=='D12' else '#58718D',8)
rr(d,(78,1066,1000,1102),'#E0F2E9',10)
t(d,540,1084,'駅が近く、待ち時間が短いと車より遠くへ通える。',24,'#247A52',True,'mm')
t(d,48,1151,'※仮の平均速度と実時間のアクセス・世界時刻の待ちを比較。',24,'#506478')
t(d,48,1190,'※直線圏ではなく実経路距離。駅・道路の実在は未検証。',24,'#506478')
im.save(P/'LIVS-近距離交通の設計.png')
