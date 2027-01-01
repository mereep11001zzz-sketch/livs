from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
im=Image.new('RGB',(1200,1450),'#0d192b');d=ImageDraw.Draw(im)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-'
def t(x,y,s,size=31,c='#edf5ff',b=False):d.text((x,y),s,font=ImageFont.truetype(font+('Bold' if b else 'Regular')+'.ttc',size,index=0),fill=c)
def box(y,h,fill='#16273d',border='#415571'):d.rounded_rectangle((45,y,1155,y+h),22,fill=fill,outline=border,width=2)
t(45,36,'LIVS｜技術原本・Cloud環境',49,b=True);t(47,106,'2027.01.02  現在地：03〜04 世界成立・代表実証',27,'#b1c6df')
box(170,156,'#153a32','#54b38b');t(75,190,'01–02  設計原本：32章・18基盤',35,b=True);t(75,247,'採用済み方針を維持。新規資料で設計を上書きしない。',27,'#bde8d7')
box(350,405,'#263449','#e5b74d');t(75,370,'03–04  現在地：共通技術の取得・環境準備',35,'#ffe3a0',True)
t(75,430,'99候補',30,'#e5eaf1',True);t(75,475,'97',74,'#9ff0c2',True);t(235,507,'原本取得',33,'#c8efd9',True);t(700,475,'2',74,'#f7d18b',True);t(775,507,'権利保留',33,'#f7d18b',True)
d.rounded_rectangle((75,585,1125,614),14,fill='#445570');d.rounded_rectangle((75,585,75+1050*97/99,614),14,fill='#70cda6')
t(75,634,'101,234ファイル台帳／全32章・18基盤へ対応付け',28,'#e0edf9');t(75,689,'独立検査：100,764オブジェクト一致（本番採用0）',27,'#e0edf9')
box(780,330,'#153a32','#54b38b');t(75,805,'Cloud内のCPU制作・実行環境',36,b=True);t(75,867,'Blender 5.3.1  ｜  家具66部品のID・寸法一致',32,'#bde8d7');t(75,917,'Python/C++  ｜  11検査＋合成流出保存',32,'#bde8d7');t(75,967,'Jolt CPU・meshoptimizer  ｜  実行試験成功',31,'#bde8d7');t(75,1030,'外部GPUサービス利用 0／実GPUなし',30,'#ffd9aa',True)
box(1135,200,'#19273e','#425871');t(75,1158,'次：R08で実世界・生活体験への接続を検証',36,b=True);t(75,1218,'個別技術を同一入力で比較し、合格後に共通化する。',29,'#c5d4e7');t(75,1272,'全体の正式不足閉鎖 0・新規技能認定 0',27,'#f7d18b')
t(46,1375,'取得 ≠ 実装 ≠ 製品合格。99候補は既存の99不足台帳とは別。',24,'#aebed3')
im.save(P/'LIVS-OSS-acquisition-R01.png')
