import json, math, os
import numpy as np
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from scipy import ndimage
OUT=os.path.dirname(os.path.abspath(__file__))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
# Equal-area design coordinates: x = longitude / 180°, y = sin(latitude).
# Hand-designed rough control outlines, independent of real-world geography.
raw={
'C1':[(-.035,.57),(.04,.69),(.12,.78),(.28,.85),(.40,.79),(.48,.83),(.57,.73),(.66,.70),(.69,.55),(.59,.52),(.66,.42),(.54,.34),(.46,.40),(.37,.27),(.25,.30),(.16,.25),(.11,.37),(.02,.35),(.04,.46),(-.035,.49)],
'C2':[(-.04,.16),(.04,.23),(.16,.21),(.22,.16),(.33,.19),(.35,.08),(.27,.02),(.30,-.09),(.19,-.18),(.12,-.14),(.06,-.21),(-.005,-.16),(-.065,-.04),(-.015,.04)],
'C3':[(.40,.12),(.51,.18),(.58,.12),(.71,.14),(.82,.03),(.87,-.09),(.81,-.15),(.84,-.29),(.72,-.32),(.76,-.39),(.65,-.52),(.59,-.60),(.50,-.65),(.42,-.52),(.35,-.42),(.38,-.29),(.33,-.18),(.42,-.06),(.38,.03)],
'C4':[(-.94,.50),(-.89,.65),(-.78,.75),(-.65,.73),(-.60,.80),(-.46,.73),(-.40,.61),(-.44,.50),(-.34,.43),(-.42,.34),(-.39,.25),(-.50,.22),(-.56,.14),(-.62,.20),(-.70,.15),(-.76,.26),(-.87,.27),(-.90,.38)],
'C5':[(-.70,.105),(-.60,.12),(-.52,.08),(-.45,.03),(-.41,-.08),(-.50,-.14),(-.43,-.28),(-.55,-.36),(-.59,-.49),(-.70,-.62),(-.79,-.48),(-.76,-.35),(-.85,-.22),(-.84,-.08),(-.77,.015)],
'C6':[(-.22,-.36),(-.12,-.27),(.005,-.32),(.09,-.28),(.18,-.41),(.15,-.48),(.20,-.59),(.12,-.69),(.01,-.70),(-.065,-.65),(-.13,-.71),(-.24,-.60),(-.19,-.52),(-.25,-.45)],
}
# distinct southern polar land, with continuous antimeridian wrap and pole.
polar_x=np.linspace(-1,1,121)
polar_y=-.91+.024*np.cos(np.pi*polar_x*3+.4)+.009*np.sin(11*np.pi*polar_x)+.006*np.cos(17*np.pi*polar_x)
raw['C7']=list(zip(polar_x,polar_y))+[(1,-1),(-1,-1)]
def smoothed(poly, rng, steps=8):
    p=np.array(poly,float); out=[]
    for i in range(len(p)):
        a,b,c,d=p[(i-1)%len(p)],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
        for k in range(steps):
            t=k/steps
            q=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
            v=c-b; norm=np.linalg.norm(v)
            if norm>1e-9:
                n=np.array([-v[1],v[0]])/norm
                amp=min(.006,norm*.16)*math.sin(np.pi*t)
                q=q+n*amp*(.6*math.sin(t*8*np.pi+i*1.1)+.4*rng.uniform(-1,1))
            out.append(q.tolist())
    return out
rng=np.random.default_rng(52)
polys={k:(smoothed(v,rng) if k!='C7' else np.array(v).tolist()) for k,v in raw.items()}
# Island groups: intentional clusters/stepping stones, modest and separate from major outlines.
islands=[]
for cx,cy,n,sx,sy in [(-.19,.28,9,.11,.15),(.78,.43,9,.13,.12),(.78,-.56,9,.11,.12),(-.32,-.09,8,.10,.14),(-.92,-.59,6,.045,.11),(.23,-.69,6,.075,.08),(-.1,.64,5,.07,.10),(.07,.04,4,.04,.045)]:
    for j in range(n):
        x=cx+rng.uniform(-sx,sx); y=cy+rng.uniform(-sy,sy)
        rx=rng.uniform(.009,.025); ry=rng.uniform(.008,.024)
        if abs(x)+rx>.997 or abs(y)+ry>.98: continue
        angle=np.linspace(0,2*np.pi,12,endpoint=False); rr=rng.uniform(.7,1.3,len(angle))
        islands.append(np.c_[x+rx*rr*np.cos(angle),y+ry*rr*np.sin(angle)].tolist())
