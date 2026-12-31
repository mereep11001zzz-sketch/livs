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
txt(40,30,'LIVS  /  WORLD HISTORY R04',24,'#64debf',True);txt(40,76,'177か国の歴史・制度・文化',42,b=True);txt(40,137,'C1・C4・C5の個別案28か国を追加',28,'#a5bbd1')
box((35,195,1045,460));txt(60,220,'個別の歴史草案',32,b=True)
txt(60,285,'124',58,'#8bb9e9',True);txt(251,305,'＋',37,'#a5bbd1');txt(353,285,'28',58,'#64debf',True);txt(554,305,'＝',37,'#a5bbd1');txt(650,285,'152 / 177',53,'#64debf',True)
txt(60,365,'前回まで',27,'#8bb9e9');txt(353,365,'今回追加',27,'#64debf');txt(655,365,'残り25か国',27,'#f2c273')
box((35,486,1045,1053));txt(60,508,'地域別の詳細化状況（島嶼を含む）',32,b=True)
for i,key in enumerate(['C1','C2','C3','C4','C5','C6','未確定']):
 c=cnt[key];a=c['R01_individual']+c['R02_individual']+c['R03_individual'];b=c['R04_individual'];u=c['R01_survey_only'];tot=a+b+u;y=574+i*62
 txt(60,y,key,27,b=True);x=245
 for n,col in [(a,'#8bb9e9'),(b,'#64debf'),(u,'#ac785b')]:
  if n:d.rectangle((x,y+7,x+n*10,y+33),fill=col);x+=n*10
 txt(840,y,f'{a+b}/{tot}',26,'#64debf' if a+b==tot and tot else '#ecf4fc',True)
txt(60,1012,'青：前回まで　緑：今回追加　茶：調査入口のみ',24,'#a5bbd1')
box((35,1083,1045,1355));txt(60,1105,'同じ国でも、歴史と制度を別々に記録',30,b=True)
txt(60,1164,'84件の新規歴史草案 ＋ 28の行事・言語名候補',28)
txt(60,1216,'551件の年区間を365日制に換算',28)
txt(60,1268,'国の名称・地理・既存政体は変更なし。確定史は別。',25,'#f2c273',True)
txt(45,1374,'草案の進み具合。国やゲームの正式採用・実装率ではない。',23,'#a5bbd1')
im.save(P/'LIVS-history-progress.png')
im=Image.new('RGB',(1080,1515),'#0d1926');d=ImageDraw.Draw(im)
txt(40,30,'LIVS  /  COUNTRY HISTORY  C1・C4・C5',24,'#64debf',True);txt(40,76,'産業・文化・技術に歴史を与える',39,b=True);txt(40,135,'世界の条件に応じた個別設計（草案）',27,'#a5bbd1')
cards=[('C1 P080  キルタル','高地・行政選任・地方分権','1662年 峰外の共同受領所','2147年 トルケシュ地方専門選任規程','2298年 高地居住と供給保全計画','8月21日 峰外の道具発表会','標高中央値3827m。居住・供給の検証を優先。'),('C4 P027  エルミラ','評議会制・地方分権','1224年 路地の見本会','2042年 サン・ベリオ地区評議協約','2289年 共同制作学習場の利用案','6月15日 路地の絵本と工芸会','子供の絵本・玩具・家具、共同制作体験。'),('C5 P006  コルディア','半大統領制・地方分権','534年 崖浜の建て方交換会','1909年 バルデロ地区建築憲章','2284年 共同景観計画制度案','8月2日から7日 崖浜の建築週間','山地と沿岸の建築模型・広場・工房の共同制作。')]
for i,(name,sys,a,b,c,f,exp) in enumerate(cards):
 y=191+i*426;box((35,y,1045,y+399))
 txt(62,y+14,name,36,'#64debf',True);txt(62,y+64,sys,26,'#a5bbd1')
 d.line((78,y+121,78,y+252),fill='#7baac3',width=4)
 for j,s in enumerate([a,b,c]):
  k=y+116+j*59;d.ellipse((69,k+9,87,k+27), fill='#64debf');txt(108,k,s,28)
 txt(62,y+298,f,31,'#f2c273',True);txt(62,y+350,exp,26)
txt(44,1477,'年・行事・施設は候補。地理や既存制度を変更しない。',23,'#a5bbd1')
im.save(P/'LIVS-C1-C4-C5-country-histories.png')
