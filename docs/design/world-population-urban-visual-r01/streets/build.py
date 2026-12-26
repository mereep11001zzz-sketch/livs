#!/usr/bin/env python3
import json, pathlib, hashlib, importlib.util, math
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt,font_manager
from matplotlib.patches import Rectangle,Circle,Polygon, FancyArrowPatch
from matplotlib.collections import PatchCollection
from PIL import Image
P=pathlib.Path(__file__).parent
s=importlib.util.spec_from_file_location('data',P/'street-data.py'); m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
DS=m.DESIGNS; MP=m.MAP
idx_path=pathlib.Path('/tmp/livs-w103-index/country-model-index.json')
idx=json.loads(idx_path.read_text());IDX={x['country_id']:x for x in idx['rows']}
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
mpl.rcParams.update({'font.family':'Noto Sans CJK JP','svg.fonttype':'none','savefig.facecolor':'#f6f3ec','axes.unicode_minus':False})
PAL={'walk':'#e5d7c1','green':'#b3c69e','traffic':'#b8bdbe','cycle':'#91b7bb','transit':'#b99d91','service':'#c9b496','shared':'#d1c3ae','water':'#9dc7cf','shop':'#d0a27e','home':'#e8d8ad','work':'#bdaec9','office':'#9fb6c6','clinic':'#b0c6a7'}
LABEL={'walk':'歩行','green':'緑・排水','traffic':'車道','cycle':'自転車','transit':'公共交通','service':'荷受・停留','shared':'共用','water':'水面','shop':'店舗','home':'住居','work':'工房','office':'業務','clinic':'公共'}
INK='#253a40';MUTED='#516a6a'; EDGE='#657d78'
checks=[]
def check(name,v):checks.append({'check':name,'pass':bool(v)});assert v,name
def enrich(d):
 w=sum(x[1] for x in d['rows']); x=-w/2; rows=[]
 for label,width,kind in d['rows']:
  rows.append(dict(label=label,width_m=width,kind=kind,x0=x,x1=x+width));x+=width
 check(d['id']+' width closure',abs(x-w/2)<1e-8)
 bs=[];open_spaces=[]
 for sign,side in zip([-1,1],d['sides']):
  depth,widths,hs,roles=side; gap=(d['length']-sum(widths))/(len(widths)+1)
  check(d['id']+' plan parcel fit '+str(sign),gap>=1.0)
  # terrace has adjoining pairs with explicit side passage breaks, not a single merged entity.
  gaps=[gap]*(len(widths)+1)
  if d['id']=='S04':
   occupied=[j for j in range(len(widths)+1) if j%2==0 or j==len(widths)]
   gaps=[(d['length']-sum(widths))/len(occupied) if j in occupied else 0 for j in range(len(widths)+1)]
  y=gaps[0]
  for j,(lw,h,role) in enumerate(zip(widths,hs,roles)):
   setback=2.2
   if d['id']=='S11':setback+=(-.7 if j%2==0 else .7)
   front=(w/2+setback)*sign
   dep=depth
   if d['id'] in ('S01','S05','S08','S09','S10','S11'):dep+=(-1.5 if j%2==0 else .8)
   rear=front+dep*sign
   if (d['id']=='S06' and sign==1 and j==1) or (d['id']=='S12' and ((sign==-1 and j==1) or (sign==1 and j==2))):
    open_spaces.append(dict(id=f"{d['id']}-open-{sign}-{j}",kind=("public_square_candidate" if d['id']=='S06' else "garden_farm_candidate"),x0=min(front,rear),x1=max(front,rear),y0=y,y1=y+lw,access_facing_street=True))
    y+=lw+gaps[j+1];continue
   sb=2.2 if d['id']=='S02' else 0
   aw=1.8 if d['id'] in ('S06','S09','S10') and role in ('shop','work') else 0
   bs.append(dict(id=f"{d['id']}-{'L' if sign==-1 else 'R'}{j+1:02}",side=sign,x0=min(front,rear),x1=max(front,rear),y0=y,y1=y+lw,depth_m=dep,frontage_m=lw,height_eave_m=h,floors=int(round(h/3.5)),gf=role,upper=('home' if role in ['home','shop','clinic'] else 'office'),roof=d['roof'],entrance_facing_street=True,service_access='rear_lane_candidate',setback_m=setback,upper_setback_m=sb,podium_height_m=7.0 if sb else 3.5,awning_width_m=aw,awning_clearance_m=2.8 if aw else None))
   y+=lw+gaps[j+1]
  check(d['id']+' end setback '+str(sign),abs(y-d['length'])<1e-8)
 for b in bs:
  check(b['id']+' outside street',b['x1']<=-w/2 if b['side']==-1 else b['x0']>=w/2)
 for b in bs:
  check(b['id']+' upper setback fits',b['depth_m']>2*b['upper_setback_m'] and b['frontage_m']>2*b['upper_setback_m'])
  check(b['id']+' awning within lot',b['awning_width_m']<=b['setback_m'])
 check(d['id']+' section roles all recognized',all(b['gf'] in LABEL for b in bs))
 cand=[y for y in range(6,d['length']-6) if len([b for b in bs if b['y0']+b['upper_setback_m']+.4<=y<=b['y1']-b['upper_setback_m']-.4])==2 and (d['id']!='S07' or abs(y-d['length']*.25)>3)]
 cut=min(cand,key=lambda y:abs(y-d['length']*.52)); 
 check(d['id']+' section intersects 2 buildings',len([b for b in bs if b['y0']<=cut<=b['y1']])==2)
 return dict(**d,width_m=w,row_details=rows,buildings=bs,open_spaces=open_spaces,section_y_m=cut,building_setback_m=2.2,rear_service_lane_width_m=3.5,cut_axis='transverse',roof_height_extra_m=1.6)
