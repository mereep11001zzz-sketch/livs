"""H02 plates from decoded Blender PNGs, checked neutral and trial section coordinates."""
from pathlib import Path
import argparse,csv,sys
from functools import lru_cache
from PIL import Image,ImageDraw
import numpy as np
from eye_sections import DV,readj,digest,unpack,STATIONS,table,json_save
from lid_motion import eye,DEFAULT
from checkpoint import INK,PAPER,QUIET,BASE,LIGHT,ACCENT,HOT,place,text,face_crop
from optic import project
sys.path.insert(0,str(DV/'views'))
from facial import source,strip

AZURE='#35639f'
AMBER='#cd6933'
WARM='#fffbf1'
STEPS=('inner','middle','outer')
ZONE=('目頭側','中央','目尻側')
YELLOW='#ec9c3a'
SCALE=2


@lru_cache(None)
def data(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def header(pid,title,caption,w,h,revision='r08'):
    can=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(can)
    d.rectangle((0,0,w,11),fill=ACCENT)
    text(d,51,46,'LIVS    /    DV01     +     '+revision.upper()+'     /     '+pid+'     +     H02',26,True,ACCENT,lat=True)
    text(d,w-50,46,'成人　／　眼球固定　／　立位',25,False,QUIET,'rt')
    text(d,51,93,title,48,True)
    text(d,w-50,106,caption,26,True,HOT,'rt')
    d.line((51,170,w-51,170),fill=LIGHT,width=2)
    return can,d


def validate(root,pid):
    report=readj(root/'distances.json')
    assert all(digest(root/k)==v for k,v in report['inputs'].items() if pid in k)
    assert all(digest(root/k)==v for k,v in report['files'].items())
    return validate_sets(root,pid,'r08',('test','rim'),22)


def validate_sets(root,pid,rev,cases,count):
    study=DV/pid/rev
    meta=readj(study/'readback.json')
    allviews={};tested=[];sets={}
    for case in cases:
        area=root/case/pid
        checks=readj(area/'check.json')
        results=readj(area/'results.json')
        assert all(digest(area/k)==v for k,v in results['files'].items())
        r=readj(area/'renders/renders.json')
        assert (r['person'],r['revision'])==(pid,rev)
        assert (checks['person'],checks['revision'])==(pid,rev)
        assert r['study_sha256']==checks['study_sha256']==meta['blend_sha256']==digest(study/'study.blend')
        assert r['cameras_sha256']==digest(study/'cameras.json')==meta['cameras_sha256']
        assert r['audit_sha256']==digest(area/'check.json')
        assert (r['seed'],r['n'],r['samples'],r['frame'])==(421,704,24,1)
        assert abs(r['exposure']+.68)<1.e-6 and r['color_transform']=='AgX' and r['look']=='AgX - Medium High Contrast'
        if sets:
            assert sets==r['lights']
        sets=r['lights']
        for q in r['views']:
            name=q['case'];key=q['camera']
            t=checks['cases'][name]
            assert t['audit']['problem_pairs']==0
            assert q['geometry_sha256']==t['geometry']['geometry_sha256']
            assert (key=='eye_q')==(q['mode']=='mirror')==(q['layer']=='uniform')
            p=area/'renders'/q['file']
            assert digest(p)==q['sha256']
            assert (name,key) not in allviews and Image.open(p).size==(704,704)
            tested.append(dict(person=pid,set=case,**q))
            allviews[name,key]=p
    for view,other in [('art_head','finish/original-art_head.png'),('eye_q','relief/mirror/eye_q.png')]:
        neutral=Image.open(allviews['rest',view])
        assert np.array_equal(np.asarray(neutral),np.asarray(Image.open(study/other)))
    assert len(allviews)==count
    return allviews,tested


def eye_band(path,view='eyes'):
    im=Image.open(path)
    if view=='eyes':
        return im.crop((48,218,656,468))
    assert view=='eye_q'
    return im.crop((144,214,704,498))


def cross_frame(skin,globe,alt,fold,center):
    W,H=623,449
    img=Image.new('RGB',(W*SCALE,H*SCALE),'#fffefa')
    d=ImageDraw.Draw(img)
    mm=H/34.
    def xy(q):
        return (np.rint(((np.asarray(q)-center)*[mm,-mm]+[W*.50,H*.50])*SCALE)).astype(int)
    def at(q):
        return tuple(xy(q))
    for ax in [0,1]:
        for i in range(-5,6):
            a,b=center.copy(),center.copy()
            a[ax]+=5*i;b[ax]+=5*i
            a[1-ax]-=50;b[1-ax]+=50
            d.line([at(a),at(b)],fill=LIGHT if not i else '#e3e8e4',width=2)
    def plot(loops,color,stroke,fill=None):
        for p in loops:
            path=list(map(tuple,xy(np.vstack((p,p[0])))))
            if fill is not None:
                d.polygon(path,fill=fill)
            d.line(path,fill=color,width=stroke,joint='curve')
    plot(globe,AZURE,6,'#e7eef4')
    plot(alt,AMBER,5)
    plot(skin,ACCENT,7)
    for point in ['rim','crest','valley']:
        x,y=at([float(fold[point+'_y_mm']),float(fold[point+'_z_mm'])])
        q=10 if point!='crest' else 6
        d.ellipse((x-q,y-q,x+q,y+q),outline='#fffefa',fill=INK if point!='crest' else ACCENT,width=2)
    d.rectangle((0,0,W*SCALE-1,H*SCALE-1),outline=LIGHT,width=3)
    return img.resize((W,H),Image.Resampling.LANCZOS)


def sections(root,pid,views,out):
    w,h=2080,2102
    im,d=header(pid,'上瞼の折れと眼球の断面','黒点は幾何上の候補　／　可視幅は未確定',w,h)
    original=source(pid)
    r=([63,119,230,186] if pid=='M01' else [92,123,251,190])
    old=face_crop(views['rest','art_head'],pid)
    for i,(title,pic) in enumerate([
        ('採用原画 B',strip(original,original.size,r)),('同じ枠の実レンダー',strip(old,original.size,r)),
        ('眼の正投影',eye_band(views['rest','eyes'])),('反転光・単一材',eye_band(views['rest','eye_q'],'eye_q'))]):
        x=51+497*i
        text(d,x,201,title,25,True)
        place(im,pic,x,251,480,212)
    for x,color,label in [(53,ACCENT,'中立の皮膚'),(410,AMBER,'閉眼試験 98%'),(841,AZURE,'眼球外周'),(1157,INK,'上縁と最初の谷')]:
        d.line((x,513,x+50,513),fill=color,width=5)
        text(d,x+66,498,label,24,True,color)
    text(d,w-50,498,'5 mm 格子　／　右が顔の前方',23,True,QUIET,'rt')
    samples={(q['side'],q['position']):q for q in data(root/(pid+'-sample.csv')) if q['revision']=='r08'}
    folds={(q['side'],q['station']):q for q in data(root/'fold-candidates.csv') if q['person']==pid and q['revision']=='r08'}
    diss={(q['side'],q['station']):q for q in data(root/'lid-distances.csv')
        if q['person']==pid and q['case']=='rim98' and float(q['reach_each_way_mm'])==3}
    with np.load(root/(pid+'-r08.npz'),allow_pickle=False) as raw,np.load(root/'rim'/pid/'sections.npz',allow_pickle=False) as alt:
        for row,s in enumerate(('R','L')):
            for i,station in enumerate(STEPS):
                key=s+'_'+station
                a=51+671*i;b=566+659*row
                f=folds[s,station]
                datum=samples[s,station]
                center=np.array([float(f['rim_y_mm'])-7.,eye(pid,s)[3][2]+.8])
                frame=cross_frame(unpack(raw,key+'_Body'),unpack(raw,key+'_Eye'),unpack(alt,'rim98_'+key),f,center)
                tag='本人右' if s=='R' else '本人左'
                text(d,a,b,tag+'　'+ZONE[i],27,True)
                text(d,a+622,b+3,'X  %+.2f mm'%float(datum['x_mm']),22,True,QUIET,'rt',lat=True)
                im.paste(frame,(a,b+50))
                text(d,a,b+519,'眼の開き   %.2f mm'%float(datum['opening_mm']),23,True)
                text(d,a+624,b+519,'試験時の隙間   %.3f mm'%float(diss[s,station]['section_gap_mm']),22,True,HOT,'rt')
                text(d,a,b+563,'黒点間　上下差 %.2f　曲面上 %.2f mm'%(
                    float(f['projected_delta_z_mm']),float(f['surface_arc_mm'])),23,False,QUIET)
                d.line((a,b+614,a+624,b+614),fill=LIGHT,width=2)
    text(d,52,1904,'中立時に正面から見える眼球の上下差を「眼の開き」とした。黒点は上縁と、その前側を進んで最初に奥へ戻る谷。',25,True)
    text(d,52,1954,'上縁から谷までの断面弧長は皮膚の距離。原画で二重幅として見えるかは別問題で、隠れる場合は未観測のままにする。',23,False,QUIET)
    text(d,52,2000,'試験時の隙間は上下の縁から両方向へ3 mmずつたどった線分間の最短距離。別の位置や3D全体の接触を保証しない。',23,False,QUIET)
    text(d,52,2046,'内・中・外は第7稿の目頭から目尻への X 差の 20・50・80 % 付近。格子の中心は各断面で異なる。',23,False,QUIET)
    im.save(out/(pid+'-slices.png'),compress_level=5)


def summary(root,pid):
    return {(r['case'],r['side']):r for folder in ('test','rim') for r in data(root/folder/pid/'summary.csv')}


def plot(lines,pid,side,width,height):
    g=eye(pid,side)
    im=Image.new('RGB',(width*2,height*2),'#fffefb')
    scale=min(width/52.,height/26.)
    d=ImageDraw.Draw(im)
    def pixel(x,z):
        return (int(round(width+(x-g[3][0])*g[2]*2*scale)),
                int(round(height-(z-g[3][2])*2*scale)))
    x0,z0=g[3][[0,2]]
    for i in range(-5,6):
        d.line([pixel(x0+5*i,z0-20),pixel(x0+5*i,z0+20)],fill=LIGHT if not i else '#e4e8e5',width=2)
    for i in range(-2,3):
        d.line([pixel(x0-28,z0+5*i),pixel(x0+28,z0+5*i)],fill=LIGHT if not i else '#e4e8e5',width=2)
    for name,color in [('wider',AZURE),('rest',INK),('raised',AMBER)]:
        seq=[r for r in lines if r['side']==side and r['case']==name and r['position'].isdecimal() and int(r['intervals'])]
        assert all(int(r['intervals'])==1 for r in seq)
        for col in ('low_z_mm','up_z_mm'):
            d.line([pixel(float(r['x_mm']),float(r[col])) for r in seq],fill=color,width=6,joint='curve')
    d.rectangle((0,0,2*width-1,2*height-1),outline=LIGHT,width=2)
    return im.resize((width,height),Image.Resampling.LANCZOS)


def options(root,pid,views,out):
    w,h=2080,1930
    im,d=header(pid,'眼の開き方と左右差','相対入力の試験　／　可動範囲は未確定',w,h)
    states=summary(root,pid)
    seq=[('wider','上下を広げた試験',AZURE),('rest','中立',INK),('raised','上下を狭めた試験',AMBER)]
    for i,(name,label,tint) in enumerate(seq):
        x=51+672*i
        text(d,x,207,label,28,True,tint)
        place(im,eye_band(views[name,'eyes']),x,262,632,260)
        place(im,eye_band(views[name,'eye_q'],'eye_q'),x,535,632,302)
        for j,side in enumerate(('R','L')):
            row=states[name,side]
            text(d,x,866+43*j,('右' if not j else '左')+'　開き 内・中・外　'+
                 '  /  '.join('%.2f'%float(row[k+'_mm']) for k in STEPS)+' mm',21,True,tint)
    d.line((51,980,w-51,980),fill=LIGHT,width=2)
    text(d,51,1009,'目頭から目尻へ　投影した開口の上縁と下縁',30,True)
    text(d,w-51,1017,'曲線は上の3条件　／　5 mm 格子',24,True,QUIET,'rt')
    allrows=sum([data(root/k/pid/'aperture.csv') for k in ('test','rim')],[])
    for i,s in enumerate(('R','L')):
        x=50+1010*i
        text(d,x,1072,'本人の'+('右眼' if s=='R' else '左眼'),23,True)
        text(d,x+948,1072,'鼻側　  →　  こめかみ側',21,False,QUIET,'rt')
        im.paste(plot(allrows,pid,s,949,397),(x,1116))
    place(im,eye_band(views['right','eyes']),52,1556,599,246)
    text(d,706,1568,'本人の右眼だけを変更',28,True)
    text(d,706,1622,'左の写真では画面の左側。反対の眼に頂点の移動はなく、露出した範囲も不変。',23,False)
    text(d,706,1669,'同じ入力を右→左、左→右、同時に適用して座標が一致。入力0で中立へ復元。',23,False)
    text(d,706,1717,'眼球と瞳は固定。左右それぞれの中立状態から動かしている。',23,False)
    text(d,706,1765,'入力ごとの動きと、眼球が正面に露出する幅は一致しない場合がある。',22,False,QUIET)
    d.line((52,1835,w-50,1835),fill=LIGHT,width=2)
    text(d,52,1860,'各組の上は灰色の正面、下は同じカメラ設定の右斜め・反転光・単一材。704 px、24サンプル、seed 421。ゲーム操作は未実装。',22,True,QUIET)
    im.save(out/(pid+'-opening.jpg'),quality=95,subsampling=0)


def blink(root,pid,views,out):
    w,h=2160,2320
    im,d=header(pid,'まぶたを閉じる過程で残る隙間','上下の接触は未成立',w,h)
    states=summary(root,pid)
    for x,label in [(51,'入力と制御'),(360,'正投影・通常光'),(1075,'右斜め・単一材・反転光'),(1778,'最大の開き')]:
        text(d,x,203,label,26,True)
    for j,(name,label) in enumerate([('rest','中立'),('partial55','角度 55%'),('rim55','幅 55%'),
                   ('partial90','角度 90%'),('rim90','幅 90%'),('rim98','幅 98%')]):
        y=260+302*j
        color=ACCENT if name.startswith('rim') else INK
        text(d,51,y+40,'%02d'%(j+1),21,True,ACCENT,lat=True)
        text(d,51,y+90,label,33,True,color)
        place(im,eye_band(views[name,'eyes']),360,y,683,280)
        place(im,eye_band(views[name,'eye_q'],'eye_q'),1075,y,660,280)
        for i,s in enumerate(('R','L')):
            r=states[name,s]
            text(d,1778,y+65+66*i,('右' if not i else '左')+'    %.3f mm'%float(r['max_opening_mm']),26,True,color)
        d.line((50,y+291,w-50,y+291),fill=LIGHT,width=1)
    n=[int(states[k,'R']['pairs_on_both_sides']) for k in ('close_test','rim100')]
    text(d,51,2105,'100%% の入力で体表の三角面に交差・接触候補が生じた。角度案 %s 組、幅案 %s 組。両方とも棄却。'%tuple(n),26,True,HOT)
    text(d,51,2160,'角度案は眼球まわりの角度、幅案は位置ごとの開きを使う。% は制御への入力で、実際に閉じた割合や時間ではない。',24,False)
    text(d,51,2212,'数値は正面のまぶたの間から眼球の見える範囲を横0.25 mm間隔で測った最大値。内外の端に残る窓は写真だけで見落としやすい。',23,False,QUIET)
    text(d,51,2262,'眼球との交差がなくても、面の向き、眉の引き込み、ひだの消失や視線追従には課題が残る。動作の採用判定には使わない。',23,False,QUIET)
    im.save(out/(pid+'-blink.jpg'),quality=95,subsampling=0)


def run(root,people):
    out=root/'plates'
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for pid in people:
        views,coll=validate(root,pid)
        rows.extend(coll)
        sections(root,pid,views,out)
        options(root,pid,views,out)
        blink(root,pid,views,out)
        print(pid,len(coll),'trial captures',flush=True)
    table(out/'captures.csv',rows)
    json_save(out/'checks.json',dict(people=people,source_captures=len(rows),
        captures=digest(out/'captures.csv'),plates={p.name:digest(p) for p in sorted(out.glob('*'))
        if p.suffix.lower() in ('.jpg','.png') and p.name[:3] in people}))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=DEFAULT)
    ap.add_argument('--people',nargs='+',default=['M01','F01'])
    a=ap.parse_args()
    run(a.root,a.people)
