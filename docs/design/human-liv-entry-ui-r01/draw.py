from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json
from fixture import check
W,H=1440,900
BG="#151C1D";P="#25302F";P2="#30403D";LINE="#4F635F";INK="#F7F4EB";MUTE="#B6C6BE";GOLD="#E7BE75";RED="#F08076";TEAL="#78D8C4";BLUE="#9AD3E8";DARK="#17211F"
F="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"; B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fonts={};files=[]
def ft(s,b=False):
 k=s,b
 if k not in fonts:fonts[k]=ImageFont.truetype(B if b else F,s,index=0)
 return fonts[k]
def t(x,y,s,sz=23,c=INK,b=False,a="lt"):
 d.text((x,y),s,font=ft(sz,b),fill=c,anchor=a);bb=d.textbbox((x,y),s,font=ft(sz,b),anchor=a)
 assert bb[0]>=-1 and bb[1]>=-1 and bb[2]<=W+1 and bb[3]<=H+1,(s,bb)
def box(x,y,w,h,fill=P,out=LINE,rad=20):
 d.rounded_rectangle((x,y,x+w,y+h),radius=rad,fill=fill,outline=out,width=2)
def btn(x,y,w,s,on=True):
 box(x,y,w,52,"#284B43" if on else DARK,TEAL if on else LINE,15)
 t(x+w/2,y+26,s,21,TEAL if on else MUTE,True,"mm")
def chip(x,y,s,c=GOLD,w=None):
 w=w or int(d.textlength(s,font=ft(19)))+32
 box(x,y,w,38,DARK,c,18);t(x+16,y+8,s,19,c,True);return w
def line(x,y,w=1320):d.line((x,y,x+w,y),fill=LINE,width=2)
def heading(num,title,sub,stage):
 global im,d
 im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
 t(40,28,"LIVS",40,GOLD,True);t(175,36,f"{num}  {title}",32,INK,True)
 t(1400,40,stage,23,TEAL,True,"rt");line(40,94,1360)
 t(40,111,sub,21,MUTE)
 line(40,835,1360)
 t(40,853,"ヒトリヴ  人生開始・継承 UI 設計案 R01",18,MUTE)
 t(1400,853,"架空データ ・ 実ゲーム未実装",18,GOLD,True,"rt")
def portrait(cx,cy,r,color,hair):
 # Deliberately neutral geometric placeholder, not concept art or accepted 3D.
 d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=DARK,outline=color,width=3)
 d.rounded_rectangle((cx-r*.70,cy+r*.30,cx+r*.70,cy+r*.82),radius=26,fill=color)
 d.ellipse((cx-r*.41,cy-r*.62,cx+r*.41,cy+r*.36),fill="#BEA98E")
 if hair=="short":
  d.pieslice((cx-r*.45,cy-r*.68,cx+r*.45,cy+r*.17),180,359,fill="#645449")
 elif hair=="long":
  d.rounded_rectangle((cx-r*.47,cy-r*.57,cx+r*.47,cy+r*.43),radius=30,fill="#5B473C")
  d.ellipse((cx-r*.33,cy-r*.41,cx+r*.33,cy+r*.35),fill="#BEA98E")
 else:
  d.pieslice((cx-r*.44,cy-r*.68,cx+r*.44,cy+r*.27),185,357,fill="#79635D")
 t(cx,cy+9,"•  •",18,INK,False,"mm")
def save(n):
 f=n+'.png';im.save(f,optimize=True);files.append(f)
heading("01","世界と人生を選ぶ","世界の地理・社会は共通。遊び方と人生の開始方法を独立して選択。","世界設定 → 開始")
box(40,165,570,598);t(66,188,"世界の設定",30,INK,True)
for y,title,desc in [(242,"既存の世界","生活・社会・文化が存在"),(334,"遊び方","ひとり／複数人"),(426,"公開範囲","招待制／公開制"),(518,"現実性","プリセット＋項目別設定")]:
 t(66,y,title,23,GOLD,True);t(66,y+37,desc,24);line(66,y+76,518)
