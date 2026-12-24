"""Measured sections and conditional placements. Labels retain each plane's frame and coordinate system."""
from layout import DV, PEOPLE, NAMES, HEIGHT, t, prose, note, v, grid, figure, table, studio
from plots import load, rows, curves, cut


def pick(items,**criteria):
    matching=[q for q in items if all(q[k]==v for k,v in criteria.items())]
    assert len(matching)==1,criteria
    return matching[0]


def data(b,path):
    b.track(path,'data')
    return load(path) if path.suffix=='.json' else rows(path)


def contour(b,pid,key,title,**settings):
    root=DV/pid/b.rev
    frame=settings.get('frame',1)
    for rev in [b.rev]+([settings['compare']] if settings.get('compare') else []):
        for ext in ('json','npz'):
            b.track(DV/pid/rev/'measure'/f'sections-{frame}.{ext}','data')
        b.track(DV/pid/rev/'measure/dimensions.json','data')
    for opt,src in [('points','internal/sections/crossings.csv'),('chord','measure/local/anchor-chords.csv'),
                    ('eye','internal/eye-sections.csv'),('eye','internal/eye-sections.npz')]:
        if settings.get(opt):
            b.track(root/src,'data')
    return cut(pid,b.rev,key,title,**settings)


def measurements(b):
    m,f=PEOPLE
    info={}
    title='MEASURE　　／　　断面と寸法'
    for s in PEOPLE:
        d=data(b,DV/s/b.rev/'measure/dimensions.json')
        assert d['study_sha256']==studio(s,b.rev)[1]['blend_sha256']
        info[s]=d['frames']['1']
    vals=[]
    for label,how,digits in [
        ('身長　mm',lambda d:d['bands']['full']['z_mm'],0),
        ('頭頂から顎の高低差　mm',lambda d:d['vertical_chin_to_vertex_mm'],1),
        ('身長 ÷ 頭の高低差',lambda d:d['heads'],2),
        ('体表の全幅　mm',lambda d:d['bands']['full']['x_mm'],1),
        ('体表の全奥行き　mm',lambda d:d['bands']['full']['y_mm'],1),
        ('体表面積　m²',lambda d:d['area_cm2']/10000,3),
        ('体表が囲む体積　L',lambda d:d['signed_volume_cm3']/1000,3),
        ('5 mm ごとの積分　L',lambda d:d['independent_quadrature']['volume_cm3']/1000,3),
        ('積分との差　%',lambda d:d['independent_quadrature']['relative_delta_pct'],4)
    ]:
        vals.append([label,*[f'{how(info[s]):,.{digits}f}' for s in PEOPLE]])
    guide=prose('<h3>原本を開き直して測る</h3>',
          t('自然立位は各 182 面、A ポーズは各 35 面。身体を構成する三角形と平面の交線をつなぎ、輪郭ごとに記録。腕や両脚のように複数の輪郭が交わる場合も残した。'),
          t('全幅と全奥行きには手足を含む。眼球や下着は別物体で、表の体表面積・体積には加えていない。体積は外形の検算に用いた。体重や組織組成は求めていない。'),
          note('図の読み方','緑は指定した点を囲む輪郭、灰色は同じ平面のほかの輪郭。点を置かない断面では全輪郭を緑で表示。右下に選択した輪郭の幅 × 奥行きを mm で記した。'))
    b.add('cuts',title,'何を測った寸法かを確かめる','測定対象は灰色の体表　／　立位　／　左右の手足を含む',
          grid([prose(table(['立位','M01','F01'],vals,'metrics',(0,2,6))),guide],'1.06fr 1fr',gap=42),
          '縦と横の倍率は各断面内で同じ。図ごとに縮尺が違うため、下端の目盛で確認する。表示桁数と、設計上の確からしさは異なる。',
          'measure/dimensions.json　　／　　計 434 面　　断面の全座標と平面別の寸法を別途収録')
    head_plates(b)
    chest(b)
    for s in PEOPLE:
        limbs(b,s)
    centre(b)
    layers(b)


