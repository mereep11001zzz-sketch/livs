"""Layout mockups, background is cropped from already published R02 concept, not gameplay."""
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
from pathlib import Path
import json
from ui_fixture import S, view, active_sample
W,H=1440,900
BG="#141B1C"; P="#252E2D"; P2="#303A38"; LINE="#546360"; INK="#F7F4EB"; MUTE="#B7C2BB"; GOLD="#E7BE75"; RED="#F08076"; TEAL="#78D8C4"; BLUE="#9AD3E8"; GREEN="#B8D777"; DARK="#17211F"
FONT="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fonts={}
layouts={}
V=view(S,S["actor_id"])
def ft(size,bold=False):
    k=(size,bold)
    if k not in fonts:fonts[k]=ImageFont.truetype(BOLD if bold else FONT,size,index=0)
    return fonts[k]
def txt(x,y,s,size=25,fill=INK,bold=False,anchor="lt"):
    d.text((x,y),s,font=ft(size,bold),fill=fill,anchor=anchor)
    bb=d.textbbox((x,y),s,font=ft(size,bold),anchor=anchor)
    assert bb[0]>=-1 and bb[1]>=-1 and bb[2]<=W+1 and bb[3]<=H+1,(s,bb)
def box(x,y,w,h,fill=P,outline=LINE,r=19):
    d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=fill,outline=outline,width=2)
def tag(x,y,s,color=GOLD,w=None):
    width=w or int(d.textlength(s,font=ft(19)))+28
    box(x,y,width,35,DARK,color,16);txt(x+14,y+6,s,19,color,True)
    return width
def bar(x,y,w,h,val,color,bg="#46514D"):
    box(x,y,w,h,bg,bg,8);d.rounded_rectangle((x,y,x+max(2,w*val),y+h),radius=8,fill=color)
def face(x,y,r,kind="穏やか"):
    d.ellipse((x-r,y-r,x+r,y+r),fill=GOLD)
    c="#44372A"
    if kind=="集中":
        d.line([(x-r*.48,y-r*.22),(x-r*.1,y-r*.04)],fill=c,width=5);d.line([(x+r*.48,y-r*.22),(x+r*.1,y-r*.04)],fill=c,width=5)
    else:
        d.arc((x-r*.52,y-r*.37,x-r*.08,y+r*.12),0,180,fill=c,width=5)
        d.arc((x+r*.08,y-r*.37,x+r*.52,y+r*.12),0,180,fill=c,width=5)
    d.arc((x-r*.42,y-r*.12,x+r*.42,y+r*.55),10,170,fill=c,width=5)
def begin(title,sub,time):
    global im,d
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    txt(32,25,"LIVS",34,GOLD,True)
    txt(144,30,title,27,INK,True)
    txt(1430,25,f"春 5日  {time}",23,INK,True,"rt")
    d.line((32,80,1408,80),fill=LINE,width=2)
    txt(32,850,sub,17,MUTE)
    txt(1408,850,"設計モック / 架空データ / ゲーム未実装",17,GOLD,True,"rt")
def bgscene(exercise=False):
    global d
    src=Image.open("reference.png").convert("RGB").crop((4,725,1216,1150) if exercise else (4,73,1216,508))
    # use entire artwork width, viewport clipped; mock HUD is freshly drawn.
    img=ImageOps.fit(src,(1376,490),method=Image.Resampling.LANCZOS)
    im.paste(img,(32,94));d=ImageDraw.Draw(im)
    d.rounded_rectangle((32,94,1408,584),radius=12,outline=LINE,width=2)
def hud(compact=False, hp=V["hud"]["hp"],st=V["hud"]["stamina"]):
    box(486,706,468,113,P,LINE)
    txt(508,723,"♥ 体力",22,RED,True);bar(643,728,284,15,hp,RED)
    d.polygon([(518,771),(508,787),(518,787),(513,801),(531,781),(520,781)],fill=TEAL);txt(536,768,"スタミナ",22,TEAL,True);bar(643,774,284,15,st,TEAL)
    layouts.setdefault("hud_rect",[486,706,468,113])
    box(32,662,408,157)
    face(91,721,40,"集中" if compact else "穏やか");txt(146,679,"集中" if compact else V["mind"]["mood"],23,INK,True)
    if not compact:
        for i,(lab,key,col) in enumerate([("空腹","hunger",GOLD),("眠気","sleepiness",BLUE),("疲労","fatigue",GREEN)]):
            yy=715+i*29;txt(146,yy,lab,17,MUTE);bar(224,yy+5,187,9,V["hud"][key],col)
    else:txt(146,725,"空腹・眠気・疲労",19,MUTE);txt(146,761,"詳細は必要な時だけ",18,MUTE)
def nav(x,y,label,key,color=GOLD):
    box(x,y,168,43,DARK,LINE,15);txt(x+13,y+9,key,18,color,True);txt(x+54,y+9,label,18,INK)
def finish(name):
    if name.startswith(("01","02","05")):
        im.save(name+".jpg",quality=93,subsampling=0,optimize=True);return name+".jpg"
    im.save(name+".png",optimize=True);return name+".png"
