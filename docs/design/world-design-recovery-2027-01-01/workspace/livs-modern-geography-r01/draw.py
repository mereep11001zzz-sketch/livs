import numpy as np,csv,json,math,colorsys,collections as C
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent;b=p.parent;base=p/'terrain-base'
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
h=np.fromfile(base/'Hstrict-z.bin','<i2').reshape(1500,3000);L=np.fromfile(base/'D-land.bin','u1').reshape(1500,3000)>0;S=np.fromfile(base/'D-sea.bin','u1').reshape(1500,3000)>0
w=np.load(b/'livs-history-society-r05/geo-source/territory.npz');a=w['territorial_index_candidate'];old=np.load(b/'livs-ancient-regions-r01/geo-source/elevation-candidate.npz');ol=old['landmask'];H,W=L.shape;lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#1b3146',heavy=False):d.text((x,y),s,font=ImageFont.truetype(bold if heavy else font,n,index=0),fill=c)
def panel(d,x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=20,fill='white')
sea=(192,219,239)
def terrain_rgb(h,L,S):
 rgb=np.zeros(h.shape+(3,),np.uint8);rgb[:]=sea;rgb[~(L|S)]=[120,175,207];v=np.clip(h.astype(float)/3800,0,1)
 for k,(lo,hi) in enumerate(zip([217,226,203],[131,116,111])):rgb[:,:,k][L]=np.round(lo+(hi-lo)*v[L]).astype(np.uint8)
 return rgb
rgb=terrain_rgb(h,L,S);rgb[L&~ol]=[218,146,80]
# actual approved candidate world physical geometry overlay, equirectangular only for display
MW,MH=1660,830;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
m=Image.fromarray(rgb[np.ix_(iy,ix)]);im=Image.new('RGB',(1770,1220),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,48,24,'LIVS 現代地形の復元と海上交流候補',45,heavy=True);t(d,49,88,'Hstrictの標高・陸海・流域を9配列完全照合。現在の177国境界は固定。',28,'#52677b')
im.paste(m,(55,160))
def pos(i):
 y,x=divmod(int(i),W);return (55+(lon[x]+180)/360*MW,160+(90-lat[y])/180*MH)
paths=C.defaultdict(list)
for x in tab(p/'sea-paths.tsv'):
 if x['profile']=='open_ocean':paths[x['id']].append(int(x['cell_id']))
