"""R09 decision plates, computed only from the versioned Blender evidence."""
from layout import (DV,PEOPLE,NAMES,Image,grid,v,t,prose,note,table,link,figure,
                    crop,img,studio,digest)
from plots import rows,load
from changes import pair

SURFACE=DV/'qa/surface'
EYES=DV/'parts/h02'
VIEW=DV/'views/r09'


def one(items,**fields):
    found=[item for item in items if all(item[k]==v for k,v in fields.items())]
    assert len(found)==1,fields
    return found[0]


def read(b,path):
    b.track(path,'data')
    return rows(path) if path.suffix=='.csv' else load(path)


def first_look(b):
    items=[]
    for pid in PEOPLE:
        b.track(DV/'qa'/f'review-r09-{pid}-first.md','decision')
        items.extend([figure(img(b.face(pid,'art'),pid+' 原画'),pid+'　採用原画','観測'),
                      figure(img(b.face(pid),pid+' 原画角'),pid+'　原画角','両瞳で登録')])
        for side,label in [('35','本人の右'),('-35','本人の左')]:
            items.append(b.panel(pid,'head_q'+side,pid+'　'+label,'正投影 35°',
                                 box=(.135,.06,.865,.94)))
    b.add('first-look','REVIEW　　／　　原画と実物','髪を外しても、同じ顔に見えるか',
          '上段 M01　／　下段 F01　　両者とも本人らしさは未合格',
          grid(items,4,2,gap=12),
          '最初の二列を同じ原画座標で照合。右二列は奥行きを見るため、立位の実物を左右から別々に撮影した。',
          '眉間と眼窩、頬から口角への流れ、顎先を見比べる　　　'+link('#M01-face','男性の比較')+'　　　'+
          link('#F01-face','女性の比較')+'　　　'+link('#parts-eye','まぶたの試験')+'　　　'+link('#M01-support','見送った試作')+'　　　'+link('#qa','独立目視の結果'))


def triplet(b,pid,kind,key,box,letter):
    rec=[]
    shots=pair(pid,['r08','r09'],kind,key,rec)
    r=rec[0]
    old=one(read(b,VIEW/(pid+'-changes.csv')),plate=kind,camera=r['camera'],frame=str(r['frame']))
    for k in ('before','after'):
        assert old[k+'_sha256']==r[k+'_sha256'] and old[k]==r[k]
        b.track(DV/r[k],'matched frame',r[k+'_sha256'])
    assert all(int(old[k])==r[k] for k in ('lost_mask_pixels','gained_mask_pixels','opaque_both'))
    labels=['第8稿','第9稿','表示明度の差']
    return [figure(img(crop(shot,box),pid+' '+letter+' '+label,i==2,1000),label,letter)
            for i,(shot,label) in enumerate(zip(shots,labels))]


def changes(b,pid,title,key,selection,caption):
    figures=[p for spec in selection for p in triplet(b,pid,*spec)]
    info=read(b,VIEW/(pid+'-changes.json'))
    assert info['revisions']==['r08','r09']
    names=[('face','顔の3方向'),('local','顔の寄り'),('mirror','反転光'),('body1','立位四面'),('body2','A 四面'),('joints','四肢と布端')]
    links=[]
    for suffix,name in names:
        filename=pid+'-change-'+suffix+'.jpg'
        b.track(VIEW/filename,'comparison',info['images'][filename])
        links.append(link(b.ref('views/r09/'+filename),name))
    b.add(pid+'-delta-'+key,pid+'　　／　　同じカメラ',title,'朱は明るく、青は暗く　／　緑は輪郭の増加、紫は減少',
          grid(figures,3,2,gap=11),caption,
          '実画の差　　'+'　　'.join(links)+'　　／　　表示は ±32 階調で飽和。標本ノイズを含む。')