begin("01  日常・本人の気分","HUD：常に同じ位置のHP/スタミナ。気分と生活状態を左下、暦・時刻は右上。","08:30");bgscene()
tag(50,112,"日常",GOLD,90)
box(50,602,868,45,DARK,LINE,14);txt(69,612,"いまの考え： "+V["mind"]["thought"],21)
nav(1032,610,"任せる","Q");nav(1224,610,"話す","E")
hud();box(988,684,420,135);txt(1012,702,"自分で操作中",20,GOLD,True)
txt(1012,738,"今日の予定  10:00 図書館",20);txt(1012,780,"詳細［Tab］   予定［J］",18,MUTE)
finish("01-daily")
begin("02  会話・相手への感情","自分の相手への気持ちは表示。相手の内心は表示せず、観察と推測だけを出す。","08:31");bgscene()
box(50,111,732,279,"#252E2D",LINE,16);txt(75,132,"自分 → ミナ",25,GOLD,True)
face(104,207,30);txt(158,187,"親しみ",22,INK,True);bar(292,193,210,12,.76,GOLD)
txt(158,231,"緊張",22,INK,True);bar(292,237,210,12,.26,BLUE)
txt(75,294,"本人の考え",17,MUTE);txt(75,326,"久しぶりに話せて嬉しい。でも少し緊張する。",21)
box(832,111,558,279,"#252E2D",LINE,16);txt(856,132,"相手の様子",25,INK,True)
tag(856,181,"観察",TEAL);txt(856,227,"笑顔で返事をした",22)
tag(856,268,"推測・確定ではない",GOLD);txt(856,313,"話しやすそう",24)
box(50,418,1340,151,"#242E2C",LINE,19)
txt(76,439,"ミナ",19,GOLD,True);txt(76,477,"「今日は何をするの？」",29,INK,True)
txt(76,529,"自分の発話：自由入力 または 選択肢",18,MUTE)
box(50,602,1100,45,DARK,LINE,14);txt(68,613,"1. 図書館へ行くよ     2. 一緒に出かける？     3. 自由に話す",21)
nav(1224,602,"閉じる","Esc");hud();box(988,684,420,135)
txt(1008,702,"長期的な関係（自分側）",19,GOLD,True)
for i,(lab,v) in enumerate([("好意",.71),("信頼",.63),("尊敬",.48)]):
    yy=738+i*23;txt(1008,yy,lab,17,MUTE);bar(1100,yy+5,280,9,v,TEAL)
finish("02-conversation")
begin("03  身体の状態・検査記録","色に加えて文字・マーク・左右を表示。感じた症状と検査記録、未知の原因は別。","08:36")
# schematic, NOT 3D anatomy
box(32,94,662,550,P,LINE)
txt(56,115,"部位の状態",28,INK,True);tag(56,165,"模式人体図",GOLD)
def diagram(cx,y,back=False):
    # adult clothed neutral pictogram only. Front right forearm = viewer left.
    d.ellipse((cx-24,y,cx+24,y+48),fill="#B4BCB6",outline=LINE,width=2)
    d.rounded_rectangle((cx-42,y+53,cx+42,y+177),radius=31,fill="#8C9A91",outline=LINE,width=2)
    for side in [-1,1]:
        d.line((cx+side*35,y+76,cx+side*66,y+137),fill="#B4BCB6",width=22)
        d.line((cx+side*66,y+137,cx+side*76,y+207),fill="#B4BCB6",width=19)
        d.ellipse((cx+side*76-10,y+200,cx+side*76+10,y+224),fill="#B4BCB6")
        d.line((cx+side*22,y+166,cx+side*26,y+255),fill="#8C9A91",width=35)
        d.line((cx+side*26,y+255,cx+side*30,y+334),fill="#9FAA9F",width=30)
        d.rounded_rectangle((cx+side*30-19,y+331,cx+side*30+19,y+349),radius=8,fill="#B4BCB6")
    a=1 if back else -1
    for xx,yy in [(cx+a*70,y+172),(cx-a*26,y+255)]:
        d.ellipse((xx-15,yy-15,xx+15,yy+15),fill=GOLD,outline=DARK,width=3)
        txt(xx,yy+1,"!",21,DARK,True,"mm")
    txt(cx-103,y+170,"左" if back else "右",15,INK,True,"mm")
    txt(cx+103,y+170,"右" if back else "左",15,INK,True,"mm")
diagram(220,220,False);diagram(501,220,True)
txt(220,597,"正面",20,MUTE,True,"mt");txt(501,597,"背面",20,MUTE,True,"mt")
box(718,94,690,268,P,LINE);txt(742,115,"本人が感じる症状",26,INK,True)
for i,s in enumerate(V["symptoms"]):
    yy=173+i*70;tag(742,yy,s["severity"],GOLD,76);txt(836,yy+4,s["label"],23)
