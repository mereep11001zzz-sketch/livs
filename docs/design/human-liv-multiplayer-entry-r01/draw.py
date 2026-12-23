from PIL import Image,ImageDraw,ImageFont
W,H=1440,840
im=Image.new("RGB",(W,H),"#e9eff4");d=ImageDraw.Draw(im)
F="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc";B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def t(x,y,s,sz=20,c="#243846",bold=False):d.text((x,y),s,font=ImageFont.truetype(B if bold else F,sz),fill=c)
def box(q,c,rad=15):d.rounded_rectangle(q,radius=rad,fill=c)
t(40,25,"LIVS｜複数人で人生を始める・世界を共有する",38,bold=True)
t(42,80,"HL-F112〜114　localhost実通信で確認した人工データ。人物画像・実ゲーム画面ではない。",20,"#55717f")
def panel(x,title,sub):
 box((x,132,x+438,765),"#ffffff",20);box((x+12,144,x+426,216),"#263e4b")
 t(x+28,156,title,26,"#fff",True);t(x+28,191,sub,15,"#bfd3dd")
 return x+25
x=panel(32,"4人の開始候補","同じ家族Fに属する既存リヴ")
for i,(p,choice,candidate) in enumerate([("P1","a または b","b"),("P2","a のみ","a"),("P3","c または d","c"),("P4","d または c","d")]):
 y=239+i*84;box((x,y,x+387,y+73),"#edf4f6")
 t(x+12,y+7,p,22,bold=True);t(x+66,y+10,"希望 "+choice,18);t(x+66,y+38,"提案：リヴ "+candidate,19,"#1d7e6b",True)
t(x,594,"先着順でP1がaを取るとP2が困る",16,"#a35d53")
t(x,626,"組合せ全体を計算：成立候補2組",20,"#1d7e6b",True)
box((x,670,x+387,728),"#26485a");t(x+16,683,"4人の同意で確定",24,"#fff",True)
x=panel(501,"世界設定と合意","設定の版・影響・参加者の意思")
for i,(lab,detail,col) in enumerate([("設定提案：aging 1 → 2","1人の同意だけでは未反映","#eaf2f5"),("P2が拒否","提案取消・現在値1を保持","#fae5e5"),("再提案・4人同意","版1に更新、全員が2を取得","#e4f2ed"),("古い版の再要求","拒否、既存設定を保持","#fae5e5"),("参加者の切断","未確定提案を取消する試験例","#f7efdf")]):
 y=239+i*92;box((x,y,x+387,y+80),col);t(x+12,y+10,lab,21,bold=True);t(x+12,y+42,detail,16,"#486572")
x=panel(970,"世界・再参加","世界IDと操作権を分離")
for i,(lab,detail,col) in enumerate([("世界W・4人参加","時刻1へ進行","#e4f2ed"),("P4が退出","他3人で進行・P4は自律1 tick","#e4f2ed"),("全員退出","時刻2で停止","#f7efdf"),("P4が再参加","同じリヴd・履歴を復元","#e4f2ed"),("別世界Xでaを競合","1人だけ操作権を取得、資産は別","#edf4f6")]):
 y=239+i*92;box((x,y,x+387,y+80),col);t(x+12,y+10,lab,21,bold=True);t(x+12,y+42,detail,16,"#486572")
t(42,793,"数値・候補・同意取消条件は試験用。実際のネットゲーム、声、3D、人数上限、通信性能は未実装。",18,"#59717e")
im.save("multiplayer-ui.png",optimize=True)
