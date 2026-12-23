from PIL import Image,ImageDraw,ImageFont,ImageOps
import json
from pathlib import Path
from fixture import run
W,H=1440,900;BG="#151C1D";P="#25302F";P2="#30403D";LINE="#4F635F";INK="#F7F4EB";MUTE="#B6C6BE";GOLD="#E7BE75";RED="#F08076";TEAL="#78D8C4";BLUE="#9AD3E8";DARK="#17211F"
F="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc";B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fonts={};files=[]
def ft(s,b=False):
 k=s,b
 if k not in fonts:fonts[k]=ImageFont.truetype(B if b else F,s,index=0)
 return fonts[k]
def t(x,y,s,sz=23,c=INK,b=False,a="lt"):
 d.text((x,y),s,font=ft(sz,b),fill=c,anchor=a);bb=d.textbbox((x,y),s,font=ft(sz,b),anchor=a)
 assert bb[0]>=-1 and bb[1]>=-1 and bb[2]<=W+1 and bb[3]<=H+1,(s,bb)
def box(x,y,w,h,fill=P,out=LINE,rad=20):d.rounded_rectangle((x,y,x+w,y+h),radius=rad,fill=fill,outline=out,width=2)
def btn(x,y,w,s,on=True):
 box(x,y,w,52,"#284B43" if on else DARK,TEAL if on else LINE,15);t(x+w/2,y+26,s,21,TEAL if on else MUTE,True,"mm")
def chip(x,y,s,c=GOLD,w=None):
 w=w or int(d.textlength(s,font=ft(19)))+32;box(x,y,w,38,DARK,c,18);t(x+16,y+8,s,19,c,True);return w
def line(x,y,w=1320):d.line((x,y,x+w,y),fill=LINE,width=2)
def header(num,title,sub,stage):
 global im,d
 im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
 t(40,28,"LIVS",40,GOLD,True);t(175,36,f"{num}  {title}",31,INK,True);t(1400,40,stage,23,TEAL,True,"rt");line(40,94,1360)
 t(40,111,sub,21,MUTE);line(40,835,1360)
 t(40,853,"ヒトリヴ  身だしなみ・創作 UI 設計案 R01",18,MUTE)
 t(1400,853,"候補図・人工数値 ・ 実ゲーム未実装",18,GOLD,True,"rt")
def crop(src,rect,target):
 global d
 image=Image.open(src).convert("RGB").crop(rect);image=ImageOps.contain(image,(target[2],target[3]),Image.Resampling.LANCZOS)
 x=target[0]+(target[2]-image.width)//2;y=target[1]+(target[3]-image.height)//2
 im.paste(image,(x,y));d=ImageDraw.Draw(im);d.rectangle((x,y,x+image.width,y+image.height),outline=LINE,width=2)
def save(n,photo=False):
 f=n+('.jpg' if photo else '.png');im.save(f,quality=93,subsampling=0,optimize=True) if photo else im.save(f,optimize=True);files.append(f)
def swatches(x,y,colors):
 for i,c in enumerate(colors):d.rounded_rectangle((x+i*62,y,x+i*62+48,y+42),radius=10,fill=c,outline=INK if i==0 else LINE,width=2)
def bar(x,y,w,v,col=TEAL):
 d.rounded_rectangle((x,y,x+w,y+16),radius=8,fill=DARK,outline=LINE,width=1);d.rounded_rectangle((x,y,x+w*v,y+16),radius=8,fill=col)
