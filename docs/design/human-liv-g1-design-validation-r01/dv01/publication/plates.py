"""Japanese captions and photographic plates for the adult design studies."""
from layout import (DV, PEOPLE, NAMES, HEIGHT, LABELS, SOURCE, INDEX, ROOT,
                    Atlas, Image, figure, grid, t, v, table, note, prose, img, link, studio)
from plots import rows, load, graph, cut, draw_axis


def draft_num(rev):
    return '第'+str(int(rev[1:]))+'稿'


def read_pass(pid,rev,which='visible'):
    data = rows(DV/pid/rev/'comparison/face.csv')
    r = [q for q in data if q['visibility']==which and q['status']=='compared']
    return str(sum(q['within_read_interval']=='True' for q in r))+' / '+str(len(r))


def front(b):
    labels = ('男性　M01', '女性　F01')
    panels = []
    for pid,tag in zip(PEOPLE,labels):
        im = b.shot(pid,'art_head',box=(.183,.135,.817,.936))
        panels.append(figure(img(im,tag),tag,str(HEIGHT[pid])+' mm'))
    intro = prose('<div class="mark">HUMAN LIV　　／　　DESIGN STUDY</div>',
                  '<h1>ヒトリヴ G1<br>立体と断面</h1>',
                  '<div class="display">成人の基準形を確かめる<br>設計検証資料</div>',
                  '<hr>',
                  t('髪を外した顔、下着を着けた立位とAポーズ。<br>同じ編集原本の形を、原画、六方向の投影、<br>実際に切り出した断面でたどる。'),
                  t('設計検証候補　／　外観未合格','alert'))
    b.add('cover','2026.12.24　　　'+draft_num(b.rev),'ヒトリヴ G1　立体と断面','',
          grid([intro,'<div class="portraits">'+''.join(panels)+'</div>'],'525px 1fr',gap=25),
          '', 'LIVS　　成人基準　　M01　＋　F01　　　／　　　Blender 4.3.2　　Cycles CPU',True)

    b.index = {
        'input':('何を原画から読み取ったか','観測と補完'),
        'pair':('二人を同じ縮尺で見る','立位と身長'),
        'M01-face':('成人男性の顔と局所','M01'),
        'F01-face':('成人女性の顔と局所','F01'),
        'M01-body':('成人男性の全身と手足','M01'),
        'F01-body':('成人女性の全身と手足','F01'),
        'extras':('補完四面とのずれ','体格と姿勢'),
        'cuts':('体表を断面で測る','断面・中心・層'),
        'qa':('どこまで再現できたか','検査と未達'),
        'files':('原本を開いて確認する','ファイルと手順')
    }
    if b.n==9:
        b.index.update({'first-look':('原画と第9稿の顔を見比べる','左右の斜め'),
                        'anatomy':('部位と目の操作を検証する','21領域と眼瞼')})
    summary = []
    for p in PEOPLE:
        root,_ = studio(p,b.rev)
        for f in ('measure/dimensions.json','comparison/silhouette.json','comparison/face.csv'):
            b.track(root/f,'data')
        h = load(root/'measure/dimensions.json')['frames']['1']['bands']['full']['z_mm']
        score = load(root/'comparison/silhouette.json')['bands']['reference_outfit']['iou']
        summary.append([p,f'{h:.0f}', read_pass(p,b.rev),read_pass(p,b.rev,'estimate_visible'),f'{100*score:.1f} %'])
    reading = prose(t('二人の形と、修正の根拠を追える。<br>原画と同じ人物に見えるかは未合格。','lead'),
             table(['成人','身長 mm','明瞭点','推定点','着衣照合'],summary,'metrics'),
             t('顔の点は横・縦とも読取幅に入った件数。両瞳は登録専用で、隠れた点も集計から外した。着衣照合は原画の肩付近から足元までの輪郭の重なり。','small muted'),
             note('利用できる範囲','原本からの撮影、同一画角での版間比較、断面の再測定と再生成。数値の対象と単位は各図に示した。'),
             note('未確定の範囲','隠れる形、眼瞼の接触、体内の厚み、荷重、動き、着装の変形。実ゲームの確認は 0 / 115。本人採用の判断には進まない。',True))
    b.add('toc','GUIDE　　／　　判定の読み方','この資料で判断できること','目次の項目と各ページ右下の番号から移動',
          grid([reading,'<div class="contents-list"><!-- NAV --></div>'],'1fr 1.01fr',gap=58),
          '原画で観測できる形、先に決めた設計値、補完案、未検証の範囲を区別した。',
          'DV01　　　実物の照合　　／　　判定は本資料の範囲に限定')
    b.track(SOURCE,'art')
    raw = Image.open(SOURCE)
    guide=prose('<h3>最優先は原画に見える形</h3>',
        t('顔と身体は B 案。頭髪の基準は A 案。本資料の灰色原本では髪を外し、頭蓋、耳根、眼窩、顎から首の面を見ている。原画の肌色と描線を形の代用には使わない。'),
        '<hr><h3>基準寸法と構造</h3>',
        t('男性 1,800 mm、女性 1,700 mm。足底を 0 とし、頭頂までを測る。成人二人の形は独立した空シーンから作った。肩・肘・股・膝などの内部位置は設計案。'),
        '<hr><h3>見えない部分の扱い</h3>',
        t('髪の裏の耳、奥行き、頭頂、背面、衣服下には複数の解がある。補完四面と新しい局所図を照らし合わせ、矛盾する部分は出所を残す。'))
    b.add('input','INPUT　　／　　01','採用原画から、観測できる範囲を切り分ける','原画はこの比較のためだけに掲載',
          grid([img(raw,'採用原画',True,1860),guide],'1.12fr 1fr',gap=36),
          '原画の服は観測された輪郭の一部。検証用の全身は男性がパンツ、女性がブラとパンツ。いずれも別メッシュ。',
          '採用原画　　original-concept.png　　／　　Git blob　c9d777bff939f41ff35353ca043510a573b4aaa0')

    frames = []
    for pid in PEOPLE:
        for key,label in [('body_front','正面'),('body_right','本人右')]:
            frames.append(b.panel(pid,key,NAMES[pid]+'　'+label,f'{HEIGHT[pid]:,} mm',box=(.282,0,.718,1)))
    b.add('pair','SCALE　　／　　02','二人の立位を、床と縮尺をそろえて見る','全図とも同じ 2,080 mm 枠から横だけを切り出した',
          grid(frames,4),
          '各足首中心の中点を床へ下ろした位置が原点。身長差は 100 mm。足の向き、手首や骨盤の前後位置は補完を含む。',
          '正投影　　　＋X 本人右　　＋Y 前　　＋Z 上　　　／　　　自然立位　フレーム 1')