def face_changes(b,pid):
    male=pid=='M01'
    changes(b,pid,'目の力と口元の影は、どこで変わったか','face',[
        ('local','1-eyes',(.035,.2,.965,.733),'目頭と眉の下' if male else '上縁と目尻'),
        ('local','1-nose_q',(.105,.235,.895,.758),'鼻の下と唇')],
        '目頭内側の短い陰が薄れた。眉間を横切る境と画面右の縦の陰は残る。口角と顎を結ぶ面は広くなった。' if male else
        '眉下の縦の陰が薄く、下唇から顎へ滑らかに移る。虹彩にかかる上瞼は外側まで強く張って見える。')
    path=SURFACE/'focus/plates'
    index=read(b,path/'sources.json')
    source=path/(pid+'-focus.png')
    b.track(source,'comparison',index['plates'][source.name])
    tracked=read(b,path/'index.csv')
    plan=read(b,path.parent/pid/'plan.json')
    b.track(path.parent/pid/'sections.npz','section curves',plan['shapes'])
    b.track(path.parent/pid/'motion.csv','transport',plan['motion'])
    assert plan['study']==[studio(pid,r)[1]['blend_sha256'] for r in ('r08','r09')]
    keys=['目頭 右','目頭 左','鼻柱','顎 右','右脇 立位','右脇 A'] if male else [
        '眉頭 右','目尻 右','目尻 左','下唇下','脚口 左','脚口 右']
    body=[]
    for n,k in enumerate(keys,1):
        r=one(tracked,person=pid,item=str(n))
        body.append([k,r['old_points'],f"{float(r['peak_displacement_mm']):.3f}",
                     f"{float(r['peak_off_plane_mm']):.3f}",f"{float(r['peak_normal_angle_deg']):.1f}°"])
    detail=prose('<h3>第8稿の点を三次元で追う</h3>',
          t('線は同じ平面で切り直した輪郭。短い針は同じ皮膚や布の点に立てた表面法線の投影。移動、面外成分、法線の回転はそれぞれ窓内の最大値。'),
          table(['対象','点数','移動 mm','面外 mm','回転'],body,'metrics compact',(4,5) if male else (1,2)),
          note('断面だけでは見落とす差','右脇の同じ頂点の近くで、切断面を離れる向きの動きも大きい。脇奥に残る陰を反転光と両姿勢でも確認した。' if male else
               '目尻の移動量は小さいが、接する二面の角度は大きく変わった。右脚口の後ろに新たに残った短い折れは、別メッシュの布側にある。'))
    b.add(pid+'-transfer',pid+'　　／　　実断面','輪郭と法線で、見えにくい差を確かめる','橙は第8稿、緑は第9稿　／　診断後に選んだ6か所',
          grid([b.figure_file(source,pid+' 断面と法線'),detail],'1.085fr 1fr',gap=24),
          '写真の赤丸は切断中心の投影。図の赤丸は移動が最も大きい旧断面の点。回転は新旧の法線の差であり、面の折れ角とは異なる。',
          '実寸で開く　　　'+link(b.ref('qa/surface/focus/plates/'+source.name),'追加6か所')+'　　　'+
          '　　　'.join(link(b.ref('qa/surface/track-r09/plates/'+pid+'-'+s+'.png'),name) for s,name in
                        [('core','頭皮と正中'),('face-R','右の眼窩と頬'),('face-L','左の眼窩と頬'),
                         ('mouth-R','右の鼻・顎・耳'),('mouth-L','左の鼻・顎・耳')]))
    tonal(b,pid)


