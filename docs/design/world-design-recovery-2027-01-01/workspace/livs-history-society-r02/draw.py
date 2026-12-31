from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,collections
P=Path(__file__).resolve().parent
rows=list(csv.DictReader((P/'all-177-index.tsv').open(),delimiter='\t'))
cnt=collections.defaultdict(collections.Counter)
for r in rows:cnt[r['continent'].replace('島嶼','')][r['current_history_status']]+=1
assert sum(sum(c.values()) for c in cnt.values())==177
im=Image.new('RGB',(1080,1410),'#0d1926');d=ImageDraw.Draw(im)
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
def txt(x,y,s,sz=27,color='#eaf3ff',b=False):d.text((x,y),s,font=font(sz,b),fill=color)
def box(xy,c='#192b3b'):d.rounded_rectangle(xy,18,fill=c)
txt(40,30,'LIVS  /  WORLD HISTORY R02',24,'#64debf',True);txt(40,76,'177か国の歴史・制度・文化',42,b=True);txt(40,137,'C2大陸の個別案42か国を追加',28,'#a5bbd1')
box((35,195,1045,460));txt(60,220,'個別の歴史草案',32,b=True)
txt(60,285,'37',58,'#8bb9e9',True);txt(251,305,'＋',37,'#a5bbd1');txt(353,285,'42',58,'#64debf',True);txt(554,305,'＝',37,'#a5bbd1');txt(655,285,'79 / 177',58,'#64debf',True)
txt(60,365,'旧案',27,'#8bb9e9');txt(353,365,'今回追加',27,'#64debf');txt(655,365,'残り98か国',27,'#f2c273')
box((35,486,1045,1053));txt(60,508,'地域別の詳細化状況（島嶼を含む）',32,b=True)
for i,key in enumerate(['C1','C2','C3','C4','C5','C6','未確定']):
 c=cnt[key];a=c['R01_individual'];b=c['R02_individual'];u=c['R01_survey_only'];tot=a+b+u;y=574+i*62
 txt(60,y,key,27,b=True);x=245
 for n,col in [(a,'#8bb9e9'),(b,'#64debf'),(u,'#ac785b')]:
  if n:d.rectangle((x,y+7,x+n*10,y+33),fill=col);x+=n*10
 txt(840,y,f'{a+b}/{tot}',26,'#64debf' if a+b==tot and tot else '#ecf4fc',True)
txt(60,1012,'青：旧個別案　緑：今回追加　茶：調査入口のみ',24,'#a5bbd1')
box((35,1083,1045,1355));txt(60,1105,'同じ国でも、歴史と制度を別々に記録',30,b=True)
txt(60,1164,'126件の新規歴史草案 ＋ 42の行事・言語名候補',28)
txt(60,1216,'332件の年区間を365日制に換算',28)
txt(60,1268,'国の名称・地理・既存政体は変更なし。確定史は別。',25,'#f2c273',True)
txt(45,1374,'草案の進み具合。国やゲームの正式採用・実装率ではない。',23,'#a5bbd1')
im.save(P/'LIVS-history-progress.png')
# A second illustration of individual differences, not a map or actual location rendering.
im=Image.new('RGB',(1080,1515),'#0d1926');d=ImageDraw.Draw(im)
txt(40,30,'LIVS  /  COUNTRY HISTORY',24,'#64debf',True);txt(40,76,'国によって異なる暮らしの歴史',41,b=True);txt(40,135,'環暦の年・制度・文化をつなぐ3例（草案）',27,'#a5bbd1')
cards=[('P032  ルミエル','立憲君主・議会制','618年  三つの秤の市','1884年  ヴァルドール統一憲章','2251年  公開検査規程案','5月18日  秤と菓子の市','食材計量・焼き菓子・商工資料館'),('P083  アラヴェク','大統領制・共同自治型','1308年  高地の荷当番','2079年  ヴァルナク共同自治協約','2290年  山間供給協定案','8月22日  荷継ぎの工房日','物資の受領・修理・交通計画'),('P102  ネーデルヴァ','議会共和制・共同自治型','1094年  水境の共同台帳','1902年  デルタダム共同維持議会','2270年  排水維持の公開契約案','5月11日  水境の展示日','排水設備模型・土地記録・修理')]
for i,(name,sys,a,b,c,f,exp) in enumerate(cards):
 y=191+i*426;box((35,y,1045,y+399))
 txt(62,y+14,name,36,'#64debf',True);txt(62,y+64,sys,26,'#a5bbd1')
 d.line((78,y+121,78,y+252),fill='#7baac3',width=4)
 for j,s in enumerate([a,b,c]):
  k=y+116+j*59;d.ellipse((69,k+9,87,k+27), fill='#64debf');txt(108,k,s,28)
 txt(62,y+298,f,31,'#f2c273',True);txt(62,y+350,exp,26)
txt(44,1477,'年・行事・施設は提案値。現実国の歴史の移植ではない。',23,'#a5bbd1')
im.save(P/'LIVS-C2-country-histories.png')
