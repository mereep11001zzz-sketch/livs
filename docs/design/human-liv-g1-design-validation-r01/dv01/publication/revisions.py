"""Local studies and the matched-plane counterexample in DV01-07."""
import numpy as np
from layout import DV, Image, table, link, img, grid, figure, note, t, prose, v
from plots import rows, load, Plot, TEAL, HOT, INK, SUB, NAVY, CELL, curves


def evidence(b,path):
    b.track(path,'data')
    return rows(path)


def final_faces(b,pid):
    assert b.rev=='r07'
    male=pid=='M01'
    title=pid+'　　／　　曲面の試作'
    tag='orbit-study-r07' if male else 'alar-study-r07'
    root=DV/pid/tag
    base='R06' if male else 'base'
    chosen='B' if male else 'D'
    tests=[base,'A','B','C','D']
    progression=[]
    if male:
        cams=[('front','正面'),('cross','右前 35°'),('mirror','反転光')]
        styles=['下瞼の下にもう一段の明線が出る位置を見る',
                '眼窩の形を残して頬骨の支えを外側で高くした。B は二段目が弱まり、D は瞳の下から目頭までの陰が太くつながる。']
    else:
        cams=[('s-alar','正面'),('cm-oblique','斜め下')]
        styles=['鼻翼の折り返しが頬へ消える位置を見る',
                '上は保存材質、下は単一材の反転光。A と B は鼻孔の外に深い縦の陰ができ、C は上側に長い弧が残る。D は高さごとに面の接線を変えた。']
    for camera,condition in cams:
        for variant in tests:
            file=root/variant/(camera+'.png')
            b.track(file,'trial')
            label='第6稿' if variant==base else ('試作 '+variant)
            if variant==chosen:
                label='<strong>'+label+'　→　第7稿</strong>'
            progression.append(figure(img(Image.open(file),pid+'　'+variant+'　'+condition),label,condition))
    b.track(root/'README.md','decision')
    b.add(pid+'-trial',title,styles[0],'同じ局所カメラで一度に一つの曲面を変える',
          grid(progression,5,len(cams),gap=12),styles[1],
          pid+'　　第6稿と局所試作 A〜D　　／　　'+link(b.ref(pid+'/'+tag+'/README.md'),'選択と副作用の記録'))
    if male:
        male_lid(b,root)
    else:
        female_nose(b,root)
        fixed_plate(b)
        cheek(b)


def male_lid(b,root):
    b.track(root/'common.json','data')
    d=load(root/'common.json')
    profiles=evidence(b,DV/'qa/section-profile-r07.csv')
    vals=[]
    for rev,label in [('original','原画'),('r06','第6稿'),('r07','第7稿')]:
        left,right=[str(d[rev]['eye_bands']['0'][key]['min_row_169_177']) for key in ('106','188')]
        slope=[f"{float(q['lower_lid_max_step_mm']):.3f}" for q in profiles
               if q['revision']==rev and q['person']=='M01']
        vals.append([label,left,right,' / '.join(slope) if slope else '—'])
    notes=prose('<h3>目の下を一度だけ返す</h3>',
        t('青が試作 B。第6稿では瞳から下へ約 16 mm で急に前へせり出していた。頬へ移る角度を徐々に変え、下瞼の白い帯を弱めた。'),
        table(['資料','左 v','右 v','前後差 mm'],vals,'metrics compact',(2,)),
        t('v は原画の列 106、188 の周囲 7 px、行 169〜177 の最暗行。横に 1 px ずらすと原画の右だけ 174 になる場合がある。','small muted'),
        t('右端は瞳の中心を通る縦断。瞳の下 10〜24 mm で高さ 1 mm ごとに測り、隣り合う前後差の最大を画面左 / 右に記した。','small muted'),
        note('どこが未解決か','D は陰の高さが原画に近くても、斜めで目袋のように読めた。B でも原画より陰が上に残る。陰が薄いことだけでは眼瞼と頬のつながりを確定できない。',True))
    b.add('M01-orbit','M01　　／　　計測','瞳の下から頬骨への移り方を比べる','左図は本人右の試作　／　表は両眼の共通撮影',
          grid([b.figure_file(root/'profiles.png','目の下の試作の前後量と傾斜'),notes],'1.61fr 1fr',gap=31),
          'Y 方向だけを編集した 17,846 点。左右の眼球、眼裂と眉の位置を維持。図の厚みはモデルの体表を通る距離で、組織の厚みは未測定。',
          'M01　　orbit-study-r07/common.json　　／　　qa/section-profile-r07.csv　　表の画面左は本人右')


