import numpy as np,csv,json,math,colorsys
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
z=np.load(p/'geo-source/elevation-candidate.npz');h=z['height_m'];land=z['landmask'];ocean=z['oceanmask'];r=np.load(p/'routed/watershed-candidate.npz');out=r['outlet_id'];acc=r['accum_cells'];m=np.load(p/'life-screen-map.npz');common=m['common'];polar=m['polar'];now=np.load(b/'livs-history-society-r05/geo-source/territory.npz')['physical_land_candidate'];H,W=h.shape
regions=tab(p/'civilization-17-basin-audit.tsv');major=tab(p/'large-catchment-candidates.tsv');routes=tab(p/'route-paths.tsv');alt=tab(p/'CV17-alternative-catchment.tsv')[0]
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=26,c='#1c3143',b=False):d.text((x,y),s,font=ImageFont.truetype(bold if b else font,n,index=0),fill=c)
def panel(d,x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
sea=(198,222,239);rgb=np.zeros((H,W,3),np.uint8);rgb[:]=sea;rgb[~(land|ocean)]=[125,181,203]
# terrain gradient elevation muted (source W60)
zv=np.clip(h.astype(float)/3200,0,1)
for k,(low,hi) in enumerate(zip([218,226,205],[151,138,126])):rgb[:,:,k][land]=np.round(low+(hi-low)*zv[land]).astype(np.uint8)
rgb[polar]=[187,191,194]
# 153 large basins in common terrain; highlight existing CV basins separately, not national regions.
palette=np.zeros((int(out.max())+1,3),np.uint8)
for j,x in enumerate(regions):
 color=colorsys.hsv_to_rgb((j*.61803398875)%1,.45,.83);palette[int(x['anchor_basin'])]=tuple(round(v*255) for v in color)
mask=np.isin(out,[int(x['anchor_basin']) for x in regions])&common&~polar;rgb[mask]=palette[out[mask]]
ch=common&(acc>=800)&~polar;rgb[ch]=[39,126,164]
rgb[now&~land]=[220,142,100]
# Equal area grid resample to lat-lon angular map for presentation; no inferred precise shapes.
MW,MH=1670,835; iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
mapimg=Image.fromarray(rgb[np.ix_(iy,ix)])
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
def pos(cell,x0=55,y0=165):
 yy,xx=divmod(int(cell),W);return (x0+(lon[xx]+180)/360*MW,y0+(90-lat[yy])/180*MH)
im=Image.new('RGB',(1780,1180),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,50,24,'LIVS  古い生活圏・地形・流域候補',45,b=True);t(d,52,86,'W60の標高・流域を再現し、現在W108の地理と照合した比較図',28,'#52677b')
im.paste(mapimg,(55,165));d.rectangle((55,165,55+MW,165+MH),outline='#a9b8c8',width=1)
# Show validated diagnostic land corridors grade06.
from collections import defaultdict
path=defaultdict(list)
for x in routes:
 if x['profile']=='grade06':path[x['id']].append(int(x['cell_id']))
for _,ps in path.items():
 pts=[pos(x) for x in ps]
 for aa,bb in zip(pts,pts[1:]):
  if abs(aa[0]-bb[0])<100:d.line([aa,bb],fill='#885f36',width=2)
for x in major:
 if not x['existing_region'] and x['proposed_site_cell']:
  px,py=pos(x['proposed_site_cell']);d.ellipse((px-3,py-3,px+3,py+3),fill='#206d76',outline='white')
# Callout labels avoiding collisions with previously placed boxes.
boxes=[]
for x in regions:
 px,py=pos(x['original_anchor_cell']);d.ellipse((px-5,py-5,px+5,py+5),fill='#fff5cf',outline='#172b42',width=2)
 for dx,dy in [(8,-28),(8,5),(-65,-28),(-65,5),(8,-57),(-65,-57),(30,10)]:
  box=(px+dx,py+dy,px+dx+64,py+dy+25)
  if all(box[2]<z[0] or box[0]>z[2] or box[3]<z[1] or box[1]>z[3] for z in boxes):break
 boxes.append(box);d.line([(px,py),(box[0]+18,box[1]+12)],fill='#334866',width=1);d.rounded_rectangle(box,radius=5,fill='#ffffff',outline='#64768a',width=1)
 t(d,box[0]+4,box[1],x['region_id'],17,'#172b42',True)
t(d,55,1026,'■ 色付き：既存17文明圏の基準流域',25,'#445b80');t(d,690,1026,'● 新規調査地点109',25,'#206d76');t(d,1162,1026,'青線：集水候補',25,'#277ea4')
t(d,55,1071,'茶線：勾配6%以下の陸経路候補11対　　橙：W108で追加された陸（旧地形の高さ・流域なし）',24,'#52677b')
t(d,55,1116,'流域の色は政治領域ではない。降水・河川流量・古い人口・実際の航路は未確認。',23,'#52677b')
im.save(p/'LIVS-ancient-regions-world.png')
# local 2-part image: EX04 topography and CV17 basin scale.
im=Image.new('RGB',(1640,1090),'#f3f6fa');d=ImageDraw.Draw(im);t(d,43,22,'地形によって歴史の候補が変わる',43,b=True);t(d,46,80,'実際の候補標高・陸海・流域から比較した2つの事例',27,'#52677b')
panel(d,40,130,1560,455)
t(d,65,149,'雨路文明圏 CV04 → 東河文明圏 CV05',30,b=True)
p0=[int(x['cell_id']) for x in routes if x['id']=='EX04' and x['profile']=='land_only'];p6=[int(x['cell_id']) for x in routes if x['id']=='EX04' and x['profile']=='grade06']
ys,xs=np.divmod(p0+p6,W);y0,y1=max(0,min(ys)-12),min(H,max(ys)+13);x0,x1=max(0,min(xs)-12),min(W,max(xs)+13)
sh=h[y0:y1,x0:x1];sl=land[y0:y1,x0:x1];c=np.zeros(sh.shape+(3,),np.uint8);c[:]=sea;v=np.clip(sh/5000,0,1)
for kk,(lo,hi) in enumerate(zip([224,228,201],[125,102,108])):c[:,:,kk][sl]=np.round(lo+(hi-lo)*v[sl]).astype(np.uint8)
img=Image.fromarray(c);scale=min(780/img.width,330/img.height);img=img.resize((int(img.width*scale),int(img.height*scale)),Image.Resampling.NEAREST);X,Y=70,210;im.paste(img,(X,Y))
def point(u):
 y,x=divmod(u,W);return (X+(x-x0+.5)*scale,Y+(y-y0+.5)*scale)
for ps,col in [(p0,'#b56a38'),(p6,'#166b80')]:
 d.line([point(u) for u in ps],fill='white',width=6);d.line([point(u) for u in ps],fill=col,width=3)
for u,txt in [(p0[0],'CV04'),(p0[-1],'CV05')]:
 x,y=point(u);d.ellipse((x-6,y-6,x+6,y+6),outline='white',fill='#23394a',width=2);t(d,x+8,y-10,txt,19,'#23394a',True)
# Enlarged focus where path diverges, source grid untouched.
iy0,iy1,ix0,ix1=330,483,2260,2355;hh=h[iy0:iy1,ix0:ix1];ll=land[iy0:iy1,ix0:ix1];q=np.zeros(hh.shape+(3,),np.uint8);q[:]=sea;vv=np.clip(hh/5000,0,1)
for kk,(lo,hi) in enumerate(zip([224,228,201],[125,102,108])):q[:,:,kk][ll]=np.round(lo+(hi-lo)*vv[ll]).astype(np.uint8)
ii=Image.fromarray(q);sc=2.0;ii=ii.resize((int(ii.width*sc),int(ii.height*sc)),Image.Resampling.NEAREST);XX,YY=335,220;im.paste(ii,(XX,YY))
def localp(u):
 y,x=divmod(u,W);return (XX+(x-ix0+.5)*sc,YY+(y-iy0+.5)*sc)
for ps,col in [(p0,'#b56a38'),(p6,'#166b80')]:
 for aa,bb in zip(ps,ps[1:]):
  ya,xa=divmod(aa,W);yb,xb=divmod(bb,W)
  if iy0<=ya<iy1 and iy0<=yb<iy1 and ix0<=xa<ix1 and ix0<=xb<ix1:
   d.line([localp(aa),localp(bb)],fill='white',width=6);d.line([localp(aa),localp(bb)],fill=col,width=3)
t(d,550,290,'峠付近の拡大',25,'#52677b')
t(d,550,339,'橙：距離のみ',23,'#b56a38')
t(d,550,378,'青：勾配制約',23,'#166b80')
t(d,870,224,'陸だけ：680.4 km',32,'#b56a38',True)
t(d,870,282,'勾配6%以下：899.0 km',32,'#166b80',True)
t(d,870,350,'約219km（32%）遠回り',29,b=True);t(d,870,409,'これは粗い地形上の経路比較。',23,'#52677b');t(d,870,448,'実際の古道・移動時間は未確認。',23,'#52677b')
panel(d,40,610,1560,416);t(d,65,629,'島環文明圏 CV17：5セルの小流域だけでは足りない',29,b=True)
i=int(next(x['original_anchor_cell'] for x in regions if x['region_id']=='CV17'));j=int(alt['site_cell_id']);yy,xx=np.divmod([i,j],W)
yy0=max(0,min(yy)-14);yy1=min(H,max(yy)+15);xx0=max(0,min(xx)-14);xx1=min(W,max(xx)+15)
g=out[yy0:yy1,xx0:xx1];ll=land[yy0:yy1,xx0:xx1];c=np.zeros(g.shape+(3,),np.uint8);c[:]=sea;c[ll]=[209,220,207];c[g==int(alt['original_basin'])]=[222,145,84];c[g==int(alt['alternative_basin'])]=[60,154,138]
img=Image.fromarray(c);scale=min(740/img.width,280/img.height);img=img.resize((int(img.width*scale),int(img.height*scale)),Image.Resampling.NEAREST);X,Y=70,695;im.paste(img,(X,Y))
for u,col,txt in [(i,'#b56a38','旧'),(j,'#197c70','別')]:
 y,x=divmod(u,W);px=X+(x-xx0+.5)*scale;py=Y+(y-yy0+.5)*scale;d.ellipse((px-6,py-6,px+6,py+6),outline='white',fill=col,width=2)
t(d,455,718,'旧流域：5セル（約22km²）',29,'#b56a38',True)
t(d,455,773,'同じ島の別流域：142セル',29,'#197c70',True)
t(d,455,829,'代替候補地点は旧起点から4.724km（球面直線距離）',25)
t(d,455,886,'旧流域はそのまま残す。島ごとの水源と航路を別に考える。',25,'#52677b')
t(d,50,1043,'※地理候補の構造比較。過去の国境・実際の定住・河川流量の確定ではない。',22,'#52677b')
im.save(p/'LIVS-terrain-cases.png')
