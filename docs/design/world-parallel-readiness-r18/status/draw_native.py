from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math
P=Path(__file__).resolve().parent
r={v['tick']:v for v in map(json.loads,(P.parent/'contract/evidence/A-main/trace.jsonl').read_text().splitlines())}
im=Image.new('RGB',(1200,1690),'#101b2c');d=ImageDraw.Draw(im)
def f(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=0)
def tx(x,y,s,n=26,c='#edf3ff',b=False):d.text((x,y),s,font=f(n,b),fill=c)
def panel(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),18,fill='#142841',outline='#4b6078',width=2)
tx(45,30,'R18｜物理と予約・行為結果の接続',43,b=True);tx(45,95,'実行ログから作図・1人の簡易リヴ、生活用品2個',26,'#bdd0e7')
for i,(s,c) in enumerate([('リヴ','#70b3e9'),('生活用品 A','#eaba5e'),('生活用品 B','#87ce9e')]):
 d.rounded_rectangle((58+i*360,143,95+i*360,180),8,fill=c);tx(106+i*360,144,s,26)
panel(45,210,1110,590)
tx(70,228,'実際の移動経路（上から見た平面）',32,b=True);tx(70,280,'予約は先にできる。実物体と本人の利用準備は別。',24,'#c5d8e8')
x0,z0,sx,sz=385,350,.28,.215
def pt(a):return (x0+a[0]*sx,z0+(a[2]-500)*sz)
def drawpos(t,i,alpha=False):
 p=r[t]['bodies'][i+2]['pose'];x,y=pt(p);rx=(150 if i==0 else 250)*sx;rz=(150 if i==0 else 250)*sz
 c=['#70b3e9','#eaba5e','#87ce9e'][i]
 if i==0:d.ellipse((x-rx,y-rz,x+rx,y+rz),outline=c if alpha else '#f0f5ff',fill=None if alpha else c,width=3)
 else:d.rectangle((x-rx,y-rz,x+rx,y+rz),outline=c if alpha else '#f0f5ff',fill=None if alpha else c,width=3)
for i in range(3):
 c=['#70b3e9','#eaba5e','#87ce9e'][i];pts=[pt(r[t]['bodies'][i+2]['pose']) for t in sorted(r) if t%2==0];d.line(pts,fill=c,width=5)
 drawpos(1,i,True);drawpos(1160,i)
# fixed labels
tx(85,510,'開始',21,'#b6cbe1')
tx(330,550,'Aの移動 →',24,'#eaba5e',True)
tx(920,574,'Bの直接移動 ↓',24,'#87ce9e',True)
tx(600,324,'Bへの迂回',24,'#70b3e9',True)
tx(74,739,'輪郭＝開始／塗り＝最終　　線＝実測位置の連続変化（縦横縮尺差あり）',22,'#aebfd5')
panel(45,820,1110,785);tx(70,840,'時系列：暦の予約と物理実行権',32,b=True)
entries=[
('t282','A 開始','Aの使用権と実際の開始位置を保持。','#eaba5e'),
('t351 /352','A次回・B予約成立','A保持中なのでどちらも物理開始は拒否。','#70b3e9'),
('t414 /415','偽のB完遂は拒否','Bは約576mm移動、直接接触0。Aだけ記録。','#eaba5e'),
('t418 /499','A解放 → A次回開始','古い記録の再送は拒否。A次回は未完遂。','#70b3e9'),
('t1008','B 開始','動いた後のBの実座標から新規の開始を記録。','#87ce9e'),
('t1129 /1130','B 完遂 → 解放','直接接触108tick・約858mm変位。Bの結果を記録。','#87ce9e')]
for i,(t,title,detail,c) in enumerate(entries):
 y=910+i*110
 d.line((90,y+30,90,y+110),fill='#566e8a',width=3) if i<len(entries)-1 else None
 d.ellipse((78,y+13,102,y+37),fill=c)
 tx(119,y+1,t,23,'#a9bfd5',True);tx(352,y-1,title,27,c,True);tx(120,y+47,detail,24)
tx(55,1628,'限定実証：1人の簡易身体・2物体。複数リヴ同時利用、実人体、製品は未成立。',22,'#f2d2a2')
im.save(P/'R18-native-scene.png')