def female_nose(b,root):
    values=[]
    for rev,suffix in [('第6稿','-r06'),('第7稿','')]:
        data=evidence(b,DV/'F01'/('alar-profile'+suffix+'.csv'))
        for vrow in (207,209):
            d=[next(q for q in data if q['view']=='art_head' and float(q['row'])==vrow and q['anatomical']==a)
                 for a in 'RL']
            values.append([rev,str(vrow),*[f"{float(q['fall30_horizontal_px']):.2f}" for q in d]])
    notes=prose('<h3>鼻孔と小鼻の外を分ける</h3>',
        t('赤が試作 D。傾きの頂点が内に寄り、その後、頬に向かって緩やかになる。正面像で鼻孔の外側に短い薄い陰が戻った。'),
        table(['資料','行 v','左 px','右 px'],values,'metrics compact',(2,3)),
        t('各行で最も急な位置から、外へ 30° の傾きに戻るまでの横幅。左右は画面。鼻翼の解剖学的な幅とは異なる。','small muted'),
        note('鼻孔はさらに掘らない','右下に向かう陰が、斜め下では鼻孔の陰につながる。鼻孔の外側の折れを強めるほど縦溝に見えるため、そこで止めた。',True))
    b.track(root/'validation.json','data')
    b.add('F01-ala','F01　　／　　計測','小鼻の丸みを保って、強く傾く区間を短くした','同じ原画角で読む　／　立位',
          grid([b.figure_file(root/'reportFinal/sections.png','前後量と傾斜、輝度と曲率の照合'),notes],
               '1.65fr 1fr',gap=32),
          'X と Y の 3,655 点を両姿勢で変更。最大変位 2.454 mm 未満。Z と鼻孔寄りの形を維持した。明るさの差は形状の差と分けて読む。',
          'F01　　alar-study-r07/reportFinal　　／　　alar-profile-r06.csv　　alar-profile.csv')


