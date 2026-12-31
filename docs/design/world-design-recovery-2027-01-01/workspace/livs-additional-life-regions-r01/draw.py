from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,json,math,collections as C
from pathlib import Path
p=Path(__file__).parent;b=p.parent
r=list(csv.DictReader((p/'109-life-region-drafts.tsv').open(),delimiter='\t'))
a=json.loads((p/'audit.json').read_text())
g=np.load(b/'livs-modern-geography-r01/Hstrict-exact-geography.npz');l=g['land'].astype(bool);s=g['sea'].astype(bool);h=g['z'];out=g['out'];H,W=l.shape
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#152d40',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else f,n),fill=c)
def panel(d,box):d.rounded_rectangle(box,20,fill='white')
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[185,213,234];rgb[~(l|s)]=[149,190,216]
v=np.clip(h/4000,0,1);colors=np.array([230,228,202])[None,None,:]+v[:,:,None]*(np.array([133,122,113])-np.array([230,228,202]))[None,None,:]
rgb[l]=colors[l].astype(np.uint8)
covered=np.isin(out,[int(x['current_outlet']) for x in r])&l
rgb[covered]=[157,190,157]
MW,MH=1680,840;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
im=Image.new('RGB',(1780,1270),'#f3f6fa');d=ImageDraw.Draw(im);t(d,48,24,'LIVS　109の歴史生活圏候補',46,bold=True);t(d,48,91,'旧109流域を現代地形 Hstrict で再照合。地図の候補位置と生活文化案を分離。',27,'#546679')
im.paste(Image.fromarray(rgb[np.ix_(iy,ix)]),(50,160))
def pos(x):return (50+(float(x['site_lon'])+180)/360*MW,160+(90-float(x['site_lat']))/180*MH)
# One marker per physical site. Retained / moved, duplicate hollow plus.
clusters=C.defaultdict(list)
for x in r:clusters[x['current_site']].append(x)
for cl in clusters.values():
 x=cl[0];px,py=pos(x);col='#0d6899' if x['site_rule']=='retains_old_coordinate' else '#d06a35'
 rad=6 if len(cl)==1 else 10
 d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=col,outline='white',width=2)
 if len(cl)>1:d.ellipse((px-3,py-3,px+3,py+3),fill='white')
# 17 previous region candidates shown as pale diamond; avoid overlapping labels
cv=list(csv.DictReader((b/'livs-modern-geography-r01/life-site-revisit-proposals.tsv').open(),delimiter='\t'))
for x in cv:
 if x['scope']!='existing_civilization_anchor':continue
 y,xx=divmod(int(x['proposal_cell']),W);lat=math.degrees(math.asin(1-2*(y+.5)/H));lon=(xx+.5)*360/W-180
 px,py=pos({'site_lat':lat,'site_lon':lon});d.polygon([(px,py-7),(px-7,py),(px,py+7),(px+7,py)],fill='#705491',outline='white',width=1)
t(d,54,1017,'● 旧位置維持 82件',28,'#0d6899',True);t(d,430,1017,'● 代替地 27件',28,'#d06a35',True);t(d,755,1017,'◆ 既存17文明圏',28,'#705491',True);t(d,1150,1017,'緑：現代102流域（非国境）',28,'#4d7655',True)
panel(d,(49,1080,1730,1238));t(d,73,1095,'109の生活圏記録 → 106の候補地点 → 102の現代流域',37,bold=True);t(d,74,1153,'3組は同じ候補地、5組は同じ現代流域。集落や国家を増殖させず旧記録の区別を保存。',28,'#536679')
im.save(p/'LIVS-109-life-regions-map.png')
# An explanatory figure: two real shared-current-basin cases and 177 coverage
im=Image.new('RGB',(1660,1180),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,48,25,'生活圏から前身政体へ：何を接続する？',45,bold=True)
t(d,50,90,'国境や国家の祖先を直接決めず、慣習・記録・共同制度の伝承候補を設計。',26,'#546679')
def box(x,y,w,hh,title,sub,col):
 d.rounded_rectangle((x,y,x+w,y+hh),16,fill=col);t(d,x+17,y+12,title,29,bold=True);t(d,x+17,y+59,sub,23,'#34536a')
panel(d,(45,150,1615,440));t(d,70,163,'例 1　アラメ水峠圏 ＋ アラケ石庭圏',32,bold=True)
box(75,226,435,140,'旧流域 2件','水場・峠市／石工の伝承','#e9edf4')
box(610,226,435,140,'現代候補 1地点','標高657m・同じ座標','#e3efd9')
box(1145,226,435,140,'前身政体候補','広域工房設計州盟（1504年案）','#dceaf4')
for x in [525,1060]:t(d,x,267,'→',42,'#33546f',True)
t(d,75,382,'国土も集落数も増やさない。二つの伝承を一つの候補地に関連付ける。',26,'#52677b')
panel(d,(45,466,1615,735));t(d,70,480,'例 2　ヴァリオ森背圏 ＋ ネルカ大河口圏',32,bold=True)
box(75,544,435,140,'異なる生活拠点','224mの森背／34mの河口側','#e9edf4')
box(610,544,435,140,'同一の現代流域','296,073 km²・CV05も関連','#e3efd9')
box(1145,544,435,140,'前身政体候補','北森・草原通行同盟（1436年案）','#dceaf4')
for x in [525,1060]:t(d,x,584,'→',42,'#33546f',True)
panel(d,(45,760,1615,1134));t(d,70,774,'177国に対する追加109生活圏の接続範囲',33,bold=True)
x=75;y=849;w=1510
for n,col in [(39,'#176c94'),(54,'#7fb6a3'),(84,'#b9c3ce')]:
 ww=w*n/177;d.rectangle((int(x),y,int(x+ww),y+66),fill=col);t(d,int(x)+14,y+10,str(n)+'国',31,'white' if n==39 else '#173344',True);x+=ww
t(d,76,934,'■ 39国：伝承・制度の接続案あり',27,'#176c94',True)
t(d,76,980,'■ 54国：流域重なりのみ（直接接続案なし）',27,'#45846f',True)
t(d,76,1026,'■ 84国：今回の109流域と重ならない（既存国史は維持）',27,'#6d7b8a',True)
t(d,75,1080,'327段階候補・109伝承仮説。史料・現実の流量・正式な歴史領域は未確認。',25,'#52677b')
im.save(p/'LIVS-109-connections.png')
