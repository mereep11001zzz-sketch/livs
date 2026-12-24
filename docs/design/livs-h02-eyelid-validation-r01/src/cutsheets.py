"""Section drawings and time plots made only from reopened Blender measurements."""
from plates import *
import gzip

STYLE={
    'Orbit':('#a4703e',3,'眼窩'), 'Globe':('#387eab',3,'眼球'),
    'Pad':('#d69527',3,'支持脂肪'), 'Lift':('#ba4e40',2,'挙筋側'),
    'UpperPlate':(TEAL,2,'瞼板'), 'LowerPlate':(TEAL,2,'瞼板'),
    'Medial':('#8c5b9e',3,'眼角'), 'Lateral':('#8c5b9e',3,'眼角'),
    'Skin':(INK,4,'皮膚')
}
NAMES={'base':'中立','mono':'全面被覆','partial':'部分被覆','wide':'広幅','narrow':'狭幅','mix':'複合','fan':'扇形','one':'左のみ'}
FOLD_COL='#cf482d'
HIT_COL='#047769'
GRID='#e8eae6'

@lru_cache(6)
def section(data,p,key):
    return json.loads(gzip.decompress((data/'sections'/(p+'-'+key+'.json.gz')).read_bytes()))

def legend(d,x,y,step):
    for k in ('Skin','Globe','UpperPlate','Lift','Pad','Medial','Orbit'):
        col,_,title=STYLE[k]
        d.line((x,y+10,x+36,y+10),fill=col,width=5)
        label(d,x+46,y,title,20,MUTED)
        x+=step

