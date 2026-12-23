import csv
from PIL import Image,ImageDraw,ImageFont
R=list(csv.DictReader(open("outputs/assignments.csv")))
S={r["scenario"]:r for r in csv.DictReader(open("outputs/summary.csv"))}
W,H=1440,870
im=Image.new("RGB",(W,H),"#eaf0f4");d=ImageDraw.Draw(im)
F="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"; B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def t(x,y,txt,sz=20,color="#253846",bold=False):d.text((x,y),txt,font=ImageFont.truetype(B if bold else F,sz),fill=color)
def box(a,c,r=13):d.rounded_rectangle(a,radius=r,fill=c)
labels={"breakfast":"朝食","school_pickup":"迎え","shopping":"買い物","laundry":"洗濯","dinner":"夕食","support_visit":"支援訪問"}
pal={"A":"#397bb1","B":"#27917b","S":"#ca8b42","-":"#ca6c6c"}
t(40,26,"LIVS｜家庭内の分担と再相談",39,bold=True);t(40,82,"人工の6行為・3候補。実際に最適化した提案例（本人の合意前、ゲーム画面ではない）",21,"#516b7b")
for i,(a,n) in enumerate([("A","リヴA"),("B","リヴB"),("S","外部支援"),("-","未充足")]):
 x=40+210*i;box((x,116,x+28,144),pal[a],7);t(x+39,117,n,19)
items=[("normal","通常の分担"),("A_ill","Aの体調低下"),("A_ill_support","支援に合意・予算あり"),("A_ill_no_consent","支援への合意なし"),("B_declines_dinner","Bが夕食を辞退"),("midday_change","途中で予定変更")]
for k,(name,heading) in enumerate(items):
 x=40+(k%3)*470;y=164+(k//3)*327
 box((x,y,x+450,y+308),"#ffffff",18)
 t(x+18,y+12,heading,24,bold=True)
 sub=S[name];t(x+18,y+49,"負荷 A:"+sub["A_work"]+"  B:"+sub["B_work"]+"  支援:"+sub["S_work"],17,"#536f7a")
 t(x+18,y+81,"未充足 "+sub["unmet"]+"件  ｜  支出 "+sub["spent"]+" U",17,"#946033" if int(sub["unmet"]) else "#247f70")
 rows=[r for r in R if r["scenario"]==name]
 for i,r in enumerate(rows):
  yy=y+115+i*28; t(x+18,yy,labels[r["task"]],16)
  actor=r["actor"];box((x+145,yy,x+280,yy+25),pal[actor],6)
  t(x+156,yy+1,"未充足" if actor=="-" else "担当 "+actor,15,"#ffffff",True)
  t(x+300,yy+1,"予定枠 "+r["slot"] if actor!="-" else "要相談",15,"#536f7a")
t(42,826,"負荷・予定枠・架空Uは試験用。完了済みの行為を変更せず、全員が同意するまで提案を確定しない。",17,"#536f7a")
im.save("allocation-ui.png",optimize=True)
