from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
W,H=1200,1820
im=Image.new('RGB',(W,H),'#0e192b');d=ImageDraw.Draw(im)
root='/usr/share/fonts/opentype/noto/'
def f(sz,bold=False):return ImageFont.truetype(root+'NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',sz,index=0)
def txt(x,y,s,sz=29,c='#eaf1fc',b=False):d.text((x,y),s,font=f(sz,b),fill=c)
def panel(x,y,w,h,fill,stroke='#30435c',r=19):d.rounded_rectangle((x,y,x+w,y+h),r,fill=fill,outline=stroke,width=2)
def pill(x,y,s,color,bg):
 a=f(23,True);l=d.textlength(s,font=a);d.rounded_rectangle((x,y,x+l+36,y+40),20,fill=bg);d.text((x+18,y+3),s,font=a,fill=color)
def arrow(y):d.line((600,y,600,y+32),fill='#536b88',width=4);d.polygon([(590,y+25),(610,y+25),(600,y+37)],fill='#536b88')
txt(47,32,'LIVS  開発全体ロードマップ',46,b=True);txt(50,100,'R07｜2027.01.02　実証進捗',27,'#aabbd2');pill(50,151,'設計原本','#abf1cd','#194b40');pill(250,151,'現在：並行検証','#fff0c9','#76501e');pill(555,151,'未成立・後工程','#b8c8df','#293b56')
# clear status stages
panel(45,215,1110,112,'#102e2d','#3d9779');txt(70,230,'01  体験・世界の設計',34,b=True);pill(915,235,'原本あり','#b5f5d4','#1c5545');txt(70,280,'全32章／177か国／365日暦・時間基準',28,'#cae6df')
arrow(327)
panel(45,370,1110,112,'#102e2d','#3d9779');txt(70,383,'02  共通基盤・実行契約',34,b=True);pill(915,390,'原本あり','#b5f5d4','#1c5545');txt(70,432,'18基盤・技能候補125・不足台帳99件',28,'#cae6df')
arrow(482)
# active box
panel(45,525,1110,703,'#263044','#e8b34d',r=24);txt(70,542,'03–04  世界成立 ＋ 代表実証',37,'#ffe3a7',True);pill(920,547,'現在地 R07','#ffedc1','#7c501d');txt(70,603,'4系統を並行実行（全体完成ではない）',27,'#e6d7b6')
rows=[('A','自然・気候','18ケース｜107合格・7不合格','全球気候・F06は未成立'),('B','水・供給','30計算｜年周期 2/5','水源資格 0/60・実供給なし'),('C','身体・生活動作','1968限定検査｜子供の幾何 6/6','実身体動作・時間実測 0'),('D','エンジン・契約','W142家具66部品｜接触268点','保存再開確認・全身実証は未成立')]
for i,(k,title,done,remain) in enumerate(rows):
 y=655+i*136;panel(70,y,1060,118,'#14263d','#455674',15)
 d.rounded_rectangle((84,y+19,147,y+82),15,fill='#365271');txt(103,y+23,k,37,b=True)
 txt(170,y+8,title,29,b=True);txt(170,y+46,done,25,'#b1eac8');txt(170,y+79,remain,24,'#ffd4a1')
txt(70,1190,'不足99件の正式閉鎖：0件（限定試験の合格と別）',25,'#ffd4a1',True)
arrow(1228)
panel(45,1275,1110,140,'#19263b','#42536c');txt(70,1290,'05  代表体験をひとつの世界で成立させる',33,b=True);pill(915,1340,'未成立','#bfcee4','#293b56');txt(70,1341,'身体・物体・生活・供給・権限・時刻・保存を実接続',26,'#c8d3e6');txt(70,1380,'合格後、本番基盤・各体験の実装へ',25,'#a6b8cf')
arrow(1415)
panel(45,1460,1110,123,'#19263b','#42536c');txt(70,1476,'06  全32章への展開・規模検証',33,b=True);pill(915,1485,'後工程','#bfcee4','#293b56');txt(70,1531,'人口5億／交通・産業・自律生活／マルチ・時間',27,'#c8d3e6')
arrow(1583)
panel(45,1625,1110,112,'#19263b','#42536c');txt(70,1641,'07  最適化・実機・製品品質',33,b=True);pill(915,1650,'後工程','#bfcee4','#293b56');txt(70,1695,'Windows・描画／FPS・遊べる品質・製品判定',27,'#c8d3e6')
txt(50,1761,'進捗表示は工程の位置。全体の完成率は未算定。',23,'#9daec7');im.save(P/'LIVS-R07-roadmap.png')