def fixed_plot(b,spec,checks,lines):
    # True scale along Y and Z, with two positions selected by each revision's anchor.
    g=Plot(800,594)
    xlo,xhi,zlo,zhi=129,149,1526,1552
    factor=15.8
    g.label(10,26,'本人右　縦断 S_ala_R',INK,20,bold=True)
    g.line(410,19,449,19,HOT,2.5,'6 4')
    g.label(459,25,'第6稿',HOT,17)
    g.line(563,19,602,19,TEAL,2.5)
    g.label(612,25,'第7稿',TEAL,17)
    g.line(10,41,790,41,CELL)
    for col,fx in enumerate(('r06','r07')):
        origin=58+396*col
        p,stored=curves('F01',fx)['S_ala_R']
        target=next(item for item in spec['figures'] if item['fixed_by']==fx and item['id']==p['id'])
        assert target['center']==p['center'] and p['u']==[0,1,0] and p['v']==[0,0,1]
        foreign=[lines[q['key']] for q in target['curves']]
        both={fx:stored,target['model']:foreign}
        def xy(y,z):
            return origin+(y-xlo)*factor,104+(zhi-z)*factor
        g.label(origin+156,78,f"X = {p['center'][0]:.3f} mm　固定",INK,18,'middle',True)
        for yi in (130,134,138,142,146):
            g.line(*xy(yi,zlo),*xy(yi,zhi))
            g.label(*xy(yi,zlo-1.52),yi,SUB,14,'middle')
        for zi in range(1528,1553,4):
            g.line(*xy(xlo,zi),*xy(xhi,zi))
            g.label(*xy(xlo-.55,zi-.3),zi,SUB,14,'end')
        g.label(*xy(xhi,zlo-1.52),'Y',SUB,14,'end')
        g.label(*xy(xlo-2.0,zhi+.94),'Z',SUB,14,'middle')
        for key in ('H07','H08'):
            q=next(r for r in checks if r['side']=='R' and r['plane_from']==fx and r['cross']==key)
            z=float(q['z_mm'])
            g.line(*xy(xlo,z),*xy(xhi,z),NAVY,1.1,'3 4')
            g.label(*xy(xlo+.18,z+.3),key,NAVY,14)
        # Discard only points outside a padded region before clipping by vector bounds.
        g.items.append(f'<svg x="{origin}" y="104" width="{factor*(xhi-xlo)}" height="{factor*(zhi-zlo)}" '
                       f'viewBox="{origin} 104 {factor*(xhi-xlo)} {factor*(zhi-zlo)}" overflow="hidden">')
        for rev,color in [('r06',HOT),('r07',TEAL)]:
            for poly in both[rev]:
                keep=(poly[:,0]>xlo-2)&(poly[:,1]>zlo-2)&(poly[:,1]<zhi+2)
                keep|=np.roll(keep,1)|np.roll(keep,-1)
                ids=np.flatnonzero(keep)
                if len(ids)==0:continue
                for run in np.split(ids,np.flatnonzero(np.diff(ids)>1)+1):
                    if len(run)>1:
                        g.curve([xy(*pnt) for pnt in poly[run]],color,2.9,'7 5' if rev=='r06' else '')
                if keep[0] and keep[-1]:
                    g.line(*xy(*poly[-1]),*xy(*poly[0]),color,2.9)
            for q in checks:
                if q['side']=='R' and q['plane_from']==fx and q['shape']==rev:
                    g.point(*xy(float(q['y_mm']),float(q['z_mm'])),4.3,color,'#fff')
        g.items.append('</svg>')
    g.label(398,575,'同じ高さでいちばん前の交点を採る　　　右へ行くほど前方　／　mm',SUB,16,'middle')
    return g.finish()


def fixed_plate(b):
    src=DV/'qa/fixed-ala'
    b.track(src/'meta.json','data')
    spec=load(src/'meta.json')
    checks=evidence(b,src/'checks.csv')
    dif=evidence(b,src/'differences.csv')
    assert len(checks)==16 and spec['max_error_vs_independent_mm']<7e-6
    b.track(src/'curves.npz','fixed-plane',spec['curves_sha256'])
    for rev in spec['revisions']:
        for suffix in ('.json','.npz'):
            b.track(DV/'F01'/rev/'measure'/('sections-1'+suffix),'data')
    with np.load(src/'curves.npz',allow_pickle=False) as rings:
        graph=fixed_plot(b,spec,checks,rings)
    result=[]
    for q in dif:
        result.append([('右' if q['plane'].endswith('_R') else '左')+' '+q['height'],
                        *[f"{float(q[k]):+.2f}" for k in ('tracked_dy_mm','at_x06_dy_mm','at_x07_dy_mm')]])
    text=prose('<h3>位置の差が変化の向きを逆転させる</h3>',
          t('第7稿では鼻翼点が右で約 1.09 mm、左で約 0.89 mm 内に移った。それぞれの点で切ると、鼻が前に出たように見える。'),
          table(['本人側','点に追従','旧 X 固定','新 X 固定'],result,'metrics compact',(1,)),
          t('表は第7稿から第6稿を引いた前後差。正が前方、単位は mm。旧 X と新 X のどちらで固定しても、実際には後方へ移る。','small muted'),
          note('別方向の検算','横断の H07・H08 と縦断を両側で照合した。16 件の最前点について、独立に求めた Y との差は 0.000007 mm 未満。これは計算法の差で、造形の保証精度には使わない。'))
    b.add('fixed','F01　　／　　測定位置','同じ位置で鼻翼を切り直す','第6稿と第7稿　／　S_ala_R・L　×　H07・H08',
          grid([graph,text],'1.57fr 1fr',gap=32),
          '左の二図は本人右。橙の破線は第6稿、緑は第7稿。座標を固定すれば、補助点の移動と体表の変化を切り分けられる。',
          'qa/fixed-ala　　／　　断面ビューアでは同じ X を初期表示。点に追従した場合と切り替え可能')