G=[enrich(d) for d in DS]
check('18 country ids unique',len(MP)==18 and len(set(MP))==18)
models=[]
for c,ks in MP.items():
 r=IDX[c]
 check(c+' source name and ID',r['formal_adoption']==False and bool(r['livs_ja']) and bool(r['model_display_ja']))
 check(c+' mapped rural + urban',len(ks)>=2 and 'S12' in ks and all(k in {d['id'] for d in DS} for k in ks))
 models.append(dict(country_id=c,reference_model_ja=r['model_display_ja'],livs_ja=r['livs_ja'],name_status=r['name_status'],urban_primary=ks[0],secondary=ks[1:],rural_baseline='S12',primary_city_candidate=r['primary_city_candidate'],geography_conditions='candidate profile only; slope, water, urban placement and transit to be tested; no automatic geography inference',formal_adoption=False))
def face(ax):
 ax.set_facecolor('#fbf9f4')
 for sp in ax.spines.values():sp.set_visible(False)
 ax.set_xticks([]);ax.set_yticks([])
def rr(ax,x,y,w,h,c,ec=EDGE,lw=.5,**kw):ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw,**kw))
def plot_plan(a,d,small=False):
 face(a);a.set_aspect('equal'); width=d['width_m'];L=d['length']; bs=d['buildings']
 left=min(b['x0'] for b in bs)-6;right=max(b['x1'] for b in bs)+6
 a.set_xlim(left-2,right+2);a.set_ylim(-5,L+4)
 rr(a,left,0,right-left,L,'#e6e6d5',ec='none')
 yy=L*.25 if d['id']=='S07' else L*.18
 for r in d['row_details']:
  rr(a,r['x0'],0,r['width_m'],L,PAL[r['kind']],ec='#f5f3ec',lw=.8)
  if r['kind']=='green':
   for y in [k for k in range(6,L-4,13) if abs(k-yy)>2.7]: a.add_patch(Circle(((r['x0']+r['x1'])/2,y),min(1.3,r['width_m']/2.1),fc='#7ba16f',ec='#5e8660',lw=.45))
  if r['kind']=='traffic':
   a.plot([r['x0']+r['width_m']/2]*2,[0,L],lw=.6,ls=(0,(4,5)),c='white')
  if r['kind']=='cycle':
   a.plot([r['x0']+r['width_m']/2]*2,[0,L],lw=.65,ls=':',c='white')
  if r['kind']=='transit':
   for delta in (.3,.7):
    a.plot([r['x0']+r['width_m']*delta]*2,[0,L],lw=.8,c='#786b68')
 for o in d['open_spaces']:
  rr(a,o['x0'],o['y0'],o['x1']-o['x0'],o['y1']-o['y0'],'#d4c4ae',ec='#889b85',lw=.6)
  for yy in (o['y0']+2,o['y1']-2):
   a.add_patch(Circle(((o['x0']+o['x1'])/2,yy),1.25,fc='#89a884',ec='#55785d',lw=.4))
  if o['kind']=='garden_farm_candidate':
   rr(a,o['x0']+.5,o['y0']+.8,o['x1']-o['x0']-1,o['y1']-o['y0']-1.6,'#bdcba1',ec='#84966f',lw=.45)
   for xx in range(int(o['x0']+2),int(o['x1']-1),2):a.plot([xx,xx],[o['y0']+1.4,o['y1']-1.4],c='#829768',lw=.75,ls='--')
  if not small:a.text((o['x0']+o['x1'])/2,(o['y0']+o['y1'])/2,'広場' if o['kind']=='public_square_candidate' else '菜園候補',ha='center',fontsize=8,c=INK)
 for sign in [-1,1]:
  limit=min(b['x0'] for b in bs if b['side']==sign) if sign<0 else max(b['x1'] for b in bs if b['side']==sign)
  rr(a,limit-4 if sign<0 else limit+.5,0,3.5,L,PAL['service'],ec='none')
  for b in bs:
   if b['side']!=sign:continue
   x0,x1,y0,y1=b['x0'],b['x1'],b['y0'],b['y1']
   # parcel boundary and service access stripe
   rr(a, min(x0,-width/2 if sign<0 else x0),y0,x1-x0,y1-y0,PAL[b['gf']],lw=.7)
   sb=b['upper_setback_m']
   if sb:rr(a,x0+sb,y0+sb,x1-x0-2*sb,y1-y0-2*sb,'none',ec='#f7f6ed',lw=1.05,ls='--')
   aw=b['awning_width_m']
   if aw:
    ax0=x1 if sign<0 else x0-aw
    rr(a,ax0,y0+.5,aw,y1-y0-1,'#d9bd8b',ec='#9b784e',lw=.5,ls='--')
   a.plot([x0+.8,x1-.8],[y0+.8,y0+.8],c='white',lw=.7)
   center=(y0+y1)/2;front=x1 if sign<0 else x0
   # door in facade, step-free link candidate
   a.plot([front,sign*width/2],[center,center],color='#406a77',lw=1.4,zorder=3)
   a.plot(front,center,'o',ms=2.7,c='#2d5a63',zorder=4)
   rear=x0 if sign<0 else x1
   a.plot([rear,limit-1.5 if sign<0 else limit+1.5],[center,center],c='#8a725e',lw=.8,ls='--')
   if not small:a.text((x0+x1)/2,center+.3,LABEL[b['gf']],va='center',ha='center',fontsize=7.3,color=INK,weight='medium')
 # connected crossing candidate, and water bridge (not navigability)
 yy=L*.25 if d['id']=='S07' else L*.18
 water=next((r for r in d['row_details'] if r['kind']=='water'),None)
 if water:
  rr(a,-width/2,yy-1.8,width,3.6,'#d1cab5',ec='#7f8274',lw=.8,zorder=5)
 else:
  for r in d['row_details']:
   if r['kind'] in ['traffic','transit','cycle','shared','green','service']:
    for y in (yy-1.0,yy,yy+1.0):rr(a,r['x0'],y,r['width_m'],.27,'white',ec='none',zorder=4)
 cut=d['section_y_m']
 a.plot([left,right],[cut,cut],ls='--',c='#365460',lw=.85,zorder=7)
 if not small:
  a.text(left+.2,cut+1.3,'A',weight='bold',fontsize=9,c=INK);a.text(right-.2,cut+1.3,'A′',ha='right',weight='bold',fontsize=9,c=INK)
  a.text(0,L+1.2,f"{L} m の試験街路",ha='center',fontsize=8.5,c=INK)
  a.plot([left+1,left+11],[-2,-2],c=INK,lw=2);a.text(left+6,-4,'10m',ha='center',fontsize=7,c=INK)
