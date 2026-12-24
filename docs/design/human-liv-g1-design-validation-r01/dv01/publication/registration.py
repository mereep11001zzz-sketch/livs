"""Observed and estimated features. All coordinates refer to the original face crops."""
from layout import DV, figure, encode, grid, note, t, prose, table, load, rows, link
from optic import reg, FACE_N
from plots import Plot, HOT, TEAL, NAVY


def landmark_overlay(b,pid,rec,source):
    im = b.face(pid,'art') if source else b.shot(pid,'art_head')
    w,h = load(DV/'inputs.json')['checks']['people'][pid]['wh']
    g=Plot(w,h)
    cx,cy=reg(pid)[0]
    a,c,width,height=(0,0,w,h) if source else (cx+.5-FACE_N/2,cy+.5-FACE_N/2,FACE_N,FACE_N)
    assert im.size==((w,h) if source else (1000,1000))
    path='crop-'+pid+('-source' if source else '-render')
    g.items.append(f'<defs><clipPath id="{path}"><rect width="{w}" height="{h}"/></clipPath></defs>')
    g.items.append(f'<image href="{encode(im,maximum=1000)}" x="{a}" y="{c}" width="{width}" height="{height}" clip-path="url(#{path})"/>')
    for r in rec:
        if r['status'] not in ('registration','compared'):continue
        est=r['visibility']=='estimate_visible'
        flags=r['status']=='registration'
        x,y,u,v=[float(r[k])+.5 for k in ['source_x','source_y','render_u','render_v']]
        if not source and not flags:
            gray='#fff' if r['within_read_interval']=='True' else '#ffd892'
            g.line(x,y,u,v,'#fbfaf5',2.4)
            g.line(x,y,u,v,HOT,1.1)
        px,py=(x,y) if source else (u,v)
        if est:
            size=3.4
            g.curve([(px,py-size),(px+size,py),(px,py+size),(px-size,py)],'#fff',1.05,
                    closed=True,fill=HOT)
        else:
            g.point(px,py,2.6 if flags else 2.45,NAVY if flags else TEAL,'#fff')
        if not source and not flags:
            g.point(x,y,1.05,gray,HOT)
    return g.finish()


def landmarks(b,pid):
    root=DV/pid/b.rev
    for name in ('render-points.json','comparison/face.csv','comparison/face-ratios.csv'):
        b.track(root/name,'data')
    plotted=rows(root/'comparison/face.csv')
    values=rows(root/'comparison/face-ratios.csv')
    thresholds=DV/'views'/b.rev/'face-reading-widths.csv'
    b.track(thresholds,'data')
    sens=[q for q in rows(thresholds) if q['person']==pid and q['revision']==b.rev and q['group']=='all']
    assert len(sens)==3
    ratio=[]
    for key,label in [('eye_open_screen_left','左眼の開き'),('eye_open_screen_right','右眼の開き'),
            ('inner_canthi','目頭の間'),('nose_width','鼻翼の幅'),('mouth_width','口角の間'),
            ('cheek_width','頬の幅'),('jaw_turn_width','顎の曲がり幅')]:
        d=next(q for q in values if q['metric']==key)
        ratio.append([label,*[f"{float(d[k]):.3f}" for k in ('ratio_to_pupil_spacing','render_ratio')]])
    notes=prose('<h3>瞳孔間の距離を 1 とした比</h3>',table(['画面上の形','原画','立体'],ratio,'metrics compact'),
        t('左右は画面。目の開きは同じ側の上下瞼の点の距離。頬や顎には推定を含む。','small muted'),
        note('読取幅で件数が変わる',
            f"明瞭点と推定点を合わせた {sens[0]['count']} 点。原画の読取幅だけで {sens[0]['within']} 点、立体の読取幅を半分加えると {sens[1]['within']} 点、全て加えると {sens[2]['within']} 点が範囲内。"))
    parts=[figure(landmark_overlay(b,pid,plotted,s),label,extra) for s,label,extra in
           [(True,'採用原画','青は両瞳、緑は明瞭点、橙の菱形は推定点'),
            (False,'立体の初読','小さな白抜きの丸は原画の位置')]]
    b.add(pid+'-measure',pid+'　　／　　顔の対応点','原画の座標で顔の目印を追う','横・縦の差を別に評価　／　両瞳は位置合わせに使用',
        grid([*parts,notes],'1fr 1fr 1fr',gap=25),
        '同じ縮尺で二つの像を表示。線は原画の位置から立体で読み取った位置まで。原画の描線、陰影、隠れた部位には判断の幅がある。',
        pid+'　　'+link(b.ref(pid+'/'+b.rev+'/comparison/face.csv'),'点ごとの原画座標と初読')+
        '　　　／　　　'+link(b.ref(pid+'/'+b.rev+'/comparison/face-ratios.csv'),'比率と読取区間')+'　　　／　　　髪に隠れる点と未観測の点は除外')