def faces(b,pid,study):
    male=pid=='M01'
    group=pid+'　　／　　頭部'
    p=b.panel
    earlier=f'r{b.n-1:02}' if b.n>=8 else ('r05' if b.n>=6 else 'r02')
    name=NAMES[pid]
    panels=[]
    for rev,label in [('art','採用原画'),('r02','第2稿'),(earlier,draft_num(earlier)),(b.rev,draft_num(b.rev))]:
        if rev!='art':
            b.track(DV/pid/rev/'comparison/face.csv','data')
        panels.append(figure(img(b.face(pid,rev),pid+label),label,
                             '基準' if rev=='art' else '明瞭点　'+read_pass(pid,rev)))
    eye=(63,119,230,186) if male else (92,123,251,190)
    lip=(76,186,217,280) if male else (106,181,244,273)
    strips=[grid([img(b.face(pid,rev,box),pid+' 原画角の局所') for rev in ('art','r02',earlier,b.rev)],4)
            for box in (eye,lip)]
    b.add(pid+'-face',group,name+'　瞳の位置を合わせて顔を見る','髪なし　／　原画の顔を基準にした透視図　／　距離の仮定 1,850 mm',
        v(grid(panels,4),*strips,rr='1fr 122px 158px',gap=7),
        '眉両端の高さと鼻根の立ち上がりに注目。頬の外側から顎までの広い面、耳と首の関係も確認する。' if male else
        '上瞼の弧と鼻翼から頬に返る面に注目。髪に隠れた耳輪と、画面右で見えている耳垂は別に評価する。',
        pid+'　　art_head　　両瞳で登録した後の拡縮・変形なし　　／　　下二段は同じ原画座標で切り出し')
    from registration import landmarks
    landmarks(b,pid)
    panels = []
    for k,tag in LABELS.items():
        side='bottom' if k=='bottom' else 'main'
        panels.append(p(pid,'head_'+k,tag,'下方光を追加' if k=='bottom' else '',mode=side,
                        box=(.082,.04,.918,.96)))
    b.add(pid+'-head',group,'頭部の六方向　耳の高さと奥行き','全方向で頭部枠 344 mm　／　画角と表示倍率を統一',
        grid(panels,3,2),
        '下面の斜線はカメラの開始面で切れた首の位置。正面で髪に隠れていた部位や、上面・下面の奥行きは補完案。',
        pid+'　　head_front / left / right / back / top / bottom　　原画像と切断線の座標を別に保存')
    panels=[p(pid,'head_'+k,tag,ext,box=(.08,.045,.92,.955)) for k,tag,ext in (
        ('q-35','本人左前','35°'),('q35','本人右前','35°'),('q135','本人右後方','135°'),
        ('high','斜め上','頭部の範囲'),('low','斜め下','頭部の範囲'))]
    panels.append(p(pid,'jaw','頬から顎下へ','300 mm 枠'))
    b.add(pid+'-tilt',group,'斜めから、頬と顎下のつながりを追う','頭の向きを画像上で変形せず、同じ立位を別カメラで撮影',
        grid(panels,3,2),
        '男性は張った顎角を残した。顎下から喉へ向きを変える面はまだ急で、後方の首幅も提案にとどまる。' if male else
        '女性は頬から口元、顎先への丸みを検討した。下から見た唇の突出と、耳の後ろから首へ渡る面は確定していない。',
        pid+'　　head_q±35 / q135 / high / low / jaw　　斜め上下では手前の肩を除く範囲をマスクで明示')
    panels=[p(pid,k,label,extra,box=box) for k,label,extra,box in [
        ('eyes','左右の瞼','正面',(.02,.09,.98,.91)),('eye_q','本人右眼','斜め 42°',None),
        ('nose','鼻柱と口裂','正面',None),('nose_q','鼻翼の下と上唇','左前・下方',None),
        ('ear_R','耳とこめかみ','本人右',None),('ear_rear_R','耳根','右後方',None)]]
    b.add(pid+'-detail',group,'目、鼻口、耳の局所を拡大する','各カメラで枠の大きさが異なる',
        grid(panels,3,2),
        '下瞼の明線、鼻孔下の陰、耳根と頬骨の境を観察する。細い陰だけから穴や離れを判定しない。',
        pid+'　　eyes 158　／　eye_q 106　／　nose 130　／　nose_q 134　／　ear_R 162　／　ear_rear_R 168　　　単位 mm')
    if b.n==9:
        from revision9 import face_changes
        face_changes(b,pid)
    else:
        b.add(pid+'-sculpt',group,'眉間の折れを短くし、両側を眼窩へ下ろす' if male else
              '上瞼の外側を早く下ろし、瞳の上を保つ','第5稿 → 第6稿　／　同じ透視カメラでの測定',
              sculpt(b,pid,study),
              '原画に奥行きの実測値はない。手前を正とした Y の差で、鼻根を挟んだ支持面の変化だけを読む。' if male else
              '眼球の見える範囲は白目・虹彩・瞳孔を含む。0.5 px 間隔で探索後に境界を二分した。より細い区間を見逃す可能性がある。',
              pid+'　　visibility　　／　　同一原本へのレイ計測　　／　　局所試作の A〜D は独立した全身の版ではない')
    if b.n==7:
        from revisions import final_faces
        final_faces(b,pid)
    if study:
        return
    for i,ks in enumerate([('head_q35','eye_q'),('nose_q','ear_rear_R')]):
        items=[]
        for k in ks:
            for mode,name in [('saved','単一材'),('mirror','単一材・光源反転'),('normal','法線'),('bend','曲がり')]:
                items.append(p(pid,k,name,{'head_q35':'斜め 35°','eye_q':'眼瞼','nose_q':'鼻口','ear_rear_R':'耳根'}[k],mode=mode))
        b.add(pid+'-light'+str(i), group, '光を反転して眼窩と下瞼を確かめる' if i==0 else '鼻底と耳の付け根を別の光で見る',
              '単一材は眼球を含む全スロットを同じ灰色に変更',grid(items,4,2),
              '法線は画面の右・上・手前を RGB に対応。曲がりの近似は青が凹、橙が凸、灰が測定除外。縁や遮蔽の近くは読まない。',
              pid+'　　relief　　／　　光源のみ X 反転　　／　　法線は可視三角形　　曲がりの表示上限 ±0.12 / mm')


