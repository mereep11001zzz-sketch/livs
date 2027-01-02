from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
W,H=1200,2190
im=Image.new('RGB',(W,H),'#101b2c');d=ImageDraw.Draw(im)
fontbase='/usr/share/fonts/opentype/noto/NotoSansCJK-'
def f(sz,b=False):return ImageFont.truetype(fontbase+('Bold' if b else 'Regular')+'.ttc',sz,index=0)
def txt(x,y,s,sz=28,c='#e8f0fc',b=False):d.text((x,y),s,font=f(sz,b),fill=c)
def panel(x,y,w,h,fill,stroke='#39546f',r=18):d.rounded_rectangle((x,y,x+w,y+h),r,fill=fill,outline=stroke,width=2)
def pill(x,y,s,color,bg):
 l=d.textlength(s,font=f(22,True));d.rounded_rectangle((x,y,x+l+32,y+40),20,fill=bg);txt(x+16,y+4,s,22,color,True)
def arrow(y):d.line((600,y,600,y+26),fill='#536b88',width=4);d.polygon([(590,y+20),(610,y+20),(600,y+33)],fill='#536b88')
txt(44,28,'LIVS  開発全体ロードマップ',46,b=True);txt(48,95,'R22｜2027.01.02｜7系統｜身体・支持位置への移動・共同操作',28,'#aabbd2')
pill(50,145,'設計済み','#abf1cd','#194b40');pill(270,145,'現在：並行検証','#fff0c9','#76501e');pill(570,145,'未成立・後工程','#b8c8df','#293b56')
panel(45,210,1110,105,'#102e2d','#3d9779');txt(70,222,'01  体験・世界の設計',34,b=True);pill(915,230,'原本あり','#b5f5d4','#1c5545');txt(70,270,'全32章／177か国／365日暦・1日3時間05分',26,'#cae6df')
arrow(315)
panel(45,355,1110,105,'#102e2d','#3d9779');txt(70,367,'02  共通基盤・実行契約',34,b=True);pill(915,374,'原本あり','#b5f5d4','#1c5545');txt(70,415,'18基盤・取得済み技術97候補／権利保留2',27,'#cae6df')
arrow(460)
panel(45,500,1110,1125,'#263044','#e8b34d',r=24)
txt(70,515,'03–04  世界成立 ＋ 代表実証',37,'#ffe3a7',True);pill(920,522,'現在地 R22','#ffedc1','#7c501d')
txt(70,576,'4系統 ＋ 複数リヴ・世界時計・CPU基盤',26,'#e6d7b6')
rows=[
('A','気候・自然','残差方向の前処理と互換渦度・収束','高解像度の精度は別判定'),
('B','水・供給','安全な細分化とCPUベクトル化','実水源60件未認定・実供給0'),
('C','身体・生活動作','固定世界2点へ到達・一点荷重・帰還','歩き直し・人体の実測は未成立'),
('D','エンジン・共通契約','観測経路→実移動→実接触→共同支持','迂回成立／不明なら判断保留'),
('E1','CPU AI','支持点選択・到達/接触の現在証跡','誤権限と古い証跡を拒否'),
('E2','CPU描画','実軌跡・手・反力を同じ物体上に表示','境界LOS1件不一致を保持'),
('E3','CPU物理','移動・手の到達・有限力で物体を浮かす','28条件／実人体・運搬は未成立')]

for i,(k,title,done,remain) in enumerate(rows):
 y=625+i*130;panel(70,y,1060,115,'#14263d','#455674',15)
 d.rounded_rectangle((84,y+18,160,y+82),15,fill='#365271');txt(94,y+27,k,31,b=True)
 txt(181,y+7,title,28,b=True);txt(181,y+43,done,24,'#b1eac8');txt(181,y+77,remain,22,'#ffd4a1')
txt(70,1551,'不足99件の正式閉鎖：0  /  外部GPU：使用0',25,'#ffd4a1',True)
txt(70,1585,'身体／手／剛体の代理。実人体・全世界は未成立。',23,'#e6d7b6')
arrow(1625)
panel(45,1665,1110,135,'#19263b','#42536c');txt(70,1678,'05  代表体験をひとつの世界で成立',33,b=True);pill(915,1731,'未成立','#bfcee4','#293b56');txt(70,1730,'身体・行為・家具・供給・権限・時刻・保存',25,'#c8d3e6');txt(70,1763,'実証候補を接続し、境界・回帰・性能を測る',23,'#a6b8cf')
arrow(1800)
panel(45,1840,1110,112,'#19263b','#42536c');txt(70,1853,'06  全32章への展開・規模検証',33,b=True);pill(915,1859,'後工程','#bfcee4','#293b56');txt(70,1903,'人口5億・自律生活・交通・産業・マルチ',27,'#c8d3e6')
arrow(1952)
panel(45,1992,1110,112,'#19263b','#42536c');txt(70,2005,'07  最適化・実機・製品品質',33,b=True);pill(915,2011,'後工程','#bfcee4','#293b56');txt(70,2054,'Windows／描画FPS／操作性／正式判定',27,'#c8d3e6')
txt(50,2127,'工程位置を表示。全体の完成率、GPU性能は未算定。',23,'#9daec7')
im.save(P/'LIVS-R22-roadmap.png')
