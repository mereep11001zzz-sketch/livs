"""Matched comparisons from unmodified camera output. No procedural substitutes for renders."""
from atlas import *
from cutsheets import section,legend,plot,NAMES

def projected(media,data):
    onset(media/'focus',media/'focus',data/'focus')
    for p in SUBJECTS:
        def matched(key,recipe='base'):
            return [(cap+k,media/sub/(p+'-'+recipe+'-'+key+'.png'))
                    for cap,sub in [('初回　','raw'),('仕上げ　','focus')]]
        items=[]
        for key,k in [('front','正面'),('detail','本人左眼の拡大'),('oblique','斜め'),('profile','側面'),('layers-only','内部支持')]:
            items+=matched(key)
        grid(media,p+'-finish.png','12   /   ANCHORS',p+'　眉と睫毛の仕上げ、眼窩の支持',
            '同じカメラ・照明・形・目線。上4段は眉と睫毛、下段は挙筋側と支持脂肪の修正。背景は局所面の外。',
            '皮膚と眼球、動作の入力は固定。外観と内部の評価は分離。目頭の影、眉の外輪郭、頬への面の移り方は要検討。',items,w=712,h=380)
        still=[]
        for key,k in [('front','正面'),('oblique','斜め'),('pose014','閉眼'),('pose037','視線上方'),('pose063','視線下方')]:
            for tag,title in [('base','中立型'),('mono','全面被覆型')]:
                still.append((title+'　'+k,media/'focus'/(p+'-'+tag+'-'+key+'.png')))
        grid(media,p+'-blink.png','13   /   GAZE',p+'　開口と被覆で変わる見え方',
            '仕上げ版の同じ動作時刻。前方に出る上瞼と、虹彩の移動に伴う開口縁の追従を観察する。',
            '全面被覆型で閉じたときの線を検討し、上瞼だけを変更した比較を別図に掲載。視線は入力回転、瞳孔径はここでは一定。',still)
        support=table(data/'sections/pairs.csv')
        revised=table(data/'focus/sections/pairs.csv')
        im,d=page(1638,1242,p+'  /  L2',p+'　眼窩の縁に収める',
             '本人の左眼、中央の縦断。縦横は同倍率。右が顔の前、上が頭頂側。方眼は設計2 mm。フレーム1と14は別々に測定。')
        legend(d,45,183,221)
        for i,(frame,desc) in enumerate([(1,'中立'),(14,'閉眼')]):
            for j,(folder,ledger,caption) in enumerate([(data,support,'初回'),(data/'focus',revised,'支持の修正')]):
                x=40+792*j
                y=239+463*i
                station=section(folder,p,'base')[str(frame)+'/L50']
                r=next(r for r in ledger if (r['subject'],r['case'],r['side'],r['frame'])==(p,'base','L',str(frame)))
                err=sum(int(r[k]) for k in ('Orbit_Pad','Orbit_Lift'))
                label(d,x,y,caption+'　'+desc,25,INK,'b')
                label(d,x+760,y+3,'上縁との交差面対  '+str(err),20,BRICK if err else TEAL,'b','rt')
                plot(im,x,y+46,765,389,station,(8.5,15.5),17,2)
        footer(im,d,'数は同時刻の左眼全体での交差面対の合計。断面内の交点数とは異なる。緑と赤の端の接続部は別検査。')
        im.save(media/(p+'-supports.png'))