header("01","美容・カットの希望と操作","希望の髪型指定と自分で細かく操作する方法を分ける。髪の状態・技能・材料で結果が変わる。","髪 → 設計案")
box(40,165,828,610)
t(66,191,"現在の髪型の参考",24,GOLD,True);t(468,191,"希望の参考",24,GOLD,True)
crop("hair.png",(107,126,441,523),(66,231,374,444));crop("hair.png",(462,126,796,523),(468,231,374,444))
t(66,694,"未採用の髪型比較候補",18,MUTE);t(468,694,"別生成図：同一3Dではない",18,MUTE)
box(891,165,509,610);t(916,189,"操作する部位・条件",26,INK,True)
btn(915,242,460,"希望を指定して任せる");btn(915,305,460,"直接カット／施術",False)
t(916,390,"部位",22,GOLD,True);t(1050,390,"前髪  ・  選択中",22)
t(916,439,"根から毛先までの長さ（例）",21,MUTE)
t(916,479,"100 mm → 65 mm",29,INK,True);bar(916,530,460,.65,GOLD)
t(916,576,"毛の自然な癖・密度・色を保持",21);t(916,618,"実行前に技能・時間・材料を確認",19,MUTE)
btn(915,688,460,"仕上がり・成立条件を確認")
save("01-hair",True)
header("02","髪質・施術・成長の履歴","生来の毛質と、施術した部分・再成長・短期の濡れ/寝ぐせは別々に管理。","髪 → 区間編集")
box(40,165,594,610);t(66,188,"毛の参考画像",26,INK,True)
crop("hair.png",(1173,550,1508,978),(72,239,528,446))
t(66,705,"独立生成の施術参考（未採用）",19,MUTE)
box(656,165,744,610);t(682,188,"毛根から毛先まで（人工例）",27,INK,True)
t(682,243,"カット前 100mm",23,GOLD,True)
x,y,w=688,291,654
d.rounded_rectangle((x,y,x+w,y+44),radius=9,fill="#B5816D")
d.rectangle((x,y,x+w*.2,y+44),fill="#655144")
t(x,y+61,"自然根 20",20,MUTE);t(x+w*.24,y+61,"施術区間 80",20,MUTE)
t(682,389,"カット案 65mm",23,GOLD,True)
d.rounded_rectangle((x,438,x+w*.65,482),radius=9,fill="#B5816D")
d.rectangle((x,438,x+w*.2,482),fill="#655144")
d.rectangle((x+w*.65,438,x+w,482),outline=RED,width=2)
t(x,497,"自然根20",20,MUTE);t(x+w*.24,497,"処理45",20,MUTE);t(x+w*.71,497,"除去35",20,RED,True)
line(682,545,692);t(682,568,"変更できる状態",22,GOLD,True)
t(682,605,"カラー・質感・カール・ツヤ・濡れ",22);t(682,645,"生来の色／癖／成長特性は別保存",20,MUTE)
btn(682,694,330,"編集案を戻す",False);btn(1040,694,330,"実行の条件確認")
save("02-hair-state",True)
header("03","自由な衣服の設計","既存テンプレートから編集、または新規型紙。見た目・素材・構造・実機能を独立して設計。","衣服 → 型紙")
box(40,165,790,610);t(64,188,"2D型紙（模式・実寸指定例）",25,INK,True)
# schematic sewing panel pair, no production pattern.
for i,(cx,lab) in enumerate([(232,"前身頃L"),(592,"後身頃L")]):
 x=cx-114;y=278
 pts=[(x,y+34),(x+55,y),(x+115,y+30),(x+174,y),(x+228,y+34),(x+199,y+130),(x+205,y+314),(x+23,y+314),(x+29,y+130)]
 d.polygon(pts,fill="#536C65",outline=TEAL,width=3)
 d.line((x+29,y+130,x+23,y+314),fill=GOLD,width=7)
 d.line((x+114,y+76,x+114,y+270),fill=INK,width=2);d.polygon([(x+114,y+66),(x+106,y+86),(x+122,y+86)],fill=INK)
 t(cx,y+341,lab,22,INK,True,"mt");t(cx,y+379,"接続辺 520 mm",20,GOLD,False,"mt")
t(64,237,"裁断線／縫合線／地の目・辺ID",20,MUTE)
chip(64,711,"縫合辺長一致（人工検査）",TEAL,300)
box(852,165,548,610);t(876,188,"立体の参考と編集項目",26,INK,True)
crop("clothing.png",(345,117,680,750),(885,237,230,425));t(1127,248,"形",22,GOLD,True)
t(1127,290,"襟・袖・丈",20);t(1127,341,"ポケット",20);t(1127,393,"素材・柄",20);t(1127,445,"縫合・留具",20)
swatches(1127,501,["#C0A693","#788C84","#495453"])
t(876,683,"仮参照：実際の3D試着は未実施",18,MUTE);btn(876,716,498,"型紙・試着の検査")
save("03-pattern",True)
header("04","体格ごとの試着・状態・手入れ","衣服の個体IDを維持。サイズ差、布物性、汚れ、濡れ、摩耗、洗濯と修理を分離。","衣服 → 検査")
box(40,165,557,610);t(64,189,"外見の参考",26,INK,True)
crop("clothing.png",(345,823,680,1495),(75,236,485,465))
t(65,708,"未採用衣装候補・試着結果ではない",19,MUTE)
box(619,165,781,342);t(643,189,"型紙と身体のサイズ差（人工例）",25,INK,True)
for i,(lab,body,cloth,delta) in enumerate([("基準胸囲","1000","1080","+80mm"),("別身体胸囲","1150","1080","−70mm"),("型紙修正後","1150","1230","+80mm")]):
 yy=254+i*73;t(643,yy,lab,21,INK,True);t(875,yy,"身体 "+body,20,MUTE);t(1050,yy,"服 "+cloth,20,MUTE);t(1280,yy,delta,21,RED if i==1 else TEAL,True,"rt");line(643,yy+53,732)