# Measure land fraction in the equal-area coordinate chart using a dense pixel grid.
W,H=3000,1500
def xy(p): return [((x+1)*W/2,(1-y)*H/2) for x,y in p]
masks=[]; land=Image.new('L',(W,H),0);ld=ImageDraw.Draw(land)
for k,p in polys.items():
    mask=Image.new('L',(W,H),0);ImageDraw.Draw(mask).polygon(xy(p),fill=1);masks.append(np.asarray(mask,dtype=np.uint8))
    ld.polygon(xy(p),fill=1)
base=np.asarray(land).copy()
# ensure islands do not touch mainland; reject overlaps with any base or existing island.
island_polys=[]
for p in islands:
    a=Image.new('L',(W,H),0);ImageDraw.Draw(a).polygon(xy(p),fill=1); aa=np.asarray(a,dtype=np.uint8)
    if np.any(aa & np.asarray(land,dtype=np.uint8)): continue
    ld.polygon(xy(p),fill=1);island_polys.append(p)
mask=np.asarray(land,dtype=np.uint8);areas={k:round(float(m.mean()*100),3) for k,m in zip(polys,masks)}
overlap=int((np.sum(np.stack(masks),axis=0)>1).sum())
fraction=mask.mean()*100
print('LAND',fraction,'MAINLAND OVERLAP',overlap,'CONTINENT AREA',areas,'ISLANDS',len(island_polys))
assert overlap==0
assert 35<=fraction<=40
# Record canonical sketch polygons and approximate measurements.
data={'status':'schematic draft; not approved or geographic terrain','projection':'Lambert cylindrical equal area normalized x=lon/180,y=sin(lat)','radius_candidate_km':[1000,1500],'land_pct_sampled':float(fraction),'mainland_overlap_pixels':overlap,'mainland_pct_of_surface_sampled':areas,'continents':polys,'islands':island_polys,'pixel_grid':[W,H]}
with open(OUT+'/world-map-draft-01.json','w',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'))
# Design illustration and two orthographic views sampled from same area map/geometry.
bg='#f3f1e8'; ocean='#d7e4e7'; grid='#a6b9bf'; ink='#263d40'; pale='#5e7271'; coastal='#56796f'
cols={'C1':'#8aa993','C2':'#a3ad7d','C3':'#b0a57d','C4':'#8eabb0','C5':'#9eb78f','C6':'#c0b485','C7':'#eaf0ed'}
tex=np.zeros((H,W,3),dtype=np.uint8)
from matplotlib.colors import to_rgb
def rgb(s):return (np.array(to_rgb(s))*255).astype(np.uint8)
tex[:]=rgb(ocean)
for (k,_),m in zip(polys.items(),masks):tex[m==1]=rgb(cols[k])
tex[(mask==1)&(base==0)]=rgb('#98aa8b')
fig=plt.figure(figsize=(14,11),dpi=160,facecolor=bg)
fig.text(.065,.955,'LIVS  |  世界地理の設計ラフ',color=ink,fontsize=29,weight='bold')
fig.text(.067,.918,'WORLD MAP DRAFT 01    /    7大陸・比較用・正式未採用',color=pale,fontsize=13)
ax=fig.add_axes([.065,.395,.87,.485],facecolor=ocean)
ax.imshow(tex,extent=(-1,1,-1,1),origin='upper',interpolation='nearest',aspect=.5)
# horizontal equal-area grid at selected geodetic parallels
for deg in [-60,-30,0,30,60]:
    yy=math.sin(math.radians(deg));ax.axhline(yy,color=grid,lw=.75,alpha=.85,ls='--' if deg==0 else '-')
for deg in range(-180,181,60):
    xx=deg/180;ax.axvline(xx,color=grid,lw=.6,alpha=.65)
for k,p in polys.items():
    pp=np.array(p);ax.plot(np.r_[pp[:,0],pp[0,0]],np.r_[pp[:,1],pp[0,1]],color=coastal,lw=.85)
labels={'C1':(.30,.59,'C1'), 'C2':(.135,.035,'C2'), 'C3':(.60,-.27,'C3'), 'C4':(-.67,.48,'C4'), 'C5':(-.67,-.21,'C5'), 'C6':(-.027,-.48,'C6'), 'C7':(.05,-.944,'C7')}
for k,(x,y,label) in labels.items():
    ax.text(x,y,label,ha='center',va='center',color=ink,fontsize=17,weight='bold',bbox=dict(facecolor=bg,edgecolor='none',alpha=.82,boxstyle='round,pad=.22'))
ax.set_xlim(-1,1);ax.set_ylim(-1,1);ax.set_xticks(np.arange(-180,181,60)/180, ['180°W','120°W','60°W','0°','60°E','120°E','180°E'])
ds=[-60,-30,0,30,60];ax.set_yticks(np.sin(np.radians(ds)),['60°S','30°S','赤道','30°N','60°N'])
ax.tick_params(length=0,labelsize=11,colors=pale,pad=5)
for s in ax.spines.values():s.set_color(grid)
fig.text(.067,.351,'面積が比較しやすい等積図（海岸線の形・境界・固有名は未確定）',color=pale,fontsize=11)
# Render orthographic globe images via inverse projection and sample same map.
def globe(lon0,lat0,N=670):
    gx,gy=np.meshgrid(np.linspace(-1,1,N),np.linspace(1,-1,N));rho=np.sqrt(gx*gx+gy*gy)
    vis=rho<=1
    z=np.sqrt(np.maximum(0,1-rho*rho));s0=np.sin(np.radians(lat0));c0=np.cos(np.radians(lat0));lo0=np.radians(lon0)
    lat=np.arcsin(np.clip(gy*c0+z*s0,-1,1))
    lon=lo0+np.arctan2(gx,z*c0-gy*s0)
    xx=((lon+np.pi)%(2*np.pi)-np.pi)/np.pi
    yy=np.sin(lat);ix=np.clip(((xx+1)*W/2).astype(int),0,W-1);iy=np.clip(((1-yy)*H/2).astype(int),0,H-1)
    out=np.empty((N,N,4),np.uint8);out[:,:,:3]=tex[iy,ix];out[:,:,3]=vis*255
    # subtle sphere shading, no physical realism claimed.
    shade=.84+.16*z
    out[:,:,:3]=(out[:,:,:3]*shade[:,:,None]).astype(np.uint8)
    # meridian and parallel lines, only on sphere
    lon_deg=np.degrees(lon);lat_deg=np.degrees(lat);g1=np.abs((lon_deg+15)%30-15)<.35;g2=np.abs((lat_deg+15)%30-15)<.32
    grd=(g1|g2)&vis;out[grd,:3]=(out[grd,:3]*.72+rgb(grid)*.28).astype(np.uint8)
    return out
for left,long,ttl in [(.08,-90,'西半球  |  C4 / C5'),(.38,90,'東半球  |  C1 / C2 / C3')]:
    a=fig.add_axes([left,.055,.25,.255]);a.imshow(globe(long,-8));a.axis('off');a.set_title(ttl,color=ink,fontsize=13,pad=6)
fig.text(.69,.304,'配置の読み方',color=ink,fontsize=17,weight='bold')
fig.text(.69,.269,'C1–C3  近接する大陸群\nC4–C5  南北の大陸群\nC6        離れた大陸\nC7        南極の陸地\n周辺には大小の島・群島',color=ink,fontsize=12,linespacing=1.6,va='top')
fig.text(.69,.105,f'ラフの陸地 {fraction:.1f}%\n海 {100-fraction:.1f}%',color=ink,fontsize=17,weight='bold',linespacing=1.4)
fig.text(.065,.017,'地理の比較案／実世界の地図は使用していない。球体表示は同じ設計データから投影。',color=pale,fontsize=10)
fig.savefig(OUT+'/LIVS-WORLD-DRAFT-01.png',dpi=160,facecolor=bg)
plt.close(fig)

# Reproducible vector overview from the same design inputs.
import json,math
from xml.sax.saxutils import escape
p=OUT+'/'
d=json.load(open(p+'world-map-draft-01.json'))
colors=['#8aa993','#a3ad7d','#b0a57d','#8eabb0','#9eb78f','#c0b485','#eaf0ed']
labels={'C1':(.30,.59),'C2':(.135,.035),'C3':(.60,-.27),'C4':(-.67,.48),'C5':(-.67,-.21),'C6':(-.027,-.48),'C7':(.05,-.944)}
L,T,W,H=82,122,1130,565
def xy(p):return L+(p[0]+1)*W/2,T+(1-p[1])*H/2
def polygon(points,fill,stroke='#56796f'):
 return '<polygon points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in map(xy,points))+f'" fill="{fill}" stroke="{stroke}" stroke-width="0.8"/>'
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1290 800" width="1290" height="800" role="img"><title>LIVS world map draft 01</title><desc>Seven schematic continents and islands; equal-area geographic layout, not adopted.</desc>','<rect width="1290" height="800" fill="#f3f1e8"/>','<g font-family="Noto Sans CJK JP, sans-serif" fill="#263d40">','<text x="82" y="48" font-size="31" font-weight="bold">LIVS | 世界地理の設計ラフ 01</text>','<text x="82" y="78" font-size="15">7大陸・同じ設計データの等積図・正式未採用</text>',f'<rect x="{L}" y="{T}" width="{W}" height="{H}" fill="#d7e4e7" stroke="#a6b9bf"/>']
for i,(k,poly) in enumerate(d['continents'].items()):s.append(polygon(poly,colors[i]))
for poly in d['islands']:s.append(polygon(poly,'#98aa8b','#98aa8b'))
for deg in [-60,-30,0,30,60]:
 _,y=xy((0,math.sin(math.radians(deg))));s.append(f'<line x1="{L}" x2="{L+W}" y1="{y:.2f}" y2="{y:.2f}" stroke="#a6b9bf" stroke-width=".7" stroke-dasharray="3 3"/>');s.append(f'<text x="{L-8}" y="{y+4:.2f}" text-anchor="end" font-size="12">{abs(deg)}°'+('N' if deg>0 else 'S' if deg<0 else '')+'</text>')
for deg in range(-180,181,60):
 x,_=xy((deg/180,0));s.append(f'<line x1="{x:.2f}" x2="{x:.2f}" y1="{T}" y2="{T+H}" stroke="#a6b9bf" stroke-width=".7"/>');s.append(f'<text x="{x:.2f}" y="{T+H+19}" text-anchor="middle" font-size="12">{abs(deg)}°'+('E' if deg>0 else 'W' if deg<0 else '')+'</text>')
for k,pt in labels.items():
 x,y=xy(pt);s.append(f'<rect x="{x-17:.2f}" y="{y-14:.2f}" width="34" height="28" rx="4" fill="#f3f1e8" opacity=".87"/><text x="{x:.2f}" y="{y+7:.2f}" text-anchor="middle" font-size="19" font-weight="bold">{k}</text>')
s+=['<text x="82" y="741" font-size="17">C1–C3 近接大陸群　C4–C5 南北の大陸群　C6 独立大陸　C7 極地</text>',f'<text x="82" y="771" font-size="15">陸地 {d["land_pct_sampled"]:.1f}%・海 {100-d["land_pct_sampled"]:.1f}%（設計ラフの面積計測）／海岸線・国境・固有名は未確定</text>','</g></svg>']
open(p+'LIVS-WORLD-DRAFT-01.svg','w',encoding='utf8').write('\n'.join(s))