def covering(media,data):
    for p in SUBJECTS:
        values=[r for r in table(data/'partial/relief.csv') if r['person']==p and r['side']=='L']
        scans=[r for r in table(data/'partial/scan.csv') if r['person']==p and r['side']=='L']
        def score(key):
            return next(r for r in values if r['case']==key)
        frames=[]
        for key,title in [('detail','正面拡大'),('slope','下からの斜め'),('front','両眼の正面'),('oblique','両眼の斜め')]:
            for tag,name,folder in [('partial','初回','raw'),('taper','再分布','partial')]:
                row=score(tag)
                caption=f"{name}　{title}　露出 {row['visible']} / 61"
                frames.append((caption,media/folder/f'{p}-{tag}-{key}.png'))
        grid(media,p+'-hood.png','14   /   COVER',p+'　目頭から中央を覆い、目尻側に折れを残す',
             '上2段は本人左眼。E13 は同じ 0.48。入力の効き方を外側に向かって変えた。比較中は眉の土台と毛を固定。',
             '露出は正面から付着点に届く位置の数。目尻側の残り方、途中の谷、斜めからの開口は光と視点で変わる。',frames)
        im,d=page(1640,1492,p+'   /   COVER',p+'　埋もれた折れと、表面に残る谷',
             '本人左眼。上は目頭寄り20%、中央50%、外80%の実メッシュ縦断。右が顔の前、上が頭頂側。方眼は設計1 mm。')
        legend(d,45,177,220)
        for i,(key,name) in enumerate([('partial','初回'),('taper','再分布')]):
            for j,k in enumerate((20,50,80)):
                x=40+j*526
                y=230+i*406
                r=next(r for r in scans if r['case']==key and int(r['t_pct'])==k)
                a=section(data if not i else data/'partial',p,'partial')['1/L'+str(k)]
                label(d,x,y,f'{name}　{k} %',23,INK,'b')
                text='露出' if int(r['visible']) else '遮蔽'
                label(d,x+502,y+2,text+f"　谷 {float(r['outer_dip_mm']):.3f} mm",21,MUTED,'r','rt')
                zc=next(rr for rr in scans if rr['case']=='partial' and int(rr['t_pct'])==k)
                plot(im,x,y+44,505,336,a,(float(zc['anterior_hit'])-.3,float(zc['z_margin'])+2.9),35,1,r)
        label(d,42,1052,'折れ付近の谷の深さ　/　設計mm',23,INK,'b')
        for j,(key,col,text) in enumerate([('partial',BRICK,'初回'),('taper',TEAL,'再分布'),('mono','#47799b','全面被覆')]):
            label(d,780+j*234,1053,text,21,col,'b')
        vals=[float(r['outer_dip_mm']) for r in scans if r['case']!='base']
        top=math.ceil(max(vals)*2)/2
        def xy(x,y):
            return 124+24*(x-20),1344-round(223*y/top)
        for f in np.linspace(0,top,5):
            X,Y=xy(20,f)
            d.line((X,Y,X+1440,Y),fill=LINE,width=2)
            label(d,110,Y,f'{f:.2f}',19,MUTED,'m','rm')
        for k in range(20,81,10):
            X,Y=xy(k,0)
            label(d,X,Y+18,f'{k}%',19,MUTED,'m','mt')
        for key,col in [('partial',BRICK),('taper',TEAL),('mono','#47799b')]:
            seq=[xy(int(r['t_pct']),float(r['outer_dip_mm'])) for r in scans if r['case']==key]
            d.line(seq,fill=col,width=4,joint='curve')
        footer(im,d,'赤丸は皮膚の下の付着点、緑は見えている面。横軸は目頭からの位置。谷は前面の深さと上下0.5 mmの平均との差の最大値。')
        im.save(media/(p+'-hood-cuts.png'))

def blink(media,data):
    measures=table(data/'glide/interval.csv')
    for p in SUBJECTS:
        images=[]
        for t in (11,12,13,14,17,20):
            for key,name,folder in (('focus','初回','release/before'),('release','終盤だけ','release/after'),('glide','早く解放','glide')):
                r=next(x for x in measures if x['subject']==p and int(x['frame'])==t and x['side']=='L' and x['trial']==key)
                if key=='focus' and t in (12,14):
                    folder='focus'
                caption=f"f{t}　{name}　{float(r['median']):+.3f} mm"
                images.append((caption,media/folder/(p+f'-mono-pose{t:03d}.png')))
        grid(media,p+'-interval.png','15   /   BLINK',p+'　閉眼へ向かう皮膚の戻り',
             '全面被覆型。左から仕上げ版、閉眼終盤で解放、早い時点から解放。下2段は再開眼の途中。元の開口縁、睫毛と眼球は同じ。',
             '数値は本人左眼の折れ付近で計測した、表面に見える谷の深さの中央値。影を含む見た目と分けて読む。',images,cols=3,w=568,h=270)
        im,d=page(1660,1520,p+'   /   MOTION',p+'　同じ断面で追う上瞼の折れ',
                  '本人左眼、中央の縦断。右が顔の前、方眼は設計1 mm。開口の縁を固定し、上瞼が眼窩へ戻る区間を比較。')
        legend(d,46,178,225)
        for i,t in enumerate((12,14)):
            for j,(key,cap) in enumerate([('focus','初回'),('release','終盤だけ'),('glide','早く解放')]):
                x,y=40+535*j,238+436*i
                label(d,x,y,f'f{t}    {cap}',24,INK,'b')
                r=section(data/key,p,'mono')[str(t)+'/L50']
                plot(im,x,y+42,512,360,r,(16.7,3.6 if t==12 else .4),30,1)
        label(d,40,1123,'開閉途中の谷の深さ　/　本人左眼の61断面の中央値（設計mm）',24,INK,'b')
        for j,t in enumerate([1,11,12,13,14,17,20,96]):
            x=257+170*j
            label(d,x,1189,'f%02d'%t,21,MUTED,'m','mt')
            for i,(k,caption,col) in enumerate([('focus','初回',BRICK),('release','終盤だけ',INK),('glide','早く解放',TEAL)]):
                y=1243+61*i
                if j==0:
                    label(d,43,y,caption,22,col,'b')
                val=next(float(r['median']) for r in measures if r['subject']==p and r['frame']==str(t) and r['side']=='L' and r['trial']==k)
                label(d,x,y,f'{val:+.3f}',21,col,'m','mt')
                d.line((x-60,y+30,x+60,y+30),fill=LINE,width=3)
                d.line((x-60,y+30,x-60+min(120,240*max(val,0)),y+30),fill=col,width=4)
        footer(im,d,'計測窓は3案共通。谷の値は画素濃度を含まない。小さな負値は平らな面の反対側への丸み。完全な閉眼時に後2案は同じ形。')
        im.save(media/(p+'-interval-cuts.png'))