def head_plates(b):
    group='CP01–03　　／　　頭部・頸部'
    for pid in PEOPLE:
        g=[]
        h=HEIGHT[pid]
        for key,label,options in [
            ('S00','正中・頭部',dict(rect=(-116,h-332,197,h+9),subtitle='＋Y →　＋Z ↑')),
            ('H04','瞳と上下瞼',{}),('H06','頬骨弓と耳',{}),
            ('H08','鼻翼',{}),('H12','下顎角',{}),('H15','頸中央',dict(points=True))]:
            g.append(contour(b,pid,key,label,**options))
        b.add(pid+'-cuts',group,NAMES[pid]+'　頭蓋から首までの断面','正中以外は水平面　／　画面の右が本人の右、上が前',
              grid(g,3,2,gap=11),
              '耳が輪郭に入る高さでは頭蓋の幅より大きくなる。頸中央の点は提案した内部経路との交点。上からの視野とは分けて読む。',
              pid+'　　S00 は頭部の範囲を抜粋　　／　　H04・06・08・12・15 は同じ立位の各高さ')
    items=[]
    for pid in PEOPLE:
        root=DV/pid/b.rev/'internal'
        p=pick(data(b,root/'eye-sections.csv'),id='R_horizontal')
        z=float(p['mm'])
        items.append(contour(b,pid,'S_eye_R',pid+'　右眼の前後',rect=(58,z-59,182,z+59),
                             eye=True,grid=10,span=10,w=446,h=323,subtitle='＋Y →　＋Z ↑'))
    values=[]
    for pid in PEOPLE:
        info=data(b,DV/pid/b.rev/'internal/limits.json')
        x,y,ct_x,ct_y=info['eye_spans_mm']['R_comparison_only_mm']
        values.extend([[pid+' 造形',f'{x:.2f}',f'{y:.2f}'],[pid+' 参照',f'{ct_x:.2f}',f'{ct_y:.2f}']])
    notes=prose('<h3>眼球の大きさを読み違えない</h3>',
        t('緑は右の瞳を通る体表、青は同じ面の眼球メッシュ。表は眼球の三次元の最大幅と前後径。参照値には資料に記載された成人 CT 値を使った。'),
        table(['右眼','横径 mm','前後径 mm'],values,'metrics compact',(0,2)),
        note('構造上の未達','作画に合わせて横長に設計した。眼球の形は成人の寸法と大きく異なる。閉じたときの接触は未合格。眼窩の骨壁の成立も未検証。',True))
    b.add('eye-section',group,'瞼と眼球のすき間を断面で見る','横から見た本人右眼　／　緑が体表、青が眼球',
          grid([v(*items),notes],'1.03fr 1fr',gap=37),
          '眼球は別物体。静止時に面が交差しないことと、眼瞼の裏面が閉眼中も適切に沿うことは別の検査になる。',
          'internal/eye-sections.npz　＋　measure/sections-1.npz　　／　　S_eye_R　　成人 CT との比較は internal/limits.json')
    panels=[]
    for pid in PEOPLE:
        for k,name in [('H05','眼窩下縁'),('H08','鼻翼'),('H10','口裂')]:
            x=66 if k=='H05' else 49
            y=(142 if pid=='M01' else 127)+(9 if k!='H05' else 0)
            panels.append(contour(b,pid,k,pid+'　'+name,rect=(-x,y-34,x,y+35),span=10,grid=10,
                                   compare=f'r{b.n-1:02}' if b.n>=7 else 'r02',subtitle='顔の前方を抜粋'))
    b.add('facial-change',group,'前稿と重ねて変化の及んだ位置を見る','緑は今回の輪郭　／　橙の破線は前稿　／　全て同じ高さ',
          grid(panels,3,2),
          '上段は男性、下段は女性。重なって見えない破線は差が小さい箇所。局所の変位量は頂点の差分と投影方向の測定でも確認した。',
          'H05・H08・H10　　／　　断面位置と平面の軸が同じかを検査した後に重ねた　　各目盛 10 mm')


def chest(b):
    m,f=PEOPLE
    items=[]
    data_rows=[]
    for pid in PEOPLE:
        chords=data(b,DV/pid/b.rev/'measure/local/anchor-chords.csv')
        for frame,label in [(1,'立位'),(2,'A ポーズ')]:
            q=pick(chords,frame=str(frame),plane='T06')
            data_rows.append([pid+'　'+label,*[f"{float(q[k]):.1f}" for k in ('curve_width_mm','u_chord_mm')],
                              '両腕' if q['arms_in_center_loop']=='RL' else 'なし'])
            items.append(contour(b,pid,'T06',pid+'　'+label,frame=frame,chord=True,span=50,w=425,h=312,grid=50))
    notes=prose('<h3>輪郭全体の幅と中心を通る弦</h3>',
         t('体表の横断面が腕と一続きになる高さがある。男性の立位では胸だけの幅として読めない。橙線は指定原点から左右に進んで最初に当たる面を結んだ。','small'),
         table(['胸下部','全幅','弦','合流'],data_rows,'metrics compact',(0,)),
         note('弦にも限界がある','原点の位置次第で長さは変わる。原点は平面を決める設計点で、必ずしも身体の中心や解剖学的な胸幅の位置とは一致しない。',True))
    b.add('chord','CP04–06　　／　　肩・胸郭・横隔膜','胸の横断面に腕まで入る場合がある','T06　／　幅・弦は mm　／　各図の目盛 50 mm',
          grid([grid(items,2,2),notes],'1.88fr 1fr',gap=30),
          '男性の T06 は床上 1,249.98 mm。立位では約 1,246.6 mm、A ポーズでは約 1,258.0 mm から上で腕が合流する。',
          'measure/local/anchor-chords.csv　＋　arm-transitions.csv　　／　　肩から肘までの案を基準に接続を検査')
    for pid in PEOPLE:
        parts=[]
        for key,label in [('T02','肩関節'),('T05','胸郭'),('T07','上腹'),('T08','腰部'),('T11','骨盤'),('T12','股関節')]:
            parts.append(contour(b,pid,key,label,span=50,grid=50,points=True))
        b.add(pid+'-trunk','CP04–08　　／　　体幹',NAMES[pid]+'　肩、胸、腹、骨盤の断面','橙は主軸、青はその他の経路と平面の交点',
              grid(parts,3,2),
              '左右の輪郭が離れる帯と肩に近い合流帯を区別する。内部の点は設計経路を切った位置で、組織の断面積や占有幅を表さない。',
              pid+'　　internal/sections/crossings.csv　　／　　身体を横切る同じ平面で体表と経路を検査')