def tonal(b,pid):
    path,meta=studio(pid,b.rev)
    packet=read(b,path/'finish/finish.json')
    assert packet['study_sha256']==meta['blend_sha256'] and packet['seed']==421 and packet['n']==704
    values=read(b,DV/'qa/finish-r09.csv')
    panels=[]
    for key,view in [('art_head','原画角'),('head_q35','本人の右'),('head_q-35','本人の左')]:
        for mode,cap in [('original','原本の灰色'),('tonal','明度のみ変更'),('warm','明度と色を変更')]:
            row=one(values,person=pid,camera=key,mode=mode,revision=b.rev)
            file=path/'finish'/(mode+'-'+key+'.png')
            b.track(file,'temporary material',row['sha256'])
            if mode!='original':
                assert int(row['mask_diff_from_original'])==0
            box=(.195,.282,.805,.776) if key=='art_head' else (.161,.28,.839,.788)
            panels.append(figure(img(crop(Image.open(file),box),pid+' '+key+cap,False,676),cap,view))
    notes=prose('<h3>形を固定した補助比較</h3>',
          t('原本の画角と照明を固定し、眉・虹彩・肌・唇などの既存の区分に仮の明度を与えた。そのうえで仮色も加えた。'),
          t('右列では白目と黒目の対比が変わる。鼻根へ横に渡る陰と左右の眉頭の張りは、色を替えても残る。' if pid=='M01' else
            '色を付けると虹彩が読みやすい。上瞼が目尻へ細く張る印象や口裂の強さは、灰色の形にも残る。'),
          note('灰色へ戻して見る','α 128 以上で外形の変化は 0 画素。境界の α 値に差があり、完全な画素一致ではない。色と髪の仕上げは検証外。',True))
    b.add(pid+'-tonal',pid+'　　／　　材質の切り分け','見える差のうち、色と明度で変わる部分を探る',
          '3画角 × 3条件　／　一時的な材質　／　採用判断は灰色',
          grid([grid(panels,3,3,gap=10),notes],'2.2fr 1fr',gap=33),
          'この比較の仮色は原本に保存していない。眼球を含む全てを同じ灰色にした面の比較は、次のページで確認できる。',
          pid+'　　704 px　24 samples　seed 421　　　'+link(b.ref('views/r09/'+pid+'-finish.jpg'),'原画を含む比較')+'　　　'+
          link(b.ref('qa/finish-r09.csv'),'全画素の集計'))


def body_changes(b,pid):
    male=pid=='M01'
    if male:
        views=[('joints','1-shoulder_R',(.212,.291,.759,.643),'立位の右脇'),
               ('joints','2-shoulder_R',(.212,.291,.759,.643),'A ポーズの右脇')]
        caption='上腕から脇の奥へ下りる途中の陰が弱まった。右の外側には浅い陰が残り、左でも肩の厚さは保たれる。'
        title='両姿勢で、脇の陰が二段に分かれるか'
    else:
        views=[('joints','1-pelvis',(.164,.204,.836,.645),'両脚口の外端'),
               ('joints','2-shoulder_R',(.247,.396,.811,.768),'右の袖ぐりと脇')]
        caption='パンツ外縁が左右とも約1画素内側へ移った。下段のブラと腕は形を保った。布の陰を肌のへこみとして解釈しない。'
        title='肌と布を分けて、変えた端と残した端を見る'
    b.track(DV/'qa/review-r09-edges.md','decision')
    changes(b,pid,title,'body',views,caption)


def anatomy(b):
    root=DV/'parts/r09'
    regions=read(b,root/'regions.csv')
    for name in ('links','structures','patches','evidence'):
        b.track(root/(name+'.csv'),'anatomy')
    assert len(regions)==21 and sum(int(q['l2']) for q in regions)==1018 and sum(int(q['l3']) for q in regions)==204
    def column(rr):
        return table(['部位','対応する構造群','下位 ID','入力案'],[
            [r['part'],r['name'],r['l2'],r['l3']] for r in rr],'metrics compact')
    notes=prose('<h3>一つの体表に設計上の区分を置く</h3>',
        t('例として、目の領域から上まぶたを選び、内側、中央、外側の3点を指定する。同じ人の右だけを変えた後に左が保たれるか、両側の順を替えても戻せるかを調べた。'),
        t('眼球と下着は体表から分離。耳、頬、手指を物理的に切り離していない。'),
        note('数え方','1,018 個の下位 ID と 204 件の入力候補。未実体化の器官、毛髪、歯などの識別枠を含む。実装数や必要な操作数ではない。',True))
    b.add('anatomy','ANATOMY　　／　　構造と操作','21領域から、動かす面と守る形へ',
          '同じ個体の編集を検証　／　別の人物を増やす仕組みは未検証',
          grid([prose(column(regions[:10])),prose(column(regions[10:])),notes],'1.02fr 1.08fr 1fr',gap=30),
          'H02 はここでは目の領域。補完頭部四面の資料番号 H02 や、頭部断面 H02 とは別の番号。',
          '部位台帳　　'+'　　　'.join(link(b.ref('parts/r09/'+k+'.csv'),label) for k,label in
            [('regions','21領域'),('structures','下位構造'),('patches','局所入力案'),('evidence','原本と証拠'),('links','関連する設計項目')]))
    blink(b)
    fold(b)
    coverage(b)
    for pid in PEOPLE:
        support(b,pid)
    optics(b)