for k,ps in paths.items():
 if not (k.startswith('EX') or k.startswith('BR')):continue
 pts=[pos(v) for v in ps]
 for u,v in zip(pts,pts[1:]):
  if abs(u[0]-v[0])<100:d.line([u,v],fill='#1e628c',width=3)
 for v in [ps[0],ps[-1]]:
  x,y=pos(v);d.ellipse((x-4,y-4,x+4,y+4),fill='white',outline='#123d58',width=2)
 mid=ps[len(ps)//2];x,y=pos(mid);t(d,x+7,y-28,k,21,'#1e4c6c',True)
for k,ps in paths.items():
 if not k.startswith('ISL'):continue
 pts=[pos(v) for v in ps]
 for u,v in zip(pts,pts[1:]):
  if abs(u[0]-v[0])<100:d.line([u,v],fill='#b46386',width=1)
# 5 country new geography orange note
t(d,57,1014,'橙：W60から増えた陸31,792セル',26,'#b76a31',True);t(d,620,1014,'青：文明圏間5区間の海路候補',26,'#1e628c',True);t(d,1210,1014,'紫：島間の海路案',26,'#b46386',True)
t(d,55,1065,'177国の地形集計一致　・　17文明圏中12で旧流出口IDと異なる　・　実際の水量・港・航路は未確定',25,'#52677b')
panel(d,45,1114,1680,73);t(d,65,1132,'85海路候補：80経路形状あり、5は同じ水セルのため解像度不足。16の島間区間は岸候補不足。',26,heavy=True)
im.save(p/'LIVS-current-geography-sea-routes.png')
# Regional five country map. Display actual W108 region and sites/sea links.
names={175:'サーヴェル',176:'ラデーヴァ',177:'タルミール',178:'カディーム',179:'テルマリス'}
colors={175:(63,153,122),176:(229,159,76),177:(117,147,203),178:(192,107,150),179:(141,132,196)}
ids=np.flatnonzero(np.isin(a,list(names)).ravel());ys,xs=np.divmod(ids,W);y0,y1=max(0,int(ys.min())-10),min(H,int(ys.max())+11);x0,x1=max(0,int(xs.min())-15),min(W,int(xs.max())+16)
reg=terrain_rgb(h[y0:y1,x0:x1],L[y0:y1,x0:x1],S[y0:y1,x0:x1]);ar=a[y0:y1,x0:x1]
for k,c in colors.items():reg[ar==k]=c
im=Image.new('RGB',(1720,1180),'#f3f6fa');d=ImageDraw.Draw(im);t(d,45,22,'5国の生活拠点・沿岸・国内接続候補',45,heavy=True);t(d,48,84,'W108候補地図の国域を変更せず、Hstrict標高と集水診断を使う。',28,'#52677b')
panel(d,43,146,1000,830);img=Image.fromarray(reg);scale=min(950/img.width,780/img.height);img=img.resize((int(img.width*scale),int(img.height*scale)),Image.Resampling.NEAREST)
X,Y=67+(950-img.width)//2,174+(780-img.height)//2;im.paste(img,(X,Y))
def point(i):y,x=divmod(int(i),W);return (X+(x-x0+.5)*scale,Y+(y-y0+.5)*scale)
for k,ps in paths.items():
 if not k.startswith('NEWSEA'):continue
 d.line([point(v) for v in ps],fill='white',width=6);d.line([point(v) for v in ps],fill='#145f96',width=3)
dom=C.defaultdict(list)
for q in tab(p/'domestic-5-country-paths.tsv'):
 if q['profile']=='own_grade6':dom[q['id']].append(int(q['cell_id']))
for k,ps in dom.items():
 d.line([point(v) for v in ps],fill='#533922',width=3)
sites=tab(p/'five-country-sites.tsv')
for x in sites:
 px,py=point(x['cell_id']);role=x['role'];co={'government_seat_candidate':'#15283c','regional_water_market_candidate':'#177b73','coast_interface_candidate':'#145f96'}[role]
 if role=='government_seat_candidate':
  d.rectangle((px-5,py-5,px+5,py+5),fill=co,outline='white',width=2)
 elif role=='coast_interface_candidate':d.polygon([(px,py-7),(px-7,py+6),(px+7,py+6)],fill=co,outline='white')
 else:d.ellipse((px-5,py-5,px+5,py+5),fill=co,outline='white',width=2)
# side list precise site data; no crowded country labels
panel(d,1065,146,610,830);t(d,1090,163,'国ごとの候補',32,heavy=True)
screens=tab(p/'five-country-screens.tsv')
for n,x in enumerate(screens):
 y=226+n*144;k=175+n;c=colors[k];d.rounded_rectangle((1090,y+7,1120,y+40),radius=4,fill=c)
 t(d,1131,y,x['name']+' / '+x['government_seat_name'],29,heavy=True)
 cap=next(q for q in sites if q['country_id']==x['country_id'] and q['role']=='government_seat_candidate')
 t(d,1090,y+47,f'国域 {int(x["land_cells"]):,}セル・候補中心 標高{cap["height_m"]}m',22)
 coast=x['low_coast_screen_cells']
 note=f'沿岸候補 {coast}セル' if int(coast) else '自国の開海接触なし'
 if x['country_id']=='P146':note+='・集水100セル以上 0地点'
 t(d,1090,y+85,note,22,'#52677b')
t(d,50,1003,'■ 中心候補',26,'#15283c',True);t(d,285,1003,'● 水利・市場候補',26,'#177b73',True);t(d,650,1003,'▲ 沿岸接点候補',26,'#145f96',True);t(d,1040,1003,'青線：海路候補',26,'#145f96',True)
t(d,50,1051,'9国内接続案を自国セルだけで再検査。内陸国テルマリスにも自国内代替経路を確保（候補）。',26)
t(d,50,1096,'都市・港・道路・給水の実容量は未確定。標準世界の397拠点や国境は更新していない。',25,'#52677b')
im.save(p/'LIVS-five-countries-modern-sites.png')