txt(742,317,"原因  未確認  ・  診察や検査で調べられる",20,GOLD)
box(718,379,690,265,P,LINE);txt(742,401,"測定・診察の記録",26,INK,True)
tag(742,458,"測定済",TEAL);txt(886,454,"心拍  78 回/分",26,INK,True)
txt(742,503,"春 5日 08:33  ・  測定器",19,MUTE)
tag(742,546,"未測定",GOLD);txt(886,543,"体温  ――",25,INK)
txt(742,600,"数値は本人が得た記録。現在値を保証しない。",18,MUTE)
hud();box(988,684,420,135);txt(1012,702,"次にできること",20,GOLD,True);txt(1012,740,"休む  /  測定する",22)
txt(1012,780,"状況に応じて診察を受ける",18,MUTE)
finish("03-body")
begin("04  人生記録・予定・成長","記録は本人の経験、成長は測定/同じ尺度、予定は自律行動とプレイヤー操作で連動。","08:36")
box(32,94,696,550,P,LINE);txt(56,115,"人生の記録",28,INK,True);txt(56,161,"自分のリヴ   ・   人生の年表",20,MUTE)
for i,(date,event) in enumerate(V["life_history"]):
    yy=225+i*86
    d.ellipse((60,yy+2,80,yy+22),fill=TEAL)
    if i<2:d.line((70,yy+22,70,yy+86),fill=LINE,width=3)
    txt(102,yy,date,22,GOLD,True);txt(232,yy,event,24)
txt(56,502,"過去の記録は次のリヴの知識にはならない。",19,MUTE)
tag(56,561,"成長の記録を見る",TEAL)
box(750,94,658,286,P,LINE);txt(774,116,"成長の推移（参考値）",25,INK,True)
# explicitly fixture index, no physical unit implied
txt(774,158,"技能の習熟指標  /  デモ用",18,MUTE)
xs=[795+i*86 for i in range(7)];ys=[335-(v-40)*7 for v in V["growth"]]
for gy in [220,270,320]: d.line((790,gy,1380,gy),fill=LINE,width=1)
d.line(list(zip(xs,ys)),fill=TEAL,width=5)
for x,y in zip(xs,ys): d.ellipse((x-5,y-5,x+5,y+5),fill=TEAL)
txt(790,343,"冬13日",16,MUTE);txt(1378,343,"春5日",16,MUTE,False,"rt")
box(750,396,658,248,P,LINE);txt(774,416,"今日の予定",26,INK,True)
for i,(tt,lab,st) in enumerate(V["plans"]):
    yy=471+i*48;txt(774,yy,tt,20,GOLD,True);txt(876,yy,lab,22)
    tag(1230,yy-3,st,TEAL if st=="実行中" else GOLD,145)
hud();box(988,684,420,135);txt(1012,702,"本人とプレイヤーで調整",20,GOLD,True)
txt(1012,740,"予定を追加・変更",22);txt(1012,781,"重大な変化は通知して中断",18,MUTE)
finish("04-life")
begin("05  運動・重要な通知","運動や危険時は生活表示を縮小。HP/スタミナは固定位置。重要な変化は通知。","15:20");bgscene(True)
tag(50,112,"運動中",GOLD,108)
box(50,602,868,45,DARK,LINE,14);txt(69,612,"右前腕の痛みが強くなった  ・  詳細を確認",21,GOLD,True)
nav(1032,610,"中断する","Q");nav(1224,610,"詳細","Tab")
A=view(active_sample(),S["actor_id"]);hud(compact=A["hud"]["life_compact"],hp=A["hud"]["hp"],st=A["hud"]["stamina"]);box(988,684,420,135);txt(1012,702,"重要な状態変化",20,GOLD,True)
txt(1012,738,"中断して状態を確認",20);txt(1012,780,"軽い症状も能力に反映",18,MUTE)
finish("05-active")
files=["01-daily.jpg","02-conversation.jpg","03-body.png","04-life.png","05-active.jpg"]
sheet=Image.new("RGB",(1440,1880),BG);sd=ImageDraw.Draw(sheet)
sd.text((24,18),"LIVS UI R03｜生活・会話・身体・人生記録",font=ft(32,True),fill=GOLD)
sd.text((24,60),"設計モック・既存コンセプトを背景参照に使用・実ゲームではない",font=ft(22),fill=MUTE)
# 4 frames arranged two across at 720 width each; make 2 rows, use vertical full width pairs for readability separately instead
for i,f in enumerate(files[:4]):
    img=Image.open(f).resize((720,450),Image.Resampling.LANCZOS)
    sheet.paste(img,((i%2)*720,110+(i//2)*450))
sheet=sheet.crop((0,0,1440,1025))
sheet.save("overview.jpg",quality=93,subsampling=0,optimize=True)
Path("layout-contract.json").write_text(json.dumps({"version":"R03","canvas":[W,H],"game_view":[32,94,1376,490],"hp_stamina_fixed_rect":layouts["hud_rect"],"screens":files,"source":"R02 artwork crop; no 3D/game","ui_adoption":"proposal"},ensure_ascii=False,indent=2)+"\n")