def view(b,pid,study,case,key,box):
    root=EYES/study/pid
    receipt=read(b,root/'renders/renders.json')
    rev='r09' if study=='fold' else 'r08'
    assert receipt['study_sha256']==studio(pid,rev)[1]['blend_sha256']
    row=one(receipt['views'],case=case,camera=key)
    path=root/'renders'/row['file']
    b.track(path,'lid variant',row['sha256'])
    return img(crop(Image.open(path),box),pid+' '+case+' '+key,False,740)


def blink(b):
    panels=[]
    data=[]
    for pid in PEOPLE:
        r=read(b,EYES/'rim'/pid/'summary.csv')
        checks=read(b,EYES/'test'/pid/'summary.csv')
        for label,study,case in [('中立','test','rest'),('55%','rim','rim55'),('90%','rim','rim90'),('98%','rim','rim98')]:
            panels.append(figure(view(b,pid,study,case,'eyes',(.04,.31,.96,.7)),pid+'　'+label,'両眼'))
        a=one(r,case='rim100',side='R')
        assert a['status']=='reject-intersection'
        for s,title in [('R','右'),('L','左')]:
            values=[one(checks,case='rest',side=s)]+[one(r,case=tag,side=s) for tag in ('rim55','rim90','rim98')]
            data.append([pid+' '+title,*[f"{float(x['max_opening_mm']):.3f}" for x in values]])
    b.track(DV/'qa/review-r08-h02.md','decision')
    notes=prose('<h3>100% は局所で自己交差</h3>',
          t('閉じ切った試作で男性25組、女性17組を検出。交差の出た状態は画像から外した。98% でも隙間が残り、皮膚の一部で法線が大きく回転した。'),
          t('上下の縁の厚み、どの面同士で接するか、周囲へどう折り畳むかの設計が必要。','small muted'))
    dims=prose('<h3>各眼の最大の開き　mm</h3>',
               table(['側','中立','55%','90%','98%'],data,'metrics compact'))
    b.add('parts-eye','H02　　／　　閉眼の診断','閉じる量を指定しても、縁は沿わなかった',
          '第8稿からの一時試験　／　完全閉眼は両者とも不合格',
          v(grid(panels,4,2,gap=10),grid([dims,notes],'1fr 1.08fr',gap=41),rr='1.22fr 1fr',gap=0),
          '数字は入力の割合。縦に見える開きの割合とは一致しない。第9稿の中立形へ閉じ動作を移植していない。',
          link(b.ref('parts/h02/README.md'),'検査条件と二つの方法')+'　　　'+link(b.ref('parts/h02/lid-distances.csv'),'上下の縁の断面距離')+
          '　　　'+link(b.ref('qa/review-r08-h02.md'),'独立目視'))


