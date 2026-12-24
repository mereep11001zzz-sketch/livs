"""Audit figures from the actual rendered images and the measured closed section curves."""
from pathlib import Path as P
import csv
from PIL import Image,ImageDraw,ImageFont
from geometry import BASE,load_mesh,cut,LEVELS,np,table
from test_geometry import negatives

PAPER='#F2F4EF'
NAVY='#102D3A'
DARK='#132E40'
MUTED='#405A63'
GREEN='#036C63'
TEAL='#46D7BD'
ORANGE='#CB4A27'
OFFWHITE='#FEFEFB'
LIGHT='#D4E1E2'
A=BASE/'judge/form'
RAW=BASE/'inputs/form'

def put(d,x,y,text,size=22,color=NAVY,bold=False,anchor='lt'):
    font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
    d.text((x,y),str(text),font=font,anchor=anchor,fill=color)

def raster(im,x,y,p,w,back):
    src=Image.open(p).convert('RGBA')
    source=Image.new('RGBA',src.size,back)
    source.alpha_composite(src)
    im.paste(source.convert('RGB').resize((w,w),Image.Resampling.LANCZOS),(x,y))

def curve(d,points,x,y,color,scale=2.2,width=3,mid=None):
    if mid is None:
        mid=np.array([0,0])
    xy=np.vstack((points,points[0]))
    xy=(xy-mid)*[scale,-scale]+[x,y]
    d.line([tuple(x) for x in xy],fill=color,width=width,joint='curve')

def heading(w,h,topic,tag):
    im=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(im)
    put(d,46,33,'LIVS    /    DESIGN VALIDATION                           '+tag,17,GREEN,True)
    put(d,46,79,topic,43,NAVY,True)
    return im,d

def atlas():
    im,d=heading(1660,1495,'S01    Folded seed pod','RECONSTRUCTION     /     SOURCE AND HOLDOUTS')
    put(d,1615,90,'140.0 mm   ×   90.4 mm   ×   68.9 mm',21,MUTED,False,'rt')
    d.line((46,154,1614,154),fill=LIGHT,width=3)
    put(d,46,179,'01     Supplied views',25,GREEN,True)
    put(d,1615,184,'640 × 640 px    /    orthographic    /    4 px per mm    /    common scale',19,MUTED,False,'rt')
    for j,v in enumerate(('front','right','back','left')):
        x=46+j*395
        raster(im,x,226,RAW/f'{v}.png',380,OFFWHITE)
        put(d,x+15,247,v.upper(),16,NAVY,True)
    d.rectangle((0,642,1660,1110),fill=DARK)
    put(d,46,676,'02     Withheld views',25,TEAL,True)
    for j,(name,label) in enumerate([('dawn','01  /  OBLIQUE'),('dusk','02  /  FROM BELOW'),('crest','03  /  FROM ABOVE')]):
        x=46+j*395
        raster(im,x,719,A/'truth/hidden'/f'{name}.png',350,DARK)
        put(d,x,1071,label,16,LIGHT,True)
    put(d,1250,747,'22,898',45,OFFWHITE,True)
    put(d,1250,808,'editable vertices',21,LIGHT)
    put(d,1250,869,'45,792',45,OFFWHITE,True)
    put(d,1250,932,'oriented triangles',21,LIGHT)
    put(d,1250,1001,'1 closed surface',23,TEAL,True)
    put(d,1250,1044,'0 open edges',20,LIGHT)
    put(d,46,1143,'03     Horizontal sections',25,GREEN,True)
    put(d,1615,1149,'+X right    /    +Y up    /    identical world origin and scale',19,MUTED,False,'rt')
    v,f=load_mesh(A/'truth/mesh.json')
    all_rows=[]
    for z in LEVELS:
        poly,area=cut(v,f,z)
        all_rows.extend(dict(z_mm=z,sample=i,x_mm=round(p[0],6),y_mm=round(p[1],6))
                         for i,p in enumerate(poly))
    table(A/'reference-sections.csv',all_rows)
    for i,z in enumerate((40.123,65.177,94.157,108.117,124.113)):
        p,area=cut(v,f,z)
        c=204+i*312
        d.line((c-144,1318,c+144,1318),fill=LIGHT,width=2)
        d.line((c,1218,c,1412),fill=LIGHT,width=2)
        curve(d,p,c,1318,GREEN,2.65,4)
        put(d,c,1438,f'z = {z:.3f} mm',18,NAVY,True,'mt')
    im.save(A/'atlas.png',optimize=True)

def controls():
    im,d=heading(1788,1560,'What a front silhouette misses','GEOMETRY CHECKS    /    KNOWN FAULTS')
    put(d,46,150,'Fixed camera and light. Each variation introduces one known geometric fault to test the measurements.',22,MUTED)
    rows={r['test']:r for r in csv.DictReader((A/'controls/sensitivity.csv').open())}
    v,f=load_mesh(A/'truth/mesh.json')
    mods={k:(v1,f1) for k,v1,f1 in negatives(v,f)}
    titles=('Reference','Depth × 0.60','Basin filled','Collar cut','Neck pinched')
    keys=('independent_rebuild','narrow_depth','filled_basin','open_collar','pinched_neck')
    for i,key in enumerate(keys):
        row=rows[key]
        x=46+i*343
        put(d,x,216,titles[i],23,GREEN if i==0 else NAVY,True)
        for j,view in enumerate(['front','right','dawn']):
            p=RAW/f'{view}.png' if view!='dawn' else A/f'truth/hidden/{view}.png'
            if i>0:
                p=A/f'controls/{key}/images/{view}.png'
            y=262+j*307
            d.rectangle((x,y,x+323,y+296),fill=OFFWHITE)
            raster(im,x+14,y,p,296,OFFWHITE)
            if i==0:
                put(d,x+10,y+13,['FRONT','RIGHT','HELD OUT'][j],13,MUTED,True)
        put(d,x+8,1202,'Front IoU',18,MUTED)
        put(d,x+310,1202,f"{float(row['front_iou']):.4f}",18,NAVY,True,'rt')
        put(d,x+8,1239,'Hidden P95',18,MUTED)
        put(d,x+310,1239,f"{float(row['hidden_p95_mm']):.2f} mm",18,NAVY,True,'rt')
        d.line((x,1283,x+322,1283),fill=LIGHT,width=2)
        if key in ('independent_rebuild','narrow_depth','filled_basin','pinched_neck'):
            z=108.117 if i==4 else 65.177
            ref,_=cut(v,f,z)
            mid=(np.array([16,0]) if i==4 else np.zeros(2))
            scale=8.0 if i==4 else 2.2
            curve(d,ref,x+159,1385,GREEN,scale,4,mid)
            if i:
                model,_=cut(*mods[key],z)
                curve(d,model,x+159,1385,ORANGE,scale,3,mid)
        else:
            put(d,x+161,1345,'2 parts',33,ORANGE,True,'mt')
            put(d,x+161,1401,'288 boundary edges',20,MUTED,True,'mt')
        put(d,x+161,1492,['Cut at 65.177 mm','Depth error','11.95 mm local error','Topology failed','−41.7% collar area'][i],
            19,GREEN if i==0 else ORANGE,True,'mt')
    im.save(A/'controls.png',optimize=True)

if __name__=='__main__':
    atlas()
    controls()