def draw_iso(a,d):
 face(a);a.set_aspect('equal');width=d['width_m'];L=d['length'];grade=d['grade']/100
 bs=d['buildings'];xmin=min(b['x0'] for b in bs)-5;xmax=max(b['x1'] for b in bs)+5
 def project(x,y,z): return (x-.42*y,.24*x+.40*y+z)
 def gz(y):return grade*y
 polys=[]
 def poly(points,c,order=0,edge='#62716c',lw=.45):
  p=[project(*q) for q in points];polys.append((order,p,c,edge,lw))
 poly([(xmin,0,gz(0)),(xmax,0,gz(0)),(xmax,L,gz(L)),(xmin,L,gz(L))],'#e6e6d5',0,edge='#a2aea1')
 for r in d['row_details']:
  x0,x1=r['x0'],r['x1'];poly([(x0,0,0),(x1,0,0),(x1,L,gz(L)),(x0,L,gz(L))],PAL[r['kind']],1,edge='#f0f0e7',lw=.55)
 if d['id']=='S07':
  y=L*.25
  poly([(-width/2,y-1.8,gz(y-1.8)+.12),(width/2,y-1.8,gz(y-1.8)+.12),(width/2,y+1.8,gz(y+1.8)+.12),(-width/2,y+1.8,gz(y+1.8)+.12)],'#dad1bd',2,edge='#7e8878')
 for b in sorted(bs,key=lambda b:(-b['y0'],b['x1'])):
  x0,x1,y0,y1=b['x0'],b['x1'],b['y0'],b['y1'];yc=(y0+y1)/2;z=gz(yc);h=b['height_eave_m'];c=PAL[b['gf']];upper=PAL[b['upper']]
  base=100+(L-y0)*1+(x0-xmin)*.01
  # Massing: a low podium plus independently set-back upper volume where specified.
  ph=b['podium_height_m'];sb=b['upper_setback_m']
  poly([(x0,y0,gz(y0)),(x1,y0,gz(y0)),(x1,y0,z+3.5),(x0,y0,z+3.5)],c,base,edge='#536d6f')
  poly([(x1,y0,gz(y0)),(x1,y1,gz(y1)),(x1,y1,z+3.5),(x1,y0,z+3.5)],c,base+.01,edge='#536d6f')
  if ph>3.5:
   poly([(x0,y0,z+3.5),(x1,y0,z+3.5),(x1,y0,z+ph),(x0,y0,z+ph)],upper,base+.02)
   poly([(x1,y0,z+3.5),(x1,y1,z+3.5),(x1,y1,z+ph),(x1,y0,z+ph)],upper,base+.03)
   poly([(x0,y0,z+ph),(x1,y0,z+ph),(x1,y1,z+ph),(x0,y1,z+ph)],'#c9c4ad',base+.04)
  u0=x0+sb;u1=x1-sb;v0=y0+sb;v1=y1-sb
  poly([(u0,v0,z+ph),(u1,v0,z+ph),(u1,v0,z+h),(u0,v0,z+h)],upper,base+.05)
  poly([(u1,v0,z+ph),(u1,v1,z+ph),(u1,v1,z+h),(u1,v0,z+h)],upper,base+.06)
  # openings are schematic and remain on their faces
  for fl in range(1,b['floors']):
   q=z+fl*3.5+.8
   xx0,xx1,yy0,yy1=(x0,x1,y0,y1) if q<z+ph else (u0,u1,v0,v1)
   xx=xx0+1.1
   while xx+1.7<=xx1-.35:
    poly([(xx,yy0-.01,q),(xx+1.7,yy0-.01,q),(xx+1.7,yy0-.01,q+1.35),(xx,yy0-.01,q+1.35)],'#829fa4',base+.065,edge='#f3f3ed',lw=.21);xx+=4
   yy=yy0+1.1
   while yy+1.9<=yy1-.35:
    poly([(xx1+.01,yy,q),(xx1+.01,yy+1.9,q),(xx1+.01,yy+1.9,q+1.35),(xx1+.01,yy,q+1.35)],'#829fa4',base+.065,edge='#f3f3ed',lw=.21);yy+=5
  pitched=b['roof']=='pitched' or (b['roof']=='mixed' and b['gf'] in ('home','work'))
  if pitched:
   xm=(u0+u1)/2
   poly([(u0,v0,z+h),(xm,v0,z+h+1.6),(xm,v1,z+h+1.6),(u0,v1,z+h)],'#a7a59b',base+.07)
   poly([(xm,v0,z+h+1.6),(u1,v0,z+h),(u1,v1,z+h),(xm,v1,z+h+1.6)],'#a19b88',base+.08)
   poly([(u0,v0,z+h),(u1,v0,z+h),(xm,v0,z+h+1.6)],upper,base+.09)
  else:poly([(u0,v0,z+h),(u1,v0,z+h),(u1,v1,z+h),(u0,v1,z+h)],'#b3b2a4',base+.08)
  aw=b['awning_width_m']
  if aw:
   ax0=x1 if b['side']==-1 else x0-aw
   poly([(ax0,y0+.5,z+2.8),(ax0+aw,y0+.5,z+2.8),(ax0+aw,y1-.5,z+2.8),(ax0,y1-.5,z+2.8)],'#d9bd8b',base+.085,edge='#9b784e',lw=.55)
 for o in d['open_spaces']:
  poly([(o['x0'],o['y0'],gz(o['y0'])+.10),(o['x1'],o['y0'],gz(o['y0'])+.10),(o['x1'],o['y1'],gz(o['y1'])+.1),(o['x0'],o['y1'],gz(o['y1'])+.1)] ,'#d4c4ae' if o['kind']=='public_square_candidate' else '#bdcba1',3,edge='#96917e')
 for _,points,c,ec,lw in sorted(polys,key=lambda t:t[0]):a.add_patch(Polygon(points,closed=True,fc=c,ec=ec,lw=lw))
 a.autoscale_view();a.margins(.04)