def moving(media,data):
    for p in SUBJECTS:
        base={r['frame']:r for r in table(data/'scene'/(p+'-base-times.csv'))}
        items=[]
        for t,title in [(1,'開眼'),(12,'閉じる途中'),(14,'閉眼'),(37,'視線が上方'),(63,'視線が下方'),(96,'復帰')]:
            r=base[str(float(t))]
            for rec in ('base','mono','mix'):
                row=table(data/'scene'/(p+'-'+rec+'-times.csv'))
                q=next(x for x in row if x['frame']==str(float(t)))
                assert all(q[k]==r[k] for k in ('closure','yaw_deg','pitch_deg'))
                items.append((f'f{t:02d}　{NAMES[rec]}　{title}',media/'raw'/f'{p}-{rec}-pose{t:03d}.png'))
        grid(media,p+'-synchronous.png','16   /   D09',p+'　同じ時刻、異なる編集状態',
             '初回原本。左から元の形・全面被覆・複合。上からの6状態で開閉率と眼球の回転角、倍率、露出を一致。',
             '試験動作のあと、元の形と視線へ復帰。画像は各原本の実フレーム。三列を別個体へ置き換えていない。',items,cols=3,w=532,h=253)

def preview(media,data):
    out=media/'preview'
    rows=[]
    for p in SUBJECTS:
        tiles=[]
        for rec in ('base','mono','mix'):
            for tag in (['001','014','037','oblique'] if rec=='mix' else ['001','014','037']):
                quick=out/f'{p}-{rec}-quick-{tag}.png'
                fine=out/f'{p}-{rec}-fine-oblique.png' if tag=='oblique' else media/'raw'/f'{p}-{rec}-pose{tag}.png'
                a,b=rgb(quick),rgb(fine)
                meas=diff(a,b)
                rows.append(dict(subject=p,case=rec,frame=37 if tag=='oblique' else int(tag),
                                 view='oblique' if tag=='oblique' else 'front',quick=quick.name,fine=fine.name,
                                 quick_rgb=sha(a),fine_rgb=sha(b),**meas))
                if (rec,tag) in [('base','001'),('mono','014'),('mix','037'),('mix','oblique')]:
                    label0=NAMES[rec]+'　'+('斜め f37' if tag=='oblique' else 'f'+str(int(tag)))
                    v=np.abs(a.astype('i')-b)
                    delta=Image.fromarray(np.uint8(np.minimum(255,v*5)))
                    tiles.extend([(label0+'　軽量',quick),(label0+'　高精度',fine),
                                  (f"差を5倍　平均 {meas['mae_rgb']:.3f} / 255",delta)])
        grid(media,p+'-preview.png','17   /   D10',p+'　プレビューから高精度へ',
             '左は周方向128点、中央は256点。右は8 bit RGB絶対差を5倍で表示し、255で打ち切り。右上の数値は増幅前の平均。',
             '同じカメラ、光、乱数、12サンプル。レイの経路差やノイズも含む。輪郭と接触は3D測定で比較。',tiles,cols=3,w=518,h=246)
    assert len(rows)==20
    write(data/'preview/pixels.csv',rows)
    print('PREVIEW',len(rows),'min MAE',min(r['mae_rgb'] for r in rows),'max',max(r['mae_rgb'] for r in rows))

if __name__=='__main__':
    media,data=map(Path,sys.argv[1:3])
    steps={'focus':projected,'partial':covering,'blink':blink,'motion':moving,'preview':preview}
    for job in sys.argv[3:] or list(steps):
        steps[job](media,data)
        print('SHEETS',job,flush=True)
