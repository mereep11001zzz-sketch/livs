"""Read back the statically attached lid and cheek sections into matched inspection sheets."""
from cutsheets import *

def shared(media,data,p):
    rows=[r for r in table(data/'paired/paired.csv') if r['person']==p and r['side']=='L']
    scan={(r['case'],int(r['t_pct'])):r for r in table(data/'paired/profile.csv') if r['person']==p and r['side']=='L'}
    names={'partial':'元の分布','taper':'目尻側へ再分布'}
    items=[]
    for shot,description in [('front','正面'),('detail','本人左眼'),('oblique','斜め'),('slope','下からの斜め')]:
        for row in rows:
            key=row['case']
            label0=f"{names[key]}　{description}　眉の最大隙間 {float(row['max_edge']):.3f} mm"
            items.append((label0,media/'paired'/f'{p}-{key}-{shot}.png'))
    grid(media,p+'-paired.png','18   /   COVER',p+'　眉の位置を保った部分被覆',
         '左右とも同じ眉と眼角。右列は上瞼が目尻に向かって開く。上瞼の戻り、追従する毛と内部支持は変化する。',
         '隙間は本人左眉の土台の縁193点での最大値。いずれも中立静止画。折れの強さ、曲がり方の自然さは別に見る。',items,w=788,h=375)
    im,d=page(1640,1452,p+'   /   SECTIONS',p+'　付着点を覆う面と眼窩への戻り',
             '本人左眼の縦断。右が顔の前、方眼は設計1 mm角。丸は折れの付着点。赤が正面から隠れる点、緑は最前面。')
    legend(d,45,182,220)
    for i,row in enumerate(rows):
        key=row['case']
        secs=section(data/'paired',p,key)
        for j,k in enumerate([20,50,80]):
            x,y=40+526*j,233+427*i
            r=scan[key,k]
            title=names[key]+f'　{k} %'
            ref=scan['partial',k]
            label(d,x,y,title,23,INK,'b')
            label(d,x+501,y+1,'露出' if r['visible']=='1' else '遮蔽',21,TEAL if r['visible']=='1' else BRICK,'b','rt')
            plot(im,x,y+42,505,364,secs['1/L'+str(k)],(float(ref['anterior_hit'])-.5,float(ref['z_margin'])+3),29,1,r)
    label(d,45,1114,'目頭からの位置と谷の深さ　/　設計mm',23,INK,'b')
    label(d,1578,1117,'20〜50 %の中央値',21,MUTED,'r','rt')
    P=axes(d,106,1177,1120,140,(20,80),(0,1.5),range(20,81,10),[0,.5,1,1.5])
    for i,row in enumerate(rows):
        key=row['case']
        col=[BRICK,TEAL][i]
        values=[float(scan[key,k]['outer_dip_mm']) for k in range(20,81)]
        assert min(values)>=0 and max(values)<=1.5
        d.line([P(i+20,f) for i,f in enumerate(values)],fill=col,width=4,joint='curve')
        label(d,1260,1186+80*i,names[key],20,col,'b')
        label(d,1582,1186+80*i,f"{float(row['median_valley']):.3f}",22,col,'m','rt')
    footer(im,d,'各縦断で見える表面と上下0.5 mmの平均との差の最大値。谷の減少と、目尻に向かう新しいピークを両方読む。')
    im.save(media/(p+'-paired-cuts.png'))

def medial(media,data,p):
    stages=[('focus','base','追加前'),('corner','corner','目頭に面を接続'),('edge','edge','端を丸めて色をつなぐ')]
    tiles=[]
    for shot,name in [('front','正面'),('detail','本人左眼'),('crop','目頭の同じ範囲'),('oblique','斜め')]:
        for sub,tag,caption in stages:
            img=media/sub/f"{p}-{tag}-{'detail' if shot=='crop' else shot}.png"
            if shot=='crop':
                # Same pixel rectangle on the three untouched detail exposures.
                with Image.open(img) as frame:
                    assert frame.size==(840,400)
                    img=frame.crop((108,187,444,347))
            tiles.append((caption+'　'+name,img))
    grid(media,p+'-corner.png','19   /   MEDIAL',p+'　目頭の影と下瞼から頬への移行',
         '同じ撮影。中央と右は下瞼下の面を局所修正し、上下の縁を共有する面を追加。右は目頭の新しい面の中だけを変更。',
         '3段目は2段目の同じ336 × 160画素を拡大。丸い端でも境界が残る。目頭の表面は開眼専用、閉眼との連動は未確認。',tiles,cols=3,w=568,h=270)
    a,b=[json.loads((data/tag/'sections.json').read_text())[p]['L'] for tag in ('corner','edge')]
    assert all(a[k]==b[k] for k in a if k!='added')
    r=next(x for x in table(data/'edge/edges.csv') if x['person']==p and x['side']=='L')
    im,d=page(1660,1424,p+'   /   SURFACE',p+'　上縁と下縁からつないだ面',
              f"本人左眼。上は目頭 x = {a['plane']:.2f}、下は鼻側の頬 x = {a['cheek_plane']:.2f} の縦断。方眼は設計1 mm。右が前。")
    STYLE['Attach']=(BRICK,4,'追加面')
    STYLE['Changed']=(TEAL,3,'調整後')
    for i,(key,tag) in enumerate([('Skin','皮膚'),('Globe','眼球'),('Attach','追加面'),('Changed','頬の調整後')]):
        x=45+300*i
        d.line((x,193,x+38,193),fill=STYLE[key][0],width=5)
        label(d,x+58,182,tag,20,MUTED)
    for i,(_,_,caption) in enumerate(stages):
        x=40+533*i
        label(d,x,241,caption,23,INK,'b')
        segments={'Skin':a['current' if i else 'original'],'Globe':a['globe']}
        if i:
            segments['Attach']=[a,b][i-1]['added']
        D,Z=a['apex']
        plot(im,x,286,511,438,dict(segments=segments),(D,Z-1.0),55,1)
    label(d,40,770,'下瞼下の鼻側　同倍率での前後と重ね合わせ',24,INK,'b')
    for i,caption in enumerate(['追加前','調整後','同じ位置で照合']):
        x=40+533*i
        label(d,x,834,caption,22,INK,'b')
        segments={}
        if i!=1:
            segments['Skin']=a['cheek_before']
        if i:
            segments['Changed']=a['cheek_after']
        plot(im,x,876,511,352,dict(segments=segments),(15,-17),25,1)
    label(d,40,1273,f"本人左の頬    最大変位 {float(r['max_shift']):.3f} mm　　隣接面角の最大 {float(r['before_max']):.2f}° → {float(r['after_max']):.2f}°",24,TEAL,'b')
    footer(im,d,'角度は画面の縦断に限らず、対象域全体で測定。小さな差は線幅より小さい。目頭に追加した面は解剖学的な同定をしていない。')
    im.save(media/(p+'-corner-cuts.png'))

if __name__=='__main__':
    media,data=map(Path,sys.argv[1:3])
    jobs=sys.argv[3:] or ['corner','paired','reference']
    for p in SUBJECTS:
        if 'corner' in jobs:
            medial(media,data,p)
        if 'paired' in jobs:
            shared(media,data,p)
    if 'reference' in jobs:
        onset(media/'corner',media/'corner',data/'corner')
    print('PLATES',','.join(jobs))
