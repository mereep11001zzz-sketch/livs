import csv,json
from PIL import Image,ImageDraw,ImageFont
R=list(csv.DictReader(open("outputs/trace.csv"))); O=list(csv.DictReader(open("outputs/offers.csv")))
W,H=1440,870;im=Image.new("RGB",(W,H),"#eaf0f4");d=ImageDraw.Draw(im)
F="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc";B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def t(x,y,s,sz=20,c="#263847",b=False):d.text((x,y),s,font=ImageFont.truetype(B if b else F,sz),fill=c)
def box(q,color,r=16):d.rounded_rectangle(q,radius=r,fill=color)
t(40,22,"LIVS｜仕事・契約・事業の因果関係",39,b=True)
t(42,80,"HL-F103〜105　架空の木工事業を用いた実計算。金額・式・UIは検証用、未採用。",20,"#566e7e")
def panel(x,title,sub):
 box((x,132,x+438,793),"#ffffff",22)
 box((x+12,144,x+426,209),"#243b4b",14)
 t(x+28,151,title,26,"#fff",True);t(x+29,183,sub,14,"#c3d5df")
 return x+27
x=panel(32,"報酬の候補","仕事内容・技能・需要・資金")
labs={"base":"基本条件","higher_skill":"技能のみ増加","higher_demand":"需要のみ増加","higher_work":"仕事量のみ増加","funds_limit":"資金上限130","insufficient":"資金不足50"}
for i,o in enumerate(O):
 y=229+i*79;box((x,y,x+382,y+67),"#f0f5f7" if o["min_offer"] else "#fae9e5",12)
 t(x+13,y+9,labs[o["case"]],20,b=True)
 t(x+13,y+34,(o["min_offer"]+" ～ "+o["max_offer"]+" U") if o["min_offer"] else "提示不可",20,"#187568" if o["min_offer"] else "#b55c53")
t(x,714,"報酬の幅は試験上の仮式",17,"#586e77")
x=panel(501,"双方の契約","提案→交渉→同意→成果→支払")
for i,(a,b,c) in enumerate([("提示","130 U","会社のみ署名"),("条件交渉","145 U","リヴAからの提案"),("双方同意","145 U","資金を確保・契約成立"),("制作","3個","材料6単位を使用"),("報酬の支払い","145 U","完了後に一回だけ"),("再送・旧条件","拒否","残高・在庫を変えない")]):
 y=229+i*79; box((x,y,x+382,y+67),"#eaf4f1" if i!=5 else "#fae9e5",12)
 t(x+12,y+6,a,18,b=True);t(x+12,y+35,b,20,"#146c61" if i!=5 else "#b55c53",True);t(x+160,y+35,c,15,"#5a7582")
t(x,714,"未同意なら契約・報酬なし",17,"#586e77")
x=panel(970,"経営・委任","資金・材料・製品・管理権限")
for i,(a,b,c) in enumerate([("事業資金","500 → 490 U","報酬145・売上160・仕入25"),("材料","6 → 2 単位","使用6、追加仕入2"),("製品","0 → 1 個","制作3、販売2"),("委任仕入れ","25 U 成功","累積上限40・残枠15"),("上限超過／取消後","拒否","事業資金を変更しない")]):
 y=229+i*91;box((x,y,x+382,y+79),"#f0f5f7",12);t(x+12,y+7,a,19,b=True);t(x+12,y+31,b,24,"#187568" if i!=4 else "#b55c53",True);t(x+12,y+58,c,14,"#5a7582")
t(x,714,"権限・所有・資源を別に保持",17,"#586e77")
t(40,820,"Uは架空通貨。ゲーム本編での給与・価格・採用・事業のUIや制度は未確定。",18,"#59717d")
im.save("business-ui.png",optimize=True)