def section(a,d):
 face(a);a.set_aspect('equal');width=d['width_m'];cut=d['section_y_m']
 bs=[b for b in d['buildings'] if b['y0']<=cut<=b['y1']]
 left=min(b['x0'] for b in bs)-5;right=max(b['x1'] for b in bs)+5
 # section elevation relative to chosen slice; grade is longitudinal not transverse.
 rr(a,left,-1.7,right-left,1.7,'#b5b3a3',ec='none')
 for i,r in enumerate(d['row_details']):
  x0=r['x0'];x1=r['x1'];kind=r['kind']
  if kind=='water': rr(a,x0,-1.2,x1-x0,1,'#9dc7cf',ec='#729da0');a.plot([x0,x1],[0,0],color='#fbf9f4',lw=.7,ls='--')
  else:rr(a,x0,0,x1-x0,.24,PAL[kind],ec='none')
  if kind=='green':
   cx=(x0+x1)/2
   a.plot([cx,cx],[.2,1.6],c='#7d7762',lw=1)
   a.add_patch(Circle((cx,2.1),min(1.4,r['width_m']/2),fc='#7ba16f',ec='#658c69',lw=.5))
  if kind in ['walk','cycle','shared','traffic','transit','service']:
   # relative-size abstract pedestrian, bike or moving vehicle envelope
   cx=(x0+x1)/2
   if kind=='walk':a.plot([cx,cx],[.4,1.38],c=INK,lw=1.1);a.add_patch(Circle((cx,1.6),.18,fc=INK,ec='none'))
   elif kind in ['traffic','transit','shared','service']:
    ww=min(1.9,r['width_m']-.25);hh=1.45 if kind!='transit' else 2.7
    rr(a,cx-ww/2,.3,ww,hh,'#f1eee4',ec='#57777b',lw=.65)
    for off in [-ww*.29,ww*.29]:a.add_patch(Circle((cx+off,.31),.19,fc=INK))
   else:
    for off in [-.6,.6]:a.add_patch(Circle((cx+off,.55),.3,fc='none',ec=INK,lw=.65))
    a.plot([cx-.6,cx,cx+.6],[.55,1.12,.55],c=INK,lw=.65)
  a.text((x0+x1)/2,-2.1-(i%2)*1.1,f"{r['width_m']:g}",ha='center',va='top',fontsize=7.2,c=INK)
  a.plot([x0,x0],[-.35,-2.1],c='#829b95',lw=.4)
 a.plot([width/2,width/2],[-.35,-2.1],c='#829b95',lw=.4)
 for b in bs:
  x0,x1=b['x0'],b['x1'];h=b['height_eave_m'];z0=.18
  rr(a,x0,z0,x1-x0,3.5,PAL[b['gf']],ec=EDGE,lw=.7)
  ph=b['podium_height_m'];sb=b['upper_setback_m']
  if ph>3.5:rr(a,x0,z0+3.5,x1-x0,ph-3.5,PAL[b['upper']],ec=EDGE,lw=.7)
  rr(a,x0+sb,z0+ph,x1-x0-2*sb,h-ph,PAL[b['upper']],ec=EDGE,lw=.7)
  for f in range(1,b['floors']):
   fs=sb if f*3.5>=ph else 0
   a.plot([x0+fs,x1-fs],[z0+3.5*f,z0+3.5*f],c='#f9f6ee',lw=.65)
  aw=b['awning_width_m'];ax0=x1 if b['side']==-1 else x0-aw
  if aw:rr(a,ax0,z0+2.8,aw,.14,'#d9bd8b',ec='#9b784e',lw=.5)
  pitched=b['roof']=='pitched' or (b['roof']=='mixed' and b['gf'] in ('home','work'))
  if pitched:a.add_patch(Polygon([(x0,z0+h),(x1,z0+h),((x0+x1)/2,z0+h+1.6)],fc='#a19b88',ec=EDGE,lw=.5))
  a.text((x0+x1)/2,z0+h+1.8 if pitched else z0+h+.75,f"{h:g}m・{b['floors']}階",ha='center',va='bottom',fontsize=8,c=INK)
  a.text((x0+x1)/2,1.9,LABEL[b['gf']],ha='center',fontsize=7.5,c=INK)
 a.set_xlim(left-1,right+1);a.set_ylim(-4.45,max(b['height_eave_m'] for b in bs)+5)