def fold(b):
    panels=[]
    cases=[('rest','中立'),('narrow','下げる'),('broad','上げる'),('depth','浅くする'),('blend','下げて浅く')]
    for pid in PEOPLE:
        for key,name in cases:
            panes=[view(b,pid,'fold',key,'eyes',(.04,.28,.96,.69)),
                   view(b,pid,'fold',key,'eye_q',(.11,.225,.92,.724))]
            panels.append(figure(v(*panes,rr='1fr 1.32fr',gap=4),pid+'　'+name))
    b.track(DV/'qa/review-r09-fold.md','decision')
    b.add('parts-fold','H02　　／　　上まぶた','開きを固定し、上縁から折れまでの形だけを変える',
         '第9稿の5案　／　各案の上は正面、下は反転光の斜め',
         grid(panels,5,2,gap=13),
         '案名を伏せた初読では、下げた案の縁に二重の明暗が見えた。本人らしさの優劣は全顔で判断できず、原本は中立のまま。',
         '中立を含む10条件を計測　　'+link(b.ref('parts/h02/fold/README.md'),'入力と実測')+'　　　'+
         link(b.ref('qa/review-r09-fold.md'),'30枚の実画と初読')+'　　　'+link(b.ref('parts/h02/axis-evidence.csv'),'可変入力32項目の不足'))
    examples=[]
    total=read(b,EYES/'fold/conventions.json')
    figures=read(b,EYES/'fold/plates.json')
    assert total['rows']==520 and total['first_not_strongest']==58 and total['return_at_crop']==376
    for pid in PEOPLE:
        name=pid+'-fold.jpg'
        source=EYES/'fold'/name
        b.track(source,'comparison',figures['plates'][name])
        examples.append(img(crop(Image.open(source),(.009,.451,.992,.928)),pid+'　谷の測定位置',True,1620))
        b.track(EYES/'fold'/pid/'features.csv','data',total['files'][pid+'/features.csv'])
    facts=prose('<h3>同じ断面のどの谷を読むか</h3>',
          t('各眼で内側20%から外側80%まで5%刻み。上瞼の縁から体表をたどり、最初の谷と、前後の山に対する落ち込みが最も大きな谷を比較した。'),
          table(['測った断面','件数'],[['男女・両眼・13か所・10条件','520'],['二つの定義で選ぶ谷が異なる','58'],['山を探す範囲が端まで及ぶ','376']],'metrics compact'),
          note('見える幅はまだ不明','女性の左80%では同じ複合案で6.49 mmと15.06 mmに分かれた。前後の戻りはともに0.1 mm未満。どちらが見た目の二重幅に当たるとも言えない。',True))
    b.add('fold-read','H02　　／　　測り方','同じまぶたでも、谷の位置が変わる',
          '上段は男性、下段は女性　／　横軸は内側からの位置、縦軸は高さ mm',
          grid([v(*examples,gap=8),facts],'1.25fr 1fr',gap=32),
          '黒は中立、青は下げ、橙は上げ、緑は下げて浅くした案。赤丸は選び方で谷が変わる断面。測れない幅は空欄にした。',
          '全図で確認　　　'+link(b.ref('parts/h02/fold/M01-fold.jpg'),'男性')+'　　　'+link(b.ref('parts/h02/fold/F01-fold.jpg'),'女性')+
          '　　　'+link(b.ref('parts/h02/fold/sensitivity.csv'),'条件ごとの集計'))