def sculpt(b,pid,study):
    male=pid=='M01'
    past=('r03','r05','r06')
    for rev in past:
        b.track(DV/pid/rev/'visibility'/('bridge-lines.csv' if male else 'eye-aperture.csv'),'data')
    rect=(59,110,235,190) if male else (89,125,254,190)
    items=[figure(img(b.face(pid,r,rect),'眼窩　'+r),label) for r,label in
           [('art','採用原画'),('r05','第5稿'),('r06','第6稿')]]
    pane=v(grid(items,3,gap=6),graph(pid,past),rr='192px 1fr')
    if male:
        values=[]
        for rev in past:
            d = next(x for x in rows(DV/pid/rev/'visibility/bridge-lines.csv') if x['v_px']=='157')
            values.append((draft_num(rev),*[f"{float(d['mid_minus_screen_'+s+'_12px_mm']):.2f}" for s in ['left','right']]))
        notes=prose('<h3>真横で見えた二段の膨らみ</h3>',
            t('最初の案は眉頭が丸く突き出し、次の案は両眉を水平な陰がつないだ。高さと横幅を変えて中央だけに短い折れを作ると、今度は横顔の前縁に段が出た。'),
            t('正中と眉の内側に別々の接線を与え、前後方向だけを制御。両姿勢とも眼裂と眉の高さは保った。'),
            table(['v = 157','画面左 mm','画面右 mm'],values,'metrics compact',(2,)),
            note('残る差','原画より左の眼窩が浅く見える。下瞼の明線と鼻柱直下の点も残る。画面の明暗を奥行きへ直接換算できない。',True))
    else:
        values=[]
        for rev in past:
            a=rows(DV/pid/rev/'visibility/eye-aperture.csv')
            values.append((draft_num(rev),*[f"{float(next(q for q in a if float(q['u_px'])==x)['visible_height_px']):.2f}"
                                             for x in [116,136,213,233]]))
        notes=prose('<h3>上瞼の厚みを横から確かめる</h3>',
            t('第5稿で瞳の上を狭めても、外側は丸く開いた。外側の弧を先に下ろすと上面に小さな折れが生じたため、眼球から離れた外面の厚みを少し戻した。'),
            t('両瞳を通る列と、それぞれ目尻側 20 px の列を分けて測った。中央の開きの変化は 0.01 px 未満。'),
            table(['原画列 u','116','136','213','233'],values,'metrics compact',(2,)),
            note('残る差','目尻には真横で小さな三角の面が見える。最後の二案の差は主に斜めの近接で、どちらが自然かの確信は低い。',True))
    return grid([pane,notes],'1.65fr 1fr',gap=32)
