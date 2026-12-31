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
txt(40,30,'LIVS  /  WORLD HISTORY R03',24,'#64debf',True);txt(40,76,'177か国の歴史・制度・文化',42,b=True);txt(40,137,'C3大陸の個別案45か国を追加',28,'#a5bbd1')
box((35,195,1045,460));txt(60,220,'個別の歴史草案',32,b=True)
txt(60,285,'79',58,'#8bb9e9',True);txt(251,305,'＋',37,'#a5bbd1');txt(353,285,'45',58,'#64debf',True);txt(554,305,'＝',37,'#a5bbd1');txt(650,285,'124 / 177',53,'#64debf',True)
txt(60,365,'前回まで',27,'#8bb9e9');txt(353,365,'今回追加',27,'#64debf');txt(655,365,'残り53か国',27,'#f2c273')
box((35,486,1045,1053));txt(60,508,'地域別の詳細化状況（島嶼を含む）',32,b=True)
for i,key in enumerate(['C1','C2','C3','C4','C5','C6','未確定']):
 c=cnt[key];a=c['R01_individual']+c['R02_individual'];b=c['R03_individual'];u=c['R01_survey_only'];tot=a+b+u;y=574+i*62
 txt(60,y,key,27,b=True);x=245
 for n,col in [(a,'#8bb9e9'),(b,'#64debf'),(u,'#ac785b')]:
  if n:d.rectangle((x,y+7,x+n*10,y+33),fill=col);x+=n*10
 txt(840,y,f'{a+b}/{tot}',26,'#64debf' if a+b==tot and tot else '#ecf4fc',True)
txt(60,1012,'青：前回まで　緑：今回追加　茶：調査入口のみ',24,'#a5bbd1')
box((35,1083,1045,1355));txt(60,1105,'同じ国でも、歴史と制度を別々に記録',30,b=True)
txt(60,1164,'135件の新規歴史草案 ＋ 45の行事・言語名候補',28)
txt(60,1216,'467件の年区間を365日制に換算',28)
txt(60,1268,'国の名称・地理・既存政体は変更なし。確定史は別。',25,'#f2c273',True)
txt(45,1374,'草案の進み具合。国やゲームの正式採用・実装率ではない。',23,'#a5bbd1')
im.save(P/'LIVS-history-progress.png')
im=Image.new('RGB',(1080,1515),'#0d1926');d=ImageDraw.Draw(im)
txt(40,30,'LIVS  /  COUNTRY HISTORY  C3',24,'#64debf',True);txt(40,76,'生活・芸術・教育につながる歴史',39,b=True);txt(40,135,'同じ大陸でも社会制度と文化は別々に設計',27,'#a5bbd1')
cards=[('P019  セレトゥ','大統領制・中央集権型','1291年  雲上の畑守り','2034年  マタレ利用権選挙規程','2291年  高地営農支援案','8月23日  雲上のかご展','高地農具・収納・暮らしの地形模型'),('P040  マンデラル','半大統領制・中央集権型','1023年  響く工房の通り','1916年  シラコ二役統治規程','2260年  制作物と設備契約案','5月27日  工房音の展示日','オリジナル楽器・生活道具の設計'),('P129  アビセラ','大統領制・地方自治・分権型','503年  高地の交換学級','1968年  アダリヤ地方代表憲章','2287年  巡回教育と農業交流制度','5月26日  高地学級の作品市','学生・農家の制作・職業学習')]
for i,(name,sys,a,b,c,f,exp) in enumerate(cards):
 y=191+i*426;box((35,y,1045,y+399))
 txt(62,y+14,name,36,'#64debf',True);txt(62,y+64,sys,26,'#a5bbd1')
 d.line((78,y+121,78,y+252),fill='#7baac3',width=4)
 for j,s in enumerate([a,b,c]):
  k=y+116+j*59;d.ellipse((69,k+9,87,k+27), fill='#64debf');txt(108,k,s,28)
 txt(62,y+298,f,31,'#f2c273',True);txt(62,y+350,exp,26)
txt(44,1477,'年・行事・施設は提案値。現実国の歴史の移植ではない。',23,'#a5bbd1')
im.save(P/'LIVS-C3-country-histories.png')