t(66,617,"全員共通の世界設定",21,MUTE)
t(66,658,"暦：四季各14日 ・ 通常12倍速",22)
box(639,165,761,280);chip(665,187,"A",TEAL,56);t(739,188,"既に生きているリヴの人生",32,INK,True)
t(663,253,"世界内にいるリヴから選ぶ",25)
t(663,307,"質問で候補を見つける／一覧／ランダム",23,MUTE);btn(1108,371,266,"既存人生を選ぶ")
box(639,461,761,302);chip(665,483,"B",GOLD,56);t(739,484,"新しいリヴとして人生を始める",30,INK,True)
t(663,549,"自立年齢を基本に、誕生・任意年齢も選択",23)
t(663,603,"希望する過去と世界の整合を確認する",23,MUTE);btn(1108,686,266,"新規人生を選ぶ")
save("01-world")
heading("02","質問から人生の候補を探す","希望は適合度の参考。候補の人生や個性を勝手に変更しない。","既存人生 → 希望")
box(40,165,370,597);t(64,188,"選択方法",25,INK,True)
btn(64,244,322,"質問で選ぶ");btn(64,310,322,"候補一覧",False);btn(64,376,322,"ランダム",False)
t(64,470,"選び方は後から変更可能",18,MUTE);t(64,518,"回答しない項目は任意",18,MUTE)
box(435,165,965,597)
chip(460,187,"質問例  1 / 3",GOLD,180)
t(460,247,"どんな場所で生活したい？",34,INK,True)
for i,(lab,desc,on) in enumerate([("街","仕事や人との交流が多い場所",True),("郊外","落ち着いた生活環境",False),("開拓地","新しい暮らしをつくる環境",False),("こだわらない","地域は候補にお任せ",False)]):
 yy=309+i*86;box(460,yy,915,70,P2 if on else DARK,TEAL if on else LINE,14)
 t(484,yy+12,lab,24,TEAL if on else INK,True);t(753,yy+16,desc,22,MUTE)
btn(460,677,220,"戻る",False);btn(1125,677,250,"次の質問")
save("02-question")
heading("03","自分に合う候補を比較する","3件は説明のための例。最終候補数・質問・順位計算は試験後に決定。","既存人生 → 比較")
chip(40,160,"希望：街・創作・20〜35歳",GOLD,370)
choices=check()["preview"]
for i,c in enumerate(choices):
 x=40+i*460;co=[TEAL,GOLD,BLUE][i]
 box(x,222,440,537,P,co if i==0 else LINE);portrait(x+220,335,88,co,["long","short","short"][i])
 t(x+220,439,c["name"]+"  "+str(c["age"])+"歳",31,INK,True,"mt")
 t(x+220,492,c["region"]+"  /  "+c["activity"],23,MUTE,False,"mt")
 t(x+20,544,c["public_history"],20,INK)
 matches={"region":"地域","activity":"活動","age":"年齢"}
 t(x+20,600,"希望と合う項目：",20,GOLD,True)
 t(x+20,636,"・".join(matches[v] for v in c["matching"]),22,TEAL)
 btn(x+20,688,400,"このリヴを確認",True)
t(40,784,"立ち絵は仮の識別アイコン。実際の候補選択画面では個体別3Dの確認が必要。",20,MUTE)
save("03-candidates")
heading("04","元の個体を保って微調整する","顔・身長・体型・個性は元の個体から大きく外さない。履歴・知識・関係は保持。","既存人生 → 微調整")
box(40,165,675,596);t(64,187,"本人の確認",28,INK,True)
portrait(205,365,100,TEAL,"long");portrait(535,365,100,TEAL,"long")
t(205,492,"元の個体",25,INK,True,"mt");t(535,492,"調整プレビュー",25,INK,True,"mt")
t(65,553,"個体ID  L01  ・ 年齢 25歳 ・ 経歴は保持",22,GOLD)
t(65,604,"実際の造形原本・個体別の許容範囲から表示する",20,MUTE)
chip(65,669,"人体3D未制作：仮のアイコン",GOLD,395)
box(735,165,665,596);t(760,187,"調整項目",28,INK,True)
for i,(title,desc) in enumerate([("顔の輪郭・目鼻口","元の顔立ちの範囲"),("身長","個体別の実寸限界"),("体型","骨格・筋・脂肪の整合"),("性格","元の傾向を残す")]):
 yy=242+i*98;t(760,yy,title,24,GOLD,True);t(760,yy+36,desc,20,MUTE)
 box(1122,yy+15,247,32,DARK,LINE,10);d.line((1144,yy+31,1346,yy+31),fill=LINE,width=4);d.ellipse((1240,yy+20,1262,yy+42),fill=MUTE)