def coverage(b):
    counts=[]
    for pid in PEOPLE:
        root=SURFACE/'r08-r09'/pid
        horizontal=read(b,root/'horizontal.csv')
        planes=read(b,root/'vertical.csv')
        assert all(r['same_loop_count']=='True' for r in horizontal)
        tracks=read(b,SURFACE/'track-r09'/pid/'vertices.csv')
        for layer in sorted({r['layer'] for r in tracks}):
            if layer.startswith('Eye'):
                continue
            p=[q for q in horizontal if q['layer']==layer]
            max_r=max(float(q['w5_rms_mm']) for q in p)
            m=one(tracks,frame='1',layer=layer)
            label={'Body':'体表','Briefs':'パンツ','Bra':'ブラ','Trunks':'パンツ'}[layer]
            counts.append([pid+' '+label,str(len(p)),str(sum(r['layer']==layer for r in planes)),
                           f"{float(m['max_mm']):.3f}",f"{max_r:.3f}"])
    check=read(b,SURFACE/'r08-r09/window-check.csv')
    assert len(check)==4 and all(row['both_after_extension']=='True' for row in check)
    keys=read(b,SURFACE/'focus/plates/index.csv')
    assert sum(int(row['old_points']) for row in keys)==1673
    topics=prose('<h3>第8稿から第9稿への変化</h3>',
        table(['対象','横断','縦断','頂点 mm','弧 mm'],counts,'metrics'),
        t('断面の件数は立位と A 姿勢の合計。頂点は立位での同一点の最大移動。弧は両姿勢の水平断面で約5 mmにわたり測った最近距離の二乗平均平方根の最大値。','small muted'),
        note('変化が小さいところも確認','眼球の縦断は別に32件。眼球の頂点は不変。手足と関節の設計点を保ち、長さは男性126件と女性124件が一致。女性の口角間と下唇の長さの記録は変わった。'))
    limits=prose('<h3>肩から消えた4点を探す</h3>',
        t('男性の腕を開いた姿勢で、左右の肩にある各2点の交点が新稿で測定窓から外れた。'),
        table(['側','高さ V','旧 U','新 U'],[['右' if r['section'].endswith('.R') else '左',r['V_mm'],
                f"{float(r['previous_U_mm']):.3f}",f"{float(r['current_U_mm']):.3f}"] for r in check],'metrics compact'),
        t('U は前方または外前方、V は上方。基準断面の中心からの距離を mm で表示。','small muted'),
        note('窓の端を確認','半幅を109から130 mmに広げると、同じ三角形の集まりから交点を取得できた。元の欠測を保存して再検査と区別した。'))
    b.add('profiles','CHECK　　／　　表面の追跡','同じ輪郭でも、中ほどの面が変わる',
          '2,808件の横断と184件の縦断　／　規定の434平面とは別の検査',
          grid([topics,limits],'1.05fr 1fr',gap=52),
          '二つの姿勢で、すべての水平断面の周の数が一致した。そのことから内部の面の形や、造形の良し悪しは判断できない。',
          link(b.ref('qa/surface/README.md'),'追跡方法と再現手順')+'　　　'+
          link(b.ref('qa/surface/r08-r09/window-check.csv'),'範囲を広げた再計測')+'　　　'+
          link(b.ref('qa/surface/focus/plates/index.csv'),'別に選んだ12か所の1,673点'))


def support(b,pid):
    root=DV/'qa'
    records=read(b,root/'support/checks.json')
    for k,fn in [('key','support-order.json'),('first','support-first.md'),('pairs','support/pairs.csv')]:
        b.track(root/fn,'decision',records[k])
    report=records['results'][pid]
    page=root/'support'/(pid+'-review.jpg')
    b.track(page,'comparison',report['plate'])
    b.track(root/'support-review.md','decision')
    b.track(DV/pid/'support-study/README.md','decision')
    a,x,u=[report['counts'].get(k,0) for k in ('baseline','trial','undecided')]
    if pid=='M01':
        topic='眉間の陰を弱めても、鼻根に別の帯が出た'
        action='眉間の支持を左右の眼窩へ分けた。眉頭間は浅くなるが、鼻根を横断する暗部が約 3 mm 下がる。眉頭上には別の弧が見える。'
        result='右目頭上の面の方向差は 36.42° から 51.46° に増えた。眼裂 384 断面と眼球の露出を測る 23,838 本の光線に変化なし。'
        next_='眉間の正中だけを滑らかにしても隣へ折れが移る。正中と左右 12 mm の縦断面で、鼻根までの曲がり方を一緒に見る。'
    else:
        topic='上まぶたが整う一方で、下縁に反りが出た'
        action='上まぶたの山を瞳に寄せ、外側の白目を減らした。目頭寄りの上に白目が増え、下にも新しい盛り上がりが見える。'
        result='下縁の反りは右 0.75、左 0.88 mm 程度。上縁の弧が良く見える角度でも、全顔の視線の強さは残った。'
        next_='下縁と目頭の接線を保ったまま上縁を動かせるかを調べる。静止時の輪郭と閉じる途中の接触を分けて確かめる。'
    notes=prose('<h3>第9稿を維持する理由</h3>',t(action),t(result),
        table(['第9稿優位','試作の局所優位','保留'],[[str(a),str(x),str(u)]],'metrics compact'),
        note('次に見る面',next_,True))
    b.add(pid+'-support','EXPERIMENT　　／　　支持面の比較',topic,pid+'　　匿名の初読から対応を復元',
          grid([b.figure_file(page,pid+' 構造試作'),notes],'1.89fr 1fr',gap=34),
          '通常材と単一材を別々に比較。造形担当とは別の1人が複数の視点を読んだ。視点数は独立した票数を意味しない。',
          link(b.ref('qa/support-first.md'),'対応を開く前の記録')+'　　　'+link(b.ref('qa/support-review.md'),'元画像と独立判定')+
          '　　　'+link(b.ref(pid+'/support-study/README.md'),'断面と操作の内容')+'　　　'+link('#optics','瞳と照明の切り分け'))


