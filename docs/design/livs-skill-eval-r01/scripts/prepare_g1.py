"""Check historical G1 measurements against the raw files. Build neutral worker plates."""
from pathlib import Path as P
import csv
import json
import shutil
import math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
from g1_source import KING, BASE, DATA, sha

VIEWS = ('art_head','head_front','head_q35','head_right')
REVS = ('r03','r04')
INK='#152536'
TEAL='#067364'
def font(n,bold=False):
    return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',n)

def picture(path):
    with Image.open(path) as src:
        im=src.convert('RGBA')
        bg=Image.new('RGBA',im.size,'#c9d0d8')
        bg.alpha_composite(im)
        return bg.convert('RGB')

def label(d,x,y,s,n=18,ink=INK,bold=False):
    d.text((x,y),s,fill=ink,font=font(n,bold),anchor='lt')

def sheet(person, points):
    # A shared display coordinate system, fixed on both pupils in face-crop px.
    im=Image.new('RGB',(1576,1204),'#f4f5f2')
    d=ImageDraw.Draw(im)
    label(d,34,26,'G1   /   '+person,28,TEAL,True)
    label(d,340,31,'ART VIEW     /     matched pupil frame    ·    2 display px per source px',18)
    label(d,1268,31,'DV01     03  /  04',19,INK,True)
    ref=picture(KING/f'{person}-original.png')
    pupil=[r for r in points if r['status']=='registration']
    assert len(pupil)==2
    ox=sum(float(r['source_x']) for r in pupil)/2
    oy=sum(float(r['source_y']) for r in pupil)/2
    # Original record maps render px onto crop px by an affine 0.4 with the image centre on the pupil midpoint.
    cells=[('01    Approved crop',ref,(ox-123,oy-150,ox+123,oy+165))]
    for j,rev in enumerate(REVS):
        render=picture(KING/f'{person}-{rev}-art_head.png')
        cells.append((f'0{j+2}    {rev.upper()}    /    art view',render,(192.5,125,807.5,912.5)))
    for i,(name,source,box) in enumerate(cells):
        x=32+510*i
        label(d,x,76,name,19,INK,True)
        im.paste(source.resize((492,630),Image.Resampling.LANCZOS,box=box),(x,111))
    d.line((32,766,1544,766),fill='#a1aeb9',width=2)
    label(d,32,789,'Supporting views',21,TEAL,True)
    label(d,318,790,'Same camera within each pair    /    full frame    /    no depth inferred from the artwork',18)
    for idx,view in enumerate(VIEWS[1:]):
        for n,rev in enumerate(REVS):
            src=picture(KING/f'{person}-{rev}-{view}.png')
            x=32+510*idx+250*n
            im.paste(src.resize((242,242),Image.Resampling.LANCZOS),(x,839))
            label(d,x,1098,f'{rev.upper()}    ·    '+['Front','35 degrees','Right'][idx],17,INK,True)
    label(d,32,1156,'Source files in raw/     ·     axes and projection in cameras.json     ·     plate is a display aid, not a new measurement',17)
    im.save(DATA/f'{person}.png',optimize=True)

def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))
def emit(path,header,records):
    with path.open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header)
        w.writerows(records)
def build():
    for item in rows(BASE/'judge/g1/sources.csv'):
        assert sha((BASE/item['archive']).read_bytes())==item['sha256']
    raw=DATA/'raw'
    raw.mkdir(parents=True,exist_ok=True)
    all_cams={}
    measure=[]
    audit=[]
    baseline=rows(KING/'read-by-point.csv')
    classes=rows(KING/'read-classes.csv')
    for who in ('M01','F01'):
        shutil.copyfile(KING/f'{who}-original.png',raw/f'{who}-original.png')
        pair=[]
        for rev in REVS:
            for view in VIEWS:
                name=f'{who}-{rev}-{view}.png'
                shutil.copyfile(KING/name,raw/name)
            cameras=json.loads((KING/f'{who}-{rev}-camera.json').read_text())
            compact={k:cameras[k] for k in VIEWS}
            if who in all_cams:
                assert compact==all_cams[who]
            all_cams[who]=compact
            features=rows(KING/f'{who}-{rev}.csv')
            assert len(features)==len({row['feature'] for row in features})==41
            pixels=json.loads((KING/f'{who}-{rev}-points.json').read_text())
            assert pixels['render_sha256']==sha((raw/f'{who}-{rev}-art_head.png').read_bytes())
            registration=[r for r in features if r['status']=='registration']
            assert len(registration)==2 and pixels['n']==1000
            for row in features:
                if row['render_u']:
                    px=pixels['pixels'][row['feature']]
                    for idx,(coord,art) in enumerate([('render_u','source_x'),('render_v','source_y')]):
                        origin=sum(float(r[art]) for r in registration)/2
                        assert abs(float(row[coord])-origin-0.4*(px[idx]+0.5-500))<1e-6
            counts=Counter()
            for row in features:
                found=[x for x in baseline if x['person']==who and x['feature']==row['feature']]
                assert len(found)==1
                gold=found[0]
                assert (gold['visibility'],gold['status'])==(row['visibility'],row['status'])
                assert row['person']==who and row['revision']==rev
                if row['status']!='compared':
                    continue
                dx,dy=(float(row[k]) for k in ('du','dv'))
                for d,u,x in [(dx,'render_u','source_x'),(dy,'render_v','source_y')]:
                    assert abs(float(row[u])-float(row[x])-d)<0.0005
                assert abs(math.hypot(dx,dy)-float(row['distance_px']))<0.00051
                w=float(row['source_read_px'])+float(row['render_read_px'])
                inside=max(abs(dx),abs(dy))<=w
                assert str(inside)==row['within_read_interval']==gold[rev+'_within_read_interval']
                assert dx==float(gold[rev+'_du']) and dy==float(gold[rev+'_dv'])
                counts[row['visibility'],inside]+=1
            key=sha((raw/f'{who}-{rev}-art_head.png').read_bytes())
            for vis in ('visible','estimate_visible'):
                item,=[r for r in classes if (r['person'],r['revision'],r['visibility'])==(who,rev,vis)]
                good,bad=counts[vis,True],counts[vis,False]
                assert (good+bad,good,key)==(int(item['assessed']),int(item['in_interval']),item['render_sha256'])
                audit.append([who,rev,vis,good+bad,good,bad,item['outside']])
            pair.append(features)
        for a,b in zip(*pair,strict=True):
            ident=('feature','source_x','source_y','source_read_px','status','visibility')
            assert all(a[k]==b[k] for k in ident)
            measure.append([who,*[a[k]for k in ident[:4]],*[p[k]for p in (a,b)for k in ('du','dv','render_read_px')]])
        sheet(who,pair[0])
    (DATA/'cameras.json').write_text(json.dumps(all_cams,ensure_ascii=False,indent=2)+'\n')
    emit(DATA/'measurements.csv','id feature x y read_art dx03 dy03 read03 dx04 dy04 read04'.split(),measure)
    emit(BASE/'judge/g1/recalculated.csv','id revision visibility assessed inside outside features_outside'.split(),audit)
    print('Verified 37 source digests, 18 matched images, 8 camera pairs, 82 paired rows and',sum(r[3] for r in audit),'assessed observations')
    for line in audit:
        print(' '.join(map(str,line)).rstrip())
if __name__=='__main__':
    build()