def cheek(b):
    path=DV/'F01/cheek-read-r07'
    a,c=[evidence(b,path/('edges-'+s+'.csv')) for s in ('06','07')]
    def read(v):
        return [[float(x['U']) for x in v if float(x['V'])==195 and x['screen']==k] for k in ['left','right']]
    assert read(a)==read(c) and all(len(q)==1 for q in read(a))
    left,right=[q[0] for q in read(c)]
    text=prose('<h3>頬の手前と耳の奥を分ける</h3>',
        t('初読は第6稿で v = 189.2、第7稿で 216.4。第7稿の左右は推定点の読取幅を外れた。前後の版で違う高さを読んだ記録は、そのまま残した。'),
        table(['v = 195','画面左 u','画面右 u'],[['原画の点','104','249'],
            ['両稿の境界',f'{left:.3f}',f'{right:.3f}'],['横差 px',f'{left-104:+.3f}',f'{right-249:+.3f}']],'metrics compact',(1,)),
        t('原画の登録行で、頬の手前の面が途切れて奥の面が現れる境界を測った。両稿で同じ位置になった。','small muted'),
        note('初読の代用にはしない','この結果は特定の高さでの横位置だけを示す。どの高さが頬の目印に当たるか、奥の耳の実形とどう対応するかは未確定。',True))
    b.add('cheek','F01　　／　　遮蔽','頬の輪郭が動いたように見える理由','原画の行を指定し、両稿のカメラから追跡',
        grid([b.figure_file(path/'profiles.png','頬と奥の耳が交代する断面'),text],'1.56fr 1fr',gap=32),
        '図は上から第6稿の初読、原画の登録行、第7稿の初読に対応する断面。顔の中心から外へ向かうため、画面左の u は減少する。',
        'F01　　cheek-read-r07　　／　　画面の左は本人右　　両稿の実投影を同じ原画座標へ換算')
    im=b.figure_file(DV/'qa/visibility-r07/F01-lobe.jpg','耳垂を同じ高さで比較')
    b.track(DV/'qa/visibility-r07/lobe-scan.csv','data')
    b.track(DV/'F01/r07/comparison/face.csv','data')
    info=grid([note('見える耳垂','画面右の耳垂の読みは原画から横 −5.1、縦 ＋1.2 px。第4稿で外れていた読取幅に戻った。同じ高さ v = 218 の外縁は u = 244.95 から 254.44 へ移った。'),
               note('髪に隠れる耳輪','画面右の耳輪は高さが 37.4 px ずれた。見えている部位と裸耳で最も横に出る点が対応する証拠がないため、これを理由に耳全体を下げない。',True)],2,gap=22)
    b.add('lobe','F01　　／　　耳','見えている耳垂と、推定の耳輪を分ける','画面右の耳　／　本人左　／　単位は原画 px',
        v(im,info,rr='1fr 146px',gap=18),
        '各図の線は同じ高さを通る。点として読んだ耳垂と、特定の行での明暗から読んだ外縁には異なる意味がある。',
        'qa/visibility-r07/lobe-scan.csv　　／　　耳の奥行きや耳根の形には補完が残る')