t(643,470,"不足時は型紙修正。身体を縮めて合わせない。",19,GOLD)
box(619,525,781,250);t(643,548,"衣服の状態（着用中の例）",24,INK,True)
for i,(lab,val,col) in enumerate([("汚れ",.45,GOLD),("濡れ",.25,BLUE),("摩耗",.18,RED)]):
 yy=597+i*39;t(643,yy,lab,20,MUTE);bar(738,yy+5,280,val,col)
btn(1050,601,319,"洗濯・乾燥・修理");t(643,731,"状態は衣服IDに残る。着脱・収納・時間を共有。",18,MUTE)
save("04-fit-care",True)
header("05","設計図と実物の共有を分ける","世界をまたいで共有するのは設計情報。別世界には完成品や資材・技能をコピーしない。","創作 → 再制作")
box(40,165,1360,228);t(65,188,"設計図   D01 / rev2",28,INK,True);chip(65,245,"共有可能な設計データ",TEAL,295);t(65,305,"部品・寸法・素材の指定・縫合・装飾・機能条件",23)
t(1374,250,"実物・所有権・在庫は共有しない",22,GOLD,True,"rt")
box(40,420,657,355);t(65,444,"世界 A ｜ 既に制作済み",25,INK,True)
for i,(a,b) in enumerate([("設計図","D01 rev2"),("材料","使用済み 2（人工）"),("設備・技能","条件成立"),("完成品ID","world-A:craft-1")]):
 yy=506+i*50;t(65,yy,a,21,MUTE);t(270,yy,b,22,TEAL if i==3 else INK,True if i==3 else False)
box(719,420,681,355);t(743,444,"世界 B ｜ 設計図を受け取る",25,INK,True)
for i,(a,b,c) in enumerate([("設計図","D01 rev2",TEAL),("材料","0 / 必要2（人工）",RED),("設備・技能","条件の確認が必要",GOLD),("完成品ID","未制作",MUTE)]):
 yy=506+i*50;t(743,yy,a,21,MUTE);t(955,yy,b,21,c,True)
btn(743,704,630,"材料・設備・技能が揃ったら制作",False)
save("05-sharing")
header("06","化粧・ネイル・装身具の自由編集","体表、色柄、形状、装着物を別データとして扱い、生活・手入れで変化する。","外見 → レイヤー")
box(40,165,595,610);t(64,189,"顔・外見の参考",25,INK,True)
crop("hair.png",(107,550,441,978),(82,234,505,455));t(65,709,"未採用の独立生成候補",19,MUTE)
box(657,165,743,610);t(682,188,"編集するレイヤー",26,INK,True)
for i,(a,b) in enumerate([("化粧","色・範囲・質感／洗う・崩れ"),("爪","形・長さ・色・模様／成長と手入れ"),("模様","表面位置・形・色／持続状態"),("装身具","形・素材・構造・装着点／実機能")]):
 yy=242+i*94;box(682,yy,691,80,DARK,TEAL if i==0 else LINE,14);t(702,yy+10,a,23,GOLD,True);t(870,yy+15,b,20,MUTE)
swatches(682,636,["#CE8C7C","#9B665D","#D1B8A3","#626F69","#B5A36B"])
t(682,689,"身体寸法と個体IDは保持",19,MUTE);btn(1043,692,330,"外見案を確認")
save("06-appearance",True)
sheet=Image.new("RGB",(1440,1450),BG);sd=ImageDraw.Draw(sheet)
sd.text((32,20),"LIVS 身だしなみ・創作｜6画面の設計案",font=ft(32,True),fill=GOLD)
sd.text((32,60),"画像は従来の公開候補・実ゲームや同一3Dの結果ではない",font=ft(20),fill=MUTE)
for i,f in enumerate(files):
 pic=Image.open(f).resize((720,450),Image.Resampling.LANCZOS);sheet.paste(pic,((i%2)*720,100+(i//2)*450))
sheet.save("overview.jpg",quality=93,subsampling=0,optimize=True)
Path("layout.json").write_text(json.dumps({"scope":"static UI reference, non-adopted art crops","screens":files,"overview":"overview.jpg","frame":[W,H],"source_hair_sha":"268cd2e5e42acbd90f6b9dfee8e7f9fd059542ee","source_clothing_sha":"af14b9b329beb379da861e6c8bf376450add8fa6"},ensure_ascii=False,indent=2)+"\n")