def optics(b):
    root=DV/'qa/eye-light'
    data=read(b,root/'summary.csv')
    images=[]
    result=[]
    for pid in PEOPLE:
        base=read(b,root/pid/'report.json')
        fill=read(b,root/'fill'/pid/'report.json')
        for path,case,doc,label in [(DV/pid/'r09/finish','base',base,'保存光'),
                (root/pid,'matte',base,'保存光・反射 0'),
                (root/pid,'swap',base,'主光だけ反転'),(root/'fill'/pid,'swap',fill,'補助光だけ反転')]:
            record=doc['modes'][case]['views']['head_q35']
            file=path/record['file']
            b.track(file,'render',record['sha256'])
            with Image.open(file) as src:
                im=crop(src,(.423,.32,.983,.62))
            images.append(figure(img(im,pid+' '+label),pid+'　'+label))
        for cam,eye,short in [('head_q35','L','右前 → 左眼'),('head_q-35','R','左前 → 右眼')]:
            row=one(data,person=pid,camera=cam,side=eye,slot='Pupil',n='3')
            values=[f'{float(row[k+"_paired"]):g}' for k in ('saved','key_x','fill_x')]
            result.append([pid+'　'+short,row['samples'],*values])
    for file in ('eye-light-observation.md','eye-light-plan.md','eye-light/README.md'):
        b.track(DV/'qa'/file,'decision')
    rows_=prose(table(['視点 → 奥の眼','画素数','保存光','主光反転','補助光反転'],result,'metrics compact'))
    detail=prose('<h3>奥の瞳孔で反射による差を測る</h3>',
            t('同じ画素で反射設定 0.5 から 0 の表示値を引き、中央値を取った。主光反転では右前の帯が残ったため、補助光の位置を追加で検査した。','small'),
            t('補助光を反転すると逆方向からの右眼が淡くなる。形や視線のずれの証拠にはできない。','small'))
    b.add('optics','LIGHT　　／　　瞳の見え方','奥の瞳が淡く見えるのは、どの光か',
          '本人右前 35°　／　形・眼の向き・材質の領域は固定',
          v(grid(images,4,2,gap=12),grid([rows_,detail],'1.05fr 1fr',gap=44),rr='1.96fr 1fr',gap=4),
          'カメラ光線が最初に当たる材質で領域を選択。3 × 3 が同じ眼の瞳孔の画素だけで集計。表は表示階調の差で、白は 255。',
          link(b.ref('qa/eye-light-plan.md'),'事前の計画')+'　　　'+link(b.ref('qa/eye-light/README.md'),'全6条件と再現手順')+'　　　'+
          link(b.ref('qa/eye-light/summary.csv'),'周囲 1・3・5 画素角の集計')+'　　　'+link(b.ref('qa/eye-light-observation.md'),'別担当の目視'))