def limbs(b,pid):
    group=pid+'　　／　　四肢'
    parts=[]
    for key,tag,span in [('UA2_R','上腕中央',20),('FA2_R','前腕中央',20),('PA1_R','掌',10),
                         ('F_thumb_R_1','母指・第2区間',5),('F_index_R_1','示指・第2区間',5),('F_little_R_1','小指・第2区間',5)]:
        parts.append(contour(b,pid,key,tag,span=span,grid=span,selected=True,points=True))
    b.add(pid+'-arm-cuts',group,'右腕から指先へ　関節ごとに断面を読む','CP09–11　／　各部の局所軸に直交する面',
          grid(parts,3,2),
          '緑の輪郭は各区間の設計点を囲む。近くを通る他の指や胴の輪郭は灰色。見える幅と厚みは選んだ断面の軸に従う。',
          pid+'　　軸の向きと原点は sections-1.json　　／　　左右の区間を個別に記録')
    parts=[]
    for key,tag,span in [('TH2_R','大腿中央',20),('SH0_R','膝',20),('SH2_R','下腿',20),
                         ('FT3_R','足の中ほど',10),('D_1_R_1','母趾・第2区間',5),('D_2_R_1','第2趾・第2区間',5)]:
        parts.append(contour(b,pid,key,tag,span=span,grid=span,selected=True,points=True))
    b.add(pid+'-leg-cuts',group,'右脚から足趾へ　足弓をまたぐ面を確かめる','CP12–15　／　立位の局所断面',
          grid(parts,3,2),
          '膝、下腿、足は断面の向きが異なる。皮膚からの距離が取れても膝蓋骨やアキレス腱の幅、曲げたときの軌道は確定しない。',
          pid+'　　図中の幅と厚みは緑の輪郭全体　　／　　指趾の回転軸と荷重は未検証')
    parts=[]
    q=data(b,DV/pid/b.rev/'measure/local/foot-slices.csv')
    for key,tag in [('FT0_R','踵付近'),('FT3_R','足の中央'),('FT5_R','趾の基部付近'),('FT6_R','前足部')]:
        levels=[pick(q,plane=key,frame='1',z_mm=str(float(z))) for z in (3,9,16)] if b.n==9 else []
        parts.append(contour(b,pid,key,tag,rect=(-77,-80,77,36),span=20,grid=20,levels=levels,
                             subtitle='上が頭側　／　床付近' if levels else '床付近の抜粋'))
    data_rows=[]
    for k in range(7):
        line=['FT'+str(k)]
        for z in (3,9,16):
            r=pick(q,plane='FT'+str(k)+'_R',frame='1',z_mm=str(float(z)))
            val=r['material_u_mm']
            line.append(f"{float(val):.1f}" if val else '—')
        data_rows.append(line)
    notes=prose('<h3>高さ別の占有幅　mm</h3>',
          t('水平線が足の内側を通る区間だけを足した。指の間などの空白は含まない。横棒はその高さに区間がない場合。','small'),
          table(['右足','3 mm','9 mm','16 mm'],data_rows,'metrics compact'),
          note('足元だけを数える理由',(('左の FT4 と右の FT5 に頭部の輪郭が各1周増えた。' if pid=='M01' else '左の FT6 で頭部の輪郭が1周減った。')+'足の基準点を囲む輪郭は第8稿と一致。') if b.n==9 else '踵を通る面が胴や頭まで切る場合がある。ここでは足元だけに表示を限定した。',True))
    b.add(pid+'-sole',group,'足裏の輪郭を床からの高さ別に測る','FT0〜6　／　目盛は 20 mm　／　本人右足',
          grid([grid(parts,2,2),notes],'1.9fr 1fr',gap=26),
          '橙は床から 3・9・16 mm の実際の区間。空白では足を横切らない。上側は表示を切っている。接地圧や蹴り出しは未検証。' if b.n==9 else
          '各平面で床高を局所座標に変換した。踵が床から離れる動作、接地圧や筋肉の変形はこのモデルで判断できない。',
          pid+'　　measure/local/foot-slices.csv　　／　　足の前後 7 箇所 × 左右 × 床から 7 高度')