def plot(im,x,y,w,h,r,centre,scale,step,mark=None,lateral=None):
    # Identical x/y scale with a separate raster clip box for each panel.
    factor=2
    tile=Image.new('RGB',(w*factor,h*factor),'#fffcf8')
    d=ImageDraw.Draw(tile)
    def P(X,Y):
        return (round(factor*(w*.5+(X-centre[0])*scale)),round(factor*(h*.5-(Y-centre[1])*scale)))
    def line(a,b,c,width):
        d.line((P(*a),P(*b)),fill=c,width=width*factor)
    for i in range(-80//step,80//step+1):
        v=i*step
        c=LINE if i==0 else GRID
        line((v,-90),(v,90),c,1)
        line((-90,v),(90,v),c,1)
    if lateral:
        for v in lateral:
            for j in range(-33,34,3):
                line((v,j),(v,j+1.6),'#87a49e',1)
    for kind,(color,width,_) in STYLE.items():
        for tag,segments in r['segments'].items():
            if tag.split('.')[0]!=kind:
                continue
            for a,b in segments:
                line(a,b,color,width)
    if mark:
        a,f,z=map(float,(mark['anterior_hit'],mark['anterior_fold'],mark['z_fold']))
        occluded=not int(mark['visible'])
        def dot(dx,dy,r,fill,stroke):
            A,B=P(dx,dy)
            k=r*factor
            d.ellipse((A-k,B-k,A+k,B+k),fill=fill,outline=stroke,width=2*factor)
        line((a,z),(55,z),HIT_COL,2)
        if occluded:
            for v in np.arange(f,a,.15):
                line((v,z),(min(a,v+.06),z),FOLD_COL,2)
            dot(a,z,6,HIT_COL,PURE)
        dot(f,z,7,FOLD_COL if occluded else HIT_COL,PURE)
    im.paste(tile.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    d=ImageDraw.Draw(im)
    d.rectangle((x,y,x+w-1,y+h-1),outline=LINE,width=1)

def sheet(data,p,out):
    base=section(data,p,'base')
    im,d=page(1660,1660,'08   /   SECTION',p+'　眼窩から皮膚までの断面',
        '上段は本人左眼の縦断。右が顔の前、上が頭頂側。下段は両眼の水平断。方眼は設計5 mm角、各図の縦横は同じ倍率。')
    legend(d,50,180,215)
    stations=[('20','目頭寄り'),('50','中央'),('80','目尻寄り')]
    for j,(key,text) in enumerate(stations):
        sec=base['1/L'+key]
        x=40+534*j
        label(d,x,239,text+'   '+key+' %',24,INK,'b')
        label(d,x+510,241,f"x {sec['plane_mm']:+.2f}",20,MUTED,'m','rt')
        plot(im,x,282,510,556,sec,(0,4),8.9,5)
    label(d,40,883,'両眼の水平断    z = +0.001 mm',24,INK,'b')
    label(d,1616,885,'上が前方　破線は左右の縦断位置',21,MUTED,'r','rt')
    cut=[base['1/'+side+key]['plane_mm'] for side in ('R','L') for key,_ in stations]
    plot(im,40,931,1580,630,base['1/horizontal'],(0,-3),9.55,5,lateral=cut)
    footer(im,d,'実原本の四辺形を固定対角で分割し平面と交差。眉毛・睫毛は除外。深部の配置と形、支持層間の距離は作図上の仮説。')
    im.save(out/(p+'-sections.png'))
    im,d=page(1556,1710,'09   /   OCCLUSION',p+'　折れの形と正面からの見え方',
        '本人左眼の上瞼を同じ位置で比較。右が顔の前。方眼は設計1 mm角。緑の線は正面の視線、緑点は最前面、赤点は隠れた折れ。')
    index={(r['case'],r['t_pct']):r for r in table(data/'width-curves.csv') if r['subject']==p and r['side']=='L'}
    for i,key in enumerate(['base','partial','mono']):
        for j,(pc,loc) in enumerate(stations):
            row=index[key,pc]
            sec=section(data,p,key)['1/L'+pc]
            x,y=40+498*j,196+i*478
            label(d,x,y,f'{NAMES[key]}   /   {loc}   {pc} %',24,INK,'b')
            z=float(index['base',pc]['z_margin'])
            f=float(index['base',pc]['anterior_fold'])
            plot(im,x,y+44,478,334,sec,(f+.65,z+1.92),41,1,row)
            text='正面  '+(f"{float(row['visible_mm']):.2f} mm" if row['visible_mm'] else '非可視')
            label(d,x+2,y+396,text,20,HIT_COL if row['visible_mm'] else BRICK,'b')
            label(d,x+475,y+396,f"断面経路  {float(row['section_arc_mm']):.2f} mm",20,MUTED,'r','rt')
    footer(im,d,'黒が皮膚、青が眼球、青緑が瞼板、朱の細線が支持。正面幅は後縁からの縦の投影差。経路は表面に沿う折れまでの長さ。')
    im.save(out/(p+'-cover.png'))
    im,d=page(1640,1332,'10   /   CONTACT',p+'　閉じる瞼と視線追従',
        '本人左眼中央。上下瞼と眼球の関係を同じ縦断で比較。右が顔の前、上が頭頂側。方眼は設計2 mm角。')
    legend(d,44,179,214)
    rows=table(data/'scene'/(p+'-base-times.csv'))
    for i,(frame,title) in enumerate([(1,'中立'),(12,'閉じる途中'),(14,'閉眼'),(37,'上方へ'),(63,'下方へ'),(14,'複合入力で閉眼')]):
        key='mix' if i==5 else 'base'
        cut=section(data,p,key)[str(frame)+'/L50']
        x,y=40+i%3*526,230+i//3*508
        row=next(k for k in rows if float(k['frame'])==frame)
        label(d,x,y,title,24,INK,'b')
        label(d,x+506,y,f'f{frame:02d}   blink {float(row["closure"]):.2f}',19,MUTED,'m','rt')
        plot(im,x,y+38,506,442,cut,(10,0),14.8,2)
    footer(im,d,'瞼の変形は形状キー、視線は眼球の回転。青は球面断面。中央の閉眼だけで全眼瞼の接触を判断せず、全縁の距離も別に計測。')
    im.save(out/(p+'-contact.png'))

def axes(d,x,y,w,h,xlim,ylim,xt,yt):
    def P(i,v):
        return round(x+(i-xlim[0])/(xlim[1]-xlim[0])*w),round(y+h-(v-ylim[0])/(ylim[1]-ylim[0])*h)
    d.rectangle((x,y,x+w,y+h),fill='#fffcf8')
    for i in xt:
        u,_=P(i,0)
        d.line((u,y,u,y+h),fill=LINE if i in (20,50,80) else GRID,width=2)
        label(d,u,y+h+10,str(i),17,MUTED,'m','mt')
    for v in yt:
        _,b=P(xlim[0],v)
        d.line((x,b,x+w,b),fill=LINE if v==0 else GRID,width=2)
        label(d,x-9,b,str(v),17,MUTED,'m','rm')
    d.rectangle((x,y,x+w,y+h),outline=LINE,width=2)
    return P

def widths(data,out,p):
    recs=[r for r in table(data/'width-curves.csv') if r['subject']==p]
    colors={'base':INK,'narrow':'#557fab','wide':BRICK,'fan':TEAL,'partial':'#916ba1','mono':'#be882d'}
    im,d=page(1530,1400,'11   /   PROFILE',p+'　ひだの幅は一連の曲線で読む',
        '横軸は目頭からの割合（%）。上段は正面に見える幅、下段は折れに向かう視線を遮る深さ。縦軸はともに設計mm。')
    for i,key in enumerate(colors):
        x=70+236*i
        d.line((x,193,x+42,193),fill=colors[key],width=5)
        label(d,x+54,181,NAMES[key],22,INK,'b')
    for j,s in enumerate(('R','L')):
        x=88+j*738
        for k,(column,title,ylim,yt) in enumerate([('visible_mm','正面投影幅',(0,6),range(7)),
                                                  ('occlusion','視線の遮蔽深さ',(-.15,4),range(5))]):
            y=294+474*k
            label(d,x-1,y-54,('本人右眼     ' if not j else '本人左眼     ')+title,23,INK,'b')
            P=axes(d,x,y,633,325,(20,80),ylim,range(20,81,10),yt)
            cases=['narrow','wide','fan','base'] if not k else ['base','mono','partial']
            for rec in cases:
                r=[r for r in recs if r['side']==s and r['case']==rec]
                assert len(r)==61
                points=[P(int(v['t_pct']),float(v[column])) for v in r]
                assert max(float(v[column]) for v in r)<=ylim[1]
                d.line(points,fill=colors[rec],width=4,joint='curve')
                for a,b in points[::30]:
                    d.ellipse((a-6,b-6,a+6,b+6),fill=colors[rec],outline=IVORY,width=2)
        for k,rec in enumerate(('base','partial','mono')):
            y=1154+k*49
            rs=[int(r['t_pct']) for r in recs if r['case']==rec and r['side']==s and r['visible']=='1']
            label(d,x,y,NAMES[rec],21,INK,'b')
            d.rectangle((x+144,y+1,x+490,y+18),fill='#d9d7d1')
            for n in rs:
                d.rectangle((x+144+round((n-20)*346/61),y+1,x+144+round((n-19)*346/61),y+18),fill=colors[rec])
            label(d,x+632,y,f'{len(rs):2d} / 61',19,MUTED,'m','rt')
    footer(im,d,'下の帯の着色部分だけが可視。遮蔽が0.02 mmを超える点は正面幅が未観測。灰色の部分に幅0を代入しない。')
    im.save(out/(p+'-width.png'))

def track(data,out):
    im,d=page(1620,1500,'12   /   TIMING','瞬きと視線で上下瞼がどう動くか',
        '横軸は24 fpsのフレーム。実原本で整数・半フレームと駆動キー時刻を評価。左右欄はそれぞれの本人左眼。')
    tracks=[('上下の瞼縁の高さ　設計mm',(-12,12),range(-10,11,5),[('upper_L','上瞼',TEAL),('lower_L','下瞼',BRICK)]),
            ('眼球の向き　度',(-20,20),range(-20,21,10),[('yaw_deg','水平',INK),('pitch_deg','上下','#617cb8')]),
            ('両眼の最小隙間　設計mm',(.07,.10),[.07,.08,.09,.10],[('min_globe_mm','皮膚と解析球',TEAL)])]
    for j,p in enumerate(SUBJECTS):
        rows=table(data/'scene'/(p+'-base-times.csv'))
        x=108+j*772
        label(d,x,188,p,28,INK,'b')
        for k,(title,bounds,ticks,series) in enumerate(tracks):
            y=302+k*391
            label(d,x,y-57,title,23,INK,'b')
            P=axes(d,x,y,665,278,(1,96),bounds,[1,14,25,37,52,63,76,82,96],ticks)
            for n,(field,tag,color) in enumerate(series):
                v=x+450+128*n
                d.line((v,y-45,v+26,y-45),fill=color,width=4)
                label(d,v+38,y-55,tag,20,MUTED)
                curve=[P(float(r['frame']),float(r[field])) for r in rows]
                assert all(y<=b<=y+278 for _,b in curve)
                d.line(curve,fill=color,width=4,joint='curve')
                for i in (1,12,14,37,63,96):
                    a,b=next(pos for pos,r in zip(curve,rows) if float(r['frame'])==i)
                    d.ellipse((a-6,b-6,a+6,b+6),fill=color,outline=IVORY,width=2)
    footer(im,d,'縁の高さは評価済みメッシュ、目標角度と実回転の差は台帳へ分離。最下段は0付近を拡大。中間時刻を含む標本検査で全時刻の保証はない。')
    im.save(out/'tracking.png')

if __name__=='__main__':
    data,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    for who in SUBJECTS:
        if 'skip-sections' not in sys.argv:
            sheet(data,who,out)
        widths(data,out,who)
    track(data,out)
