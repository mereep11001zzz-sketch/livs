from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,json,math,collections as C
from pathlib import Path
p=Path(__file__).parent;b=p.parent
def tab(x):return list(csv.DictReader((p/x).open(),delimiter='\t'))
r=tab('177-integrated-coverage.tsv');locs=tab('133-local-history-drafts.tsv');regions=tab('259-region-index.tsv')
geo=list(csv.DictReader((b/'livs-history-society-r05/geo-177-crosswalk.tsv').open(),delimiter='\t'))
territ=np.load(b/'livs-history-society-r05/geo-source/territory.npz')['territorial_index_candidate'];a=np.load(b/'livs-modern-geography-r01/Hstrict-exact-geography.npz');land=a['land'].astype(bool);sea=a['sea'].astype(bool);H,W=land.shape
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#152d40',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else f,n),fill=c)
def panel(d,box):d.rounded_rectangle(box,20,fill='white')
def pos(i):
 y,x=divmod(int(i),W);return (55+(x+.5)/W*1680,160+(90-math.degrees(math.asin(1-2*(y+.5)/H)))/180*840)
colors={'primary_or_anchor_candidate':(71,132,161),'basin_overlap_only':(115,175,148),'no_current_geographic_overlap':(222,169,100)}
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[194,220,235];rgb[land]=[221,225,219];rgb[~(land|sea)]=[149,190,216]
by={x['country_id']:x for x in r}
for x in geo:rgb[territ==int(x['stable_grid_index'])]=colors[by[x['country_id']]['category']]
MW,MH=1680,840;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
im=Image.new('RGB',(1790,1240),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,48,24,'LIVS　177国・生活圏の統合監査',46,bold=True);t(d,48,91,'色＝追加前の接続状態、点＝133の補完生活史の現代参照点。国境は変更しない。',28,'#536679')
im.paste(Image.fromarray(rgb[np.ix_(iy,ix)]),(55,160))
for x in locs:
 px,py=pos(x['site_cell']); col='#28485a' if x['T6']=='True' else '#be452e'; rad=4 if x['T6']=='True' else 8
 d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=col,outline='white',width=1 if rad==4 else 2)
t(d,56,1016,'■ 44国：接続案／文明圏地点あり',26,'#4784a1',True);t(d,670,1016,'■ 63国：流域重なりのみ',26,'#45846f',True);t(d,1200,1016,'■ 70国：重なりなし',26,'#b47b33',True)
panel(d,(45,1075,1740,1205))
t(d,68,1090,'補完後：177国すべてに個別の生活史・前身政体接続候補',33,bold=True)
t(d,70,1145,'● 黒：119件でT6地形条件　● 赤：14件は粗地形・水源条件未確定　（歴史居住・港は未確定）',26,'#52677b')
im.save(p/'LIVS-177-life-history-coverage.png')
im=Image.new('RGB',(1660,1050),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,45,24,'地域史の不足を補完した結果',45,bold=True);t(d,48,91,'大流域の有無だけで、国家にも歴史にも優先順位を付けない。',27,'#536679')
panel(d,(45,150,1615,400));t(d,70,168,'補完前：17文明圏＋109生活圏',33,bold=True)
x=70;y=243;w=1500
for n,col in [(44,'#4784a1'),(63,'#73af94'),(70,'#dea964')]:
 ww=w*n/177;d.rectangle((int(x),y,int(x+ww),y+72),fill=col);t(d,int(x)+12,y+13,f'{n}国',34,'white' if n==44 else '#173344',True);x+=ww
t(d,72,334,'既存接続44　＋　流域のみ63　＋　重なりなし70　＝　177',27,'#365272',True)
panel(d,(45,425,1615,700));t(d,70,445,'補完後：133の固有生活史を追加',33,bold=True)
x=70;y=523
for n,col in [(163,'#176c94'),(14,'#be6548')]:
 ww=w*n/177;d.rectangle((int(x),y,int(x+ww),y+72),fill=col);t(d,int(x)+9,y+14,f'{n}国',32,'white',True);x+=ww
t(d,72,615,'全177国に設計案。163国はT6地点候補あり、14国は生活史はあるが地点未確定。',27,'#365272',True)
panel(d,(45,725,1615,1000));t(d,70,744,'14国は無理に居住可能と判定しない',32,bold=True)
t(d,72,811,'12国　海岸側の仮参照点のみ。水源・日常の生業と居住可能性は未確定。',28,'#9f513b',True)
t(d,72,867,'2国　ドゥラン（597m）・キルタル（3745m）。より細かい地形照合が必要。',28,'#9f513b',True)
t(d,72,938,'259記録／256地点／190流域。歴史領域、現代国、集落は増殖させない。',26,'#52677b')
im.save(p/'LIVS-life-history-integration-audit.png')