def render(d):
 fig=plt.figure(figsize=(13.0,8.5),dpi=145,facecolor='#f6f3ec')
 fig.text(.045,.95,d['id']+'　'+d['title'],fontsize=23,color=INK,fontweight='bold')
 fig.text(.047,.908,d['models'],fontsize=14,color='#456969',fontweight='medium')
 fig.text(.047,.874,d['use']+'　｜　新規候補・実在街路のコピーなし',fontsize=10.8,c=MUTED)
 a=fig.add_axes([.045,.375,.33,.465]);plot_plan(a,d)
 b=fig.add_axes([.39,.375,.565,.465]);draw_iso(b,d)
 a.text(.0,1.025,'01｜平面配置　入口と交差点',transform=a.transAxes,fontsize=10,c=INK,weight='bold')
 b.text(.0,1.025,'02｜同じ寸法の立体量感（模式図）',transform=b.transAxes,fontsize=10,c=INK,weight='bold')
 c=fig.add_axes([.05,.12,.90,.23]);section(c,d)
 c.text(.0,1.01,f"03｜A–A′ 断面　公道幅 {d['width_m']:g}m／縦断勾配候補 {d['grade']:g}%",transform=c.transAxes,fontsize=10,c=INK,weight='bold')
 # labels legend; rows wrap
 leg=[('shop','店舗'),('home','住居'),('work','工房'),('office','業務'),('clinic','公共'),('walk','歩行'),('cycle','自転車'),('green','緑・排水'),('traffic','車道'),('transit','公共交通'),('water','水面'),('service','荷受・停留'),('shared','共用路')]
 for i,(k,l) in enumerate(leg):
  x=.045+(i%7)*.135;y=.087-i//7*.031
  fig.add_artist(Rectangle((x,y),.015,.015,fc=PAL[k],ec='#9da8a1',lw=.4,transform=fig.transFigure));fig.text(x+.019,y-.0005,l,fontsize=8.5,c=INK)
 fig.text(.05,.022,'作図の着色は用途識別のみ。参考寸法は設計値。実際の街・材料・法規・通行能力・作風合格は未確認。',fontsize=9,c=MUTED)
 fig.savefig(P/f"{d['id']}-street.png",dpi=145);fig.savefig(P/f"{d['id']}-street.svg");plt.close(fig)