def centre(b):
    info=[]
    for pid in PEOPLE:
        d=DV/pid/b.rev/'internal'
        joints=data(b,d/'joint-clearance.csv')
        organs=data(b,d/'organ-inputs.csv')
        events=data(b,d/'sections/summary.json')
        paths=data(b,d/'path-clearance.csv')
        idx=data(b,d/'cp-index.csv')
        assert len(idx)==15 and not events['outside']
        info.append([len(joints),len(organs),len(paths),sum(int(q['n']) for q in paths),
                     events['planes_with_crossing'],events['events'],events['minimum_planar_edge_mm'],
                     events['lowest_segment_bound']['conditional_bound_mm']])
    items=[]
    for i,tag in enumerate(['関節などの中心案','内部配置の起点','内部経路の折れ線','経路の標本数','経路と交わる平面','平面との交点等',
                          '断面内の最小余裕 mm','経路の下限試算 mm']):
        items.append([tag,*[(f'{r[i]:,}' if i<6 else f'{r[i]:.3f}') for r in info]])
    notes=prose('<h3>位置と体積を区別する</h3>',
        t('自然立位の体表と内部経路を同じ平面で切った。線が直に面を横切る場合と、平面上に点や区間がある場合を区別して保存した。'),
        t('表の最小余裕は断面内で輪郭までの距離。経路の下限は三次元で、隣の標本までの距離や計測誤差を差し引いた保守的な試算。'),
        note('経路は太さを持たない','骨、神経、血管、気道などが通る道筋の一案。実際の組織の厚み、経路同士の干渉、呼吸や嚥下、関節運動は検査していない。',True))
    b.add('path','INTERIOR　　／　　内部配置','体表と内部の経路を同じ断面に置く','自然立位　／　経路と中心は設計案',
          grid([prose(table(['検査対象','M01','F01'],items,'metrics',(5,7))),notes],'1fr 1.15fr',gap=42),
          '標本と交点のうち体表外と判定したものは 0。下限は静止時の折れ線に対する値で、通せる管の太さとは異なる。',
          'internal/sections/summary.json　　／　　CP01〜15 の参照先と未検証項目は internal/cp-index.csv')


def layers(b):
    cases=[]
    for pid in PEOPLE:
        tab=data(b,DV/pid/b.rev/'internal/layer-sensitivity.csv')
        for tag,label in [('UA2_R','上腕後'),('T08','腹側'),('TH2_R','大腿前'),('SH2_R','下腿内側')]:
            q=pick(tab,section=tag,skin_scenario_mm='1.5')
            cases.append([pid+' '+label,*[f"{float(q[k]):.1f}" for k in
                       ('axis_to_body_mm','observed_SAT_median_mm','remaining_if_median_mm','remaining_if_max_mm')]])
    notes=prose('<h3>残りの距離を試算する</h3>',
          t('設計点から体表へ一本の線を引き、皮膚を仮に 1.5 mm とする。そこから一次資料の皮下脂肪厚を引く。表の中央と最大は参照標本の値。'),
          t('上腕は後方、大腿は前方、下腿は内側、腹は前方。部位によって測る方向が異なる。','small'),
          note('個人の組織厚は不明','資料の標本群と、この人物の姿勢や体格は一致しない。残った値を筋厚、骨の半径、内臓の深さと読み替えない。',True))
    b.add('layers','INTERIOR　　／　　組織厚の仮定','皮膚と皮下脂肪の厚みを変えると、いくら残るか','単位 mm　／　右上下肢と腹部',
          grid([prose(table(['部位','体表まで','脂肪中央','中央時残','最大時残'],cases,'metrics',(1,5)),
                     t('残り = 体表までの距離 − 皮膚の仮定 − 皮下脂肪の参照値','small muted')),notes],
               '1.45fr 1fr',gap=33),
          '台帳には皮膚を 0.8、1.5、2.2 mm とした全 24 条件を人物別に記載。皮下脂肪には資料の最小値も含めた。',
          'internal/layer-sensitivity.csv　　／　　AD14・AD22〜23・AD29・AD34〜35　　一次資料由来の範囲を参照')