t(760,641,"範囲未確定・実測前は調整を確定しない",20,GOLD,True)
btn(760,690,260,"初期値に戻す",False);btn(1110,690,260,"人生へ進む",False)
save("04-adjust")
heading("05","新しいリヴの人生を組み立てる","希望を指定し、未指定部分は世界・年齢・関係・所有と矛盾しない範囲で生成。","新規人生 → 過去の確認")
box(40,165,565,598);t(64,188,"開始年齢",27,INK,True)
btn(64,241,517,"自立できる年齢から")
btn(64,307,517,"誕生から",False)
btn(64,373,517,"任意の年齢から",False)
t(64,460,"希望   ・   例",24,GOLD,True)
for i,lab in enumerate(["暮らす場所  郊外","経験  創作・学習","家族  お任せ","住居・持ち物  世界と整合"]):
 t(64,512+i*42,lab,23)
box(625,165,775,598);t(650,188,"生成された過去（確認用）",27,INK,True)
for i,(age,lab) in enumerate([("0歳","生まれた"),("17歳","学習した"),("22歳","創作を経験した"),("24歳","いま人生を開始")]):
 yy=252+i*83;d.ellipse((657,yy+5,677,yy+25),fill=TEAL)
 if i<3:d.line((667,yy+25,667,yy+83),fill=LINE,width=3)
 t(700,yy,age,23,GOLD,True);t(833,yy,lab,25)
t(650,592,"世界の事実を書き換えない。所有・関係・経験を検査。",22,MUTE)
btn(650,690,290,"希望を修正",False);btn(1090,690,285,"確認して開始")
save("05-new")
heading("06","人生の節目で次の人生へ","自由な随時切替ではない。経験・所有・関係は世界内の仕組みで引き継ぐ。","継承 → 次の人生")
box(40,165,680,597);t(64,188,"これまでの人生",28,INK,True)
chip(64,247,"プレイヤーの記録",GOLD,250)
for i,s in enumerate(["暮らしや仕事の経験","家族・関係の出来事","習得・創作・所有の履歴"]):t(64,315+i*57,s,24)
t(64,511,"次のリヴへ自動コピーされないもの",22,RED,True)
t(64,550,"本人の記憶・技能・人間関係",25)
t(64,620,"財産などは世界内で成立した継承のみ",21,MUTE)
box(741,165,659,597);t(765,188,"次の人生の選び方",28,INK,True)
for i,(a,b) in enumerate([("家族・関係者","適格性と操作権を確認"),("別の既存リヴ","質問・一覧・ランダム"),("新しく生まれるリヴ","世界と矛盾しない過去を確認")]):
 y=247+i*112;box(765,y,611,92,DARK,LINE,15);t(785,y+12,a,25,GOLD,True);t(785,y+52,b,20,MUTE)
btn(765,690,280,"記録を見る",False);btn(1096,690,280,"候補を選ぶ")
save("06-handover")
heading("07","候補が選べなくなったとき","世界は動き続ける。候補選択時と開始時の状態が変わった場合も整合を守る。","失敗 → 再選択")
box(40,165,1360,597);chip(72,196,"例：候補の競合",RED,240);t(72,267,"このリヴは現在選べません",37,INK,True)
t(72,333,"別のプレイヤーが先に人生を開始した、または世界の状態が変わりました。",26)
line(72,404,1296)
t(72,432,"あなたの選択",24,GOLD,True);t(72,470,"希望条件は保持。操作権・個体の記録・世界の状態は変更していません。",24)
t(72,530,"現在の候補を取り直すか、他の選択方法に切り替えます。",24)
btn(72,679,295,"条件を変更",False);btn(994,679,374,"候補を更新")
save("07-conflict")
sheet=Image.new("RGB",(1440,1540),BG);sd=ImageDraw.Draw(sheet)
sd.text((32,20),"LIVS 人生開始・継承 UI｜7画面のうち6画面",font=ft(32,True),fill=GOLD)
sd.text((32,59),"設計モック／候補と数値は架空／最終UI未採用",font=ft(20),fill=MUTE)
for i,name in enumerate(files[:6]):
 pic=Image.open(name).resize((720,450),Image.Resampling.LANCZOS);sheet.paste(pic,((i%2)*720,100+(i//2)*450))
sheet.save("overview.png",optimize=True)
Path("layout.json").write_text(json.dumps({"scope":"static UI mockups; not game","frame":[W,H],"screens":files,"overview":"overview.png","palette":{"background":BG,"panel":P,"accent":GOLD,"action":TEAL}},ensure_ascii=False,indent=2)+"\n")
