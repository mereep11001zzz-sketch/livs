from PIL import Image,ImageDraw,ImageFont
import csv
W,H=1440,960
im=Image.new("RGB",(W,H),"#e5ebf0"); d=ImageDraw.Draw(im)
regular="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"; bold="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def t(x,y,s,size=22,c="#293745",b=False):d.text((x,y),s,font=ImageFont.truetype(bold if b else regular,size),fill=c)
def box(a,fill="#ffffff",outline=None,r=18):d.rounded_rectangle(a,radius=r,fill=fill,outline=outline,width=2 if outline else 1)
def line(x,y,w):d.line((x,y,x+w,y),fill="#d6dfe6",width=2)
def screen(x,title,sub):
 box((x,142,x+438,870),"#f8fafc","#c1cdd6",24);box((x+12,154,x+426,225),"#213342",None,16)
 t(x+29,167,title,26,"#ffffff",True);t(x+29,199,sub,14,"#b5c9d6")
 return x+28
t(36,24,"LIVS｜個人資産・共同家計・支払い",38,"#243747",True)
t(38,82,"HL-F101　実際のSQLite人工試験を元にしたUI設計例。架空データ・未採用画面",22,"#546878")
a=screen(34,"家計","本人 A ｜ 家庭 W-01")
b=screen(501,"共同家計の合意","方式・負担・権限を別々に記録")
c=screen(968,"支払い記録","同じ取引を二重に処理しない")
def card(x,y,label,value,note,color="#0c7664"):
 box((x,y,x+382,y+108),"#ffffff","#d9e4e9")
 t(x+16,y+9,label,20,"#526774");t(x+16,y+34,value,31,color,True);t(x+16,y+77,note,15,"#6e7e88")
card(a,244,"個人の財布 A","1,150 U","本人の所有・本人の支払い")
card(a,364,"共同家計","140 U","現在：分離の協議中・支払停止","#b77a32")
card(a,484,"今月の記録（例）","+450 U","勤務の報酬 ／ 取引記録")
box((a,608,a+382,723),"#eef4f7"); t(a+14,620,"本人が見られる情報",20,b=True);t(a+14,652,"他者の個人残高は非表示",18);t(a+14,682,"共同分のみ合意・権限で確認",18)
box((a,748,a+382,830),"#284c60");t(a+16,767,"記録・合意を確認する",24,"#fff",True)
box((b,244,b+382,347),"#eaf4f1","#adcac0");t(b+14,255,"合意の設定例 v1",24,"#196e61",True);t(b+14,296,"本人A：上限 200 U　✓ 同意",17);t(b+14,321,"本人B：上限 120 U　✓ 同意",17)
t(b,374,"方式・負担割合は別に選択",20,b=True)
for i,(lab,desc) in enumerate([("負担","本人たちで相談・入力"),("支払い権限","誰が何を支払えるか"),("変更","双方の同意後に反映")]):
 y=414+i*81;box((b,y,b+382,y+70),"#fff","#d9e4e9");t(b+12,y+7,lab,18,b=True);t(b+12,y+34,desc,17,"#58717c")
box((b,667,b+382,829),"#fff4de","#e7c18b");t(b+14,681,"最新状態 v2：協議中",23,"#92611d",True)
t(b+14,720,"別居等で共同分のみ停止する検査例",15);t(b+14,752,"個人資産を勝手に移さない",18);t(b+14,782,"分配・再開条件は制度章で設計",16)
for i,(lab,amount,desc,color) in enumerate([("共同への拠出","＋300 U","Aの財布 → 共同","#196e61"),("共同の食費","−160 U","合意あり・支払い完了","#196e61"),("共同支出の競合","−200 U","一方だけ成功。140 U 残る","#196e61"),("権限・残高不足","拒否","失敗理由を本人に表示","#b35c53"),("途中で停止した支払い","取消","再開しても二重記録なし","#b77a32")]):
 y=244+i*103;box((c,y,c+382,y+94),"#fff","#d9e4e9");t(c+12,y+8,lab,19,b=True);t(c+12,y+34,amount,23,color,True);t(c+12,y+66,desc,14,"#536b77")
t(c,772,"※拒否した取引は残高に反映しない",15,"#596c78")
t(38,899,"U＝試験専用の架空単位。価格・負担・権限・別居時の処理はゲームの採用値ではない。",18,"#596c78")
im.save("household-ui.png",optimize=True)