for d in G:render(d)
def overview():
 fig=plt.figure(figsize=(13,15.3),dpi=155,facecolor='#f6f3ec')
 fig.text(.045,.957,'LIVS 街並みの12構成候補',fontsize=26,color=INK,fontweight='bold')
 fig.text(.047,.93,'同じ生成部品・寸法体系から、道路幅／建物量感／地域条件を独立変更',fontsize=12,color=MUTED)
 for i,d in enumerate(G):
  r,c=divmod(i,3);x=.04+c*.32;y=.730-r*.221
  a=fig.add_axes([x,y,.30,.16]);draw_iso(a,d)
  fig.text(x,y+.163,d['id']+' '+d['title'],c=INK,fontsize=12,weight='bold')
  # succinct actual models before fictional names, avoid overcrowding by using primary pairing only
  md=d['models'].split('／')[0];fig.text(x,y-.013,md,c=MUTED,fontsize=9.8)
  fig.text(x,y-.031,f"公道 {d['width_m']:g}m　地形勾配候補 {d['grade']:g}%",c=INK,fontsize=9.0)
 fig.text(.045,.022,'各国は複数の候補を利用。模式図は寸法検討、正式作風・都市形状・実モデルの認定ではない。',fontsize=10.6,c=MUTED)
 fig.savefig(P/'street-overview.png',dpi=155);plt.close(fig)
overview()
# Write data, checks and README.
(P/'street-typologies.json').write_text(json.dumps({'version':'WORLD104-street-r01','sources':{'index_file':'W103/index/country-model-index.json','source_commit':idx['source_fixed_commit'],'atlas_blob':idx['source_atlas_git_blob'],'style_guide':'docs/design/livs-style-guide.md'},'status':'candidate geometry only; not surveyed road or approved style','road_sections_and_massings':G,'country_assignment_candidates':models,'formal_adoption':False,'actual_model_ids':None,'runtime_tested':False},ensure_ascii=False,indent=2)+'\n')
(P/'validation.json').write_text(json.dumps({'scope':'candidate geometry/coverage only','check_count':len(checks),'failed':sum(not x['pass'] for x in checks),'checks':checks,'actual_3d_tests':0,'actual_road_use_or_physics_tests':0},indent=2)+'\n')
print('PASS',len(checks),len(G),'typologies',len(models),'countries')
