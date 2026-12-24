"""Supplementary views, unresolved observations, and links to reproducible primary files."""
from layout import (DV, PEOPLE, NAMES, HEIGHT, LABELS, INDEX, ROOT, t, table, grid, figure,
                    v, prose, note, img, studio, link, digest)
from plots import load,rows
from plates import draft_num,read_pass
from measurements import measurements


def group(rows,**keys):
    return [r for r in rows if all(r[k]==v for k,v in keys.items())]


def unique(rows,**keys):
    a=group(rows,**keys)
    assert len(a)==1,keys
    return a[0]


def data(b,path):
    b.track(path,'data')
    return rows(path)


def references(b):
    root=DV/'views'/b.rev
    title='REFERENCE　　／　　原画と補完'
    views=['front','left','right','back']
    fig=b.figure_file
    con=[]
    for pid in PEOPLE:
        for rev,txt in [('art','採用原画'),(b.rev,'立体')]:
            con.append(figure(img(b.body(pid,rev),pid+txt),pid+'　'+txt,'透視'))
    how=prose('<h3>肩と足首で残る差</h3>',
        t('顔の拡大図と全身図は別々の透視カメラ。全身は採用原画の人物ごとの枠へ戻した。衣服の外縁にも色判定の誤差が入る。'),
        t('男性の上衣、女性の上下の着衣は原画に描かれた外形を読むために残した。検証原本は別メッシュの下着を常に表示する。'),
        note('見ている位置をそろえる','両足首を基準にすると肩の位置もずれる。位置合わせの条件は図ごとに一度決め、腕、腰、膝を個別に動かしていない。'))
    b.add('extras',title,'原画角の全身　服と姿勢の影響を分ける','両者の原画は同じ 1,024 px の高さから切り出した',
          grid([*con,how],'1fr 1fr 1fr 1fr 1.86fr',gap=13),
          '原画の見える輪郭を比べるための画角。身長の差を測るときは同縮尺の正投影に戻る。',
          'art_body　　／　　補完図は形と接続の検討に限って使用')
    for pid in PEOPLE:
        pfx=pid+'　　／　　照合'
        male=pid=='M01'
        zones=data(b,root/'centre-shifts.csv')
        shifts=[]
        for key,label in [('shoulder','肩'),('waist','腰'),('wrist','手首'),('knee','膝'),('ankle','足首')]:
            d=unique(zones,person=pid,revision=b.rev,zone=key)
            shifts.append([label,*[f"{float(d[k]):+.2f}" for k in ('centre_shift_px','after_ankle_registration_px')]])
        notes=prose('<h3>横位置のずれ　原画 px</h3>',
             t('立体の中心から原画の中心を引いた値。右へずれると正。左右のある部位は両側の平均。'),
             table(['部位','固定','足首で調整後'],shifts,'metrics compact'),
             note('原因を一つに絞れない','男性は膝から足にかけて中心が画面右へ寄る。足首をそろえると上体が左へずれ、カメラの平行移動だけでは両立しない。' if male else
                  '手の外形には腕の開きと手首の向きが影響する。首や胴を曲げて全箇所を合わせると側面の量感を失うため、差を残した。',True))
        b.add(pid+'-anchors',pfx,NAMES[pid]+'　同じ形でも、位置の基準で差が変わる','左図の調整後は横位置だけを移動',
             grid([fig(root/(pid+'-anchors.jpg'),pid+' 全身の原画照合'),notes],'2.02fr 1fr',gap=28),
             '輪郭の重なりは、共通部分の面積を両方の和集合の面積で割った値。上衣や手の違い、腕と体の間の空白も含む。',
             pid+'　　views/'+b.rev+'/centre-shifts.csv　　／　　足首での調整は感度の確認だけに使用')
        scores=data(b,root/'silhouettes.csv')
        diff=[]
        for vkey in views:
            a,c=[unique(scores,person=pid,revision=q,set='S01',view=vkey,region='whole') for q in ('r01',b.rev)]
            diff.append([LABELS[vkey],f"{100*float(a['iou']):.1f}",f"{100*float(c['iou']):.1f}",f"{float(c['median_abs_edge_mm']):g}"])
        notes=prose('<h3>下着四面との重なり</h3>',
              t('補完側の頭頂と床を使って縮尺を決め、正背は両足首、側面は手前の足首で合わせた。'),
              table(['投影','初稿 %','今回 %','縁 mm'],diff,'metrics compact'),
              t('右端は今回の輪郭差の絶対値の中央値。図を身長で換算した仮の mm。','small muted'),
              note('姿勢と厚みを分ける','男性は手首が股関節に対して前寄り。肩からの角度が違う可能性があり、胸の厚みを増やすだけでは説明できない。' if male else
                   '女性は真横で手首と骨盤が同じ向きにずれる例がある。足首を固定した影響と腕の角度の影響を区別する。',True))
        b.add(pid+'-s01',pfx,'下着四面と立位を重ねる','S01　／　補完図と二つの版の実投影',
             grid([fig(root/(pid+'-S01.jpg'),pid+' 下着四面'),notes],'2.04fr 1fr',gap=28),
             '橙の破線は初稿、緑は今回の輪郭。腕の隙間や足首の前後位置を見比べる。陰影を内部の境界とは扱わない。',
             pid+'　　S01　　／　　全身 1 mm 格子　　頭頂側 20 mm、足底側 40 mm を除外')
        b.add(pid+'-h02',pfx,'頭部四面　耳の位置と顎の奥行きを比べる','H02　／　頭頂下 45 mm で左右の中央を登録',
             fig(root/(pid+'-H02.jpg'),pid+' 頭部四面'),
             '補完図では男性の眉と顎の角が異なる。眉間と鼻根は採用原画を優先し、真横の奥行きは頬の断面と合わせて検討する。' if male else
             '補完図では女性の目と口元が異なる。髪に隠れた耳輪外端と、裸耳で最も横に張る箇所は同じ点と確定できない。',
             pid+'　　H02　　／　　0.5 mm 格子　　頭頂下 5〜239 mm　　立体の耳・後頭部は補完')
        for k,name,criterion,cap in [
            ('head','補完図の斜めと耳根を正投影で調べる','各組の左が補完図、右が同一原本',
             '頭部だけの補完候補。髪で隠れていた耳根、側頭部、顎下の厚みはこの一組で確定しない。'),
            ('hand','手の拡大図と自然立位の掌を照らす','上段が補完図、下段が立体',
             '親指が向く側と掌側を手掛かりに比べる。補完図の手の左右や向きには曖昧さが残り、固定ポーズと同一とは限らない。'),
            ('foot','足の拡大図と体重のかかる面を比べる','上段が補完図、下段が立体',
             '踵と足弓、母趾の張りを観察。補完図の遠近や床の影による差と、三次元の実際の厚みを分ける。')]:
            b.add(pid+'-refresh-'+k,pfx,name,criterion,fig(root/(pid+'-detail-'+k+'.jpg'),pid+' '+name),cap,
                  pid+'　　追加参照　eac30abf　　／　　views/'+b.rev+'/detail-views.csv　　カメラ・姿勢・原本の記録')
    tabledata=[]
    opp=data(b,root/'opposing.csv')
    for pid in PEOPLE:
        for tag in ('R02','R03','S01','H02'):
            vals=[]
            for pair in ('front-back','left-right'):
                for source in ('art',b.rev):
                    row=unique(opp,person=pid,set=tag,pair=pair,revision=source)
                    vals.append(f"{100*float(row['direct_iou']):.2f}")
            tabledata.append([pid+'　'+tag,*vals])
    detail=prose('<h3>補完図の矛盾も残す</h3>',
        t('R02、R03 は従来の着衣四面、S01 は追加の下着四面、H02 は髪なし頭部。左右と前後の片方を反転して比べた。'),
        t('同じ形を正投影したときは、互いに向き合う二方向の外周がほぼ重なる。画素の丸めにより、完全一致しない場合がある。'),
        note('差の扱い','着衣の厚み、手の開き、透視、足元の陰は、画像を身長でそろえても残る。採用原画で見える形と決定寸法を優先し、奥行きは補完案として保留した。',True))
    b.add('opposing',title,'四面図どうしの食い違いを先に確かめる','各組で補完図どうし、立体の投影どうしを照合　／　単位 %',
           grid([prose(table(['資料','前後　図','前後　立体','左右　図','左右　立体'],tabledata,'metrics',(2,6)),
                  t('全身図では頭と床近くを、頭部図では頭頂と首の下端を除いた。初稿と今回の照合も同じ枠で保存。','small muted')),
                 detail],'1.28fr 1fr',gap=40),
           '濃い行は下着の比較。ここでの重なりが高くても、原画の人物らしさ、衣服下の寸法、身体内部の正しさは示さない。',
           'views/'+b.rev+'/opposing.csv　　／　　検査前の位置の最適化なし　　同じ登録基準で比較')
    panels=[]
    for pid in PEOPLE:
        for k in ('R02','R03'):
            path=root/(pid+'-'+k+'.jpg')
            panels.append(figure(fig(path,pid+' '+k),pid+'　'+k,link(b.ref('views/'+b.rev+'/'+path.name),'拡大図')))
    b.add('earlier',title,'以前の着衣四面　肩と腕の位置を調べる','左列は R02、右列は R03　／　色付きは比較用の既存資料',
          grid(panels,2,2,gap=9),
          '上段が男性、下段が女性。補完図の輪郭に、髪なし・下着表示の原本の輪郭を重ねた。裾や肩紐を体表に転写していない。',
          '正面・本人左・本人右・背面　　／　　元の比較画像を開くには「拡大図」から固定版へ')
    lateral_table(b,root)


def bounds(s):
    pairs=[tuple(map(float,p.split('..'))) for p in s.split('|')]
    return min(k[0] for k in pairs),max(k[1] for k in pairs)


def lateral_table(b,root):
    source=data(b,root/'sections.csv')
    cells=[]
    for pid in PEOPLE:
        for ref in ('R02','R03','S01'):
            sides=[]
            for view in ('left','right'):
                q=unique(source,person=pid,set=ref,view=view,revision=b.rev,plane='T08')
                a,c=bounds(q['drawing_intervals_mm'])
                m,n=bounds(q['render_intervals_mm'])
                sides.append(((m+n-a-c)/2*(-1 if view=='left' else 1),n-m-c+a))
            cells.append([pid+'　'+ref,*[f'{i:+.1f}' for side in sides for i in side]])
    notes=prose('<h3>腰の外形が前後に動く理由</h3>',
        t('表は立体から補完図を引いた差。中心の正は前方、厚みの正は立体が厚い。厚みは最も前の位置と後ろの位置の間隔で、腕や布が重なるとそれも含む。'),
        t('女性の下着図では左右とも中心が後ろへずれても、腰の厚みの差は中心の差より小さい。別の補完図では骨盤の厚みの差が逆方向にも出る。'),
        note('採った解消案','外形の中心のずれを、そのまま前面や背面の不足として足さない。腰の断面の前後径と立位の前後バランスを別に扱う。',True))
    body=prose(table(['資料','左 中心','左 厚み','右 中心','右 厚み'],cells,'metrics',(2,5)),
        t('左・右は本人の側。手前の足首を原点に取り、腰 T08 で二次元の外縁を読んだ。複数の区間がある場合は最外端までを使う。','small muted'))
    b.add('lateral','REFERENCE　　／　　断面との照合','横から見た腰　位置と厚みを分けて測る','立位と補完図　／　身長で換算した目安　mm',
          grid([body,notes],'1.26fr 1fr',gap=37),
          '補完図は奥行きの実測図ではない。下着図の腕と腰の境、着衣図の裾が重なる高さでは体表断面の位置も確認する。',
          'views/'+b.rev+'/sections.csv　　／　　T08　　立体の断面全周と二次元の区間を別欄に保存')


def checked(b,path,kind='data'):
    b.track(path,kind)
    return load(path)


def verdict(b):
    assert b.rev in ('r07','r09')
    current=b.rev=='r09'
    edition=draft_num(b.rev)
    review=DV/'qa'
    title='REVIEW　　／　　判定'
    portrait=[]
    for pid in PEOPLE:
        portrait.append(figure(img(b.face(pid,'art'),pid+' 原画'),pid+'　原画'))
        portrait.append(figure(img(b.face(pid),pid+' '+edition),pid+'　'+edition))
    standards=prose('<h3>二人の原画照合は未合格</h3>',
        t('M01 は下瞼直下の二重の明線が弱まった。眉頭から目頭が硬く、鼻柱の点と顎下の角も残る。眼窩上部から鼻根へ自然につながるかが第一の課題。'),
        t('F01 は小鼻の外で面が短く返る。外眼角は鋭く、頬骨へ斜めに渡る明線が強い。下瞼の支えと頬の厚みを一緒に見る必要がある。'),
        note('どこで止めたか','原画の一点に合わせると、別角度で目袋や鼻の深い溝に見える。試作の副作用と未観測の奥行きを残したまま、設計検証の資料として提出する。',True))
    if current:
        standards=prose('<h3>顔の本人らしさは二人とも未合格</h3>',
            t('男性は鼻の横の短い陰が弱まり、下唇から顎へ広くつながる。両眉の間の横線と鼻柱の下の点状の陰は、単一材にしても気にかかる。'),
            t('女性は眉の下の縦の陰が薄れ、顎先への流れはなだらかになった。上瞼の縁が外まで張って見え、視線と口元が原画より硬い。'),
            note('判断した範囲','別の担当が原画、通常撮影、単一材の両光、斜めを照合した。原画にない耳の奥行き、後頭部、衣服下の形は設計上の補完。',True))
    reports=('index-r09','review-r09-local','review-r09-technical') if current else ('review-r07-initial','review-ala-r07','review-sections-r07')
    for f in reports:
        b.track(review/(f+'.md'),'decision')
    b.add('qa',title,'実物で改善した所と、なお残る違い','原画角　／　独立レビューと計測の総合',
          grid([grid(portrait,2,2,gap=10),standards],'1.41fr 1fr',gap=34),
          '両瞳を合わせた後の顔点が読取幅に入っても、眉間、目の下、鼻翼や頬の面がつくる表情までは保証しない。',
          '独立レビュー　　'+link(b.ref('qa/'+reports[0]+'.md'),'顔・全身四面')+'　　／　　'+
          link(b.ref('qa/'+reports[1]+'.md'),'目頭と目尻' if current else '鼻翼')+'　　／　　'+link(b.ref('qa/'+reports[2]+'.md'),'断面・別起動'))
    judgement=[
      ['眉・眼窩','眉間の長い横線が短くなった。内眼角の切れ込みと下瞼の白い面が残る。','外側の開きは抑えた。目尻が鋭く、斜めで頬との境が強い。'],
      ['鼻・口・下顎','口角の上がりは弱まった。鼻柱の下に点状の陰、喉の手前に角がある。','小鼻と鼻孔の暗部が離れた。見上げると陰が重なる。顎先の奥行きは補完。'],
      ['耳根・首','後方の耳根から側頭部に平たい帯。顎下から首への切り返しが急。','後頭部の折れが弱まった。耳垂の下は細く、耳と首の境の短い陰が残る。'],
      ['肩・脇・胸','腕の付け根と肘の内側に溝が見える。A 姿勢で筋肉が移る量は未検証。','肩とブラの紐の境に切れ込み。上腕と体側の狭い隙間は立位と A で異なる。'],
      ['腰・股・脚','パンツの太い縁と腰の隙間、膝前に二段の陰。脚を上げる際の変形は未試験。','横からの骨盤位置と背面の丸みが補完図により異なる。股の生地の追従は未試験。'],
      ['手・足','親指は側面で独立。正背では各指の曲がりがそろう。接地の力は不明。','手首の向きは補完。つま先が均等に並び、趾ごとの荷重や踏み返しは未検証。']]
    if current:
        judgement=[
            ['眉・眼窩','目頭の斜めの陰が弱まった。眉間から鼻根を横切る影と左の縦線が残る。','眉下に広がりが出た。上縁と虹彩の境や、外寄りの細い段が目につく。'],
            ['鼻・口・下顎','顎の上の溝が浅くなった。鼻柱下に暗点が残り、上唇の山が口角まで強い。','下唇下の陰が浅くなった。鼻翼から頬への境が曖昧で、口裂の暗さが強い。'],
            ['耳根・首','耳輪と耳垂は見える。耳根の帯と顎から首に返る面の硬さは残る。','耳垂の見える点は幅内。髪の奥の耳輪と、髪なしの外端の対応は不明。'],
            ['肩・脇・腕','両姿勢で脇の短い陰が弱まった。肩から上腕への広い面の差は小さい。','ブラの袖ぐり直下で細い陰が残る。衣服の裏側が浮くかは判断できない。'],
            ['腰・股・脚','パンツの太い裾と膝前の陰が残る。脚を曲げたときの変形は未検証。','両脚口の突起が弱まった。布端の内側の黒線と右後ろの短い折れが残る。'],
            ['手・足','手の各指の曲がりがそろい、足趾の先が丸い。接地時の荷重は不明。','横からは手首と骨盤が重なる。指や爪の動きと足指の踏み返しは未検証。']]
        for f in ('full','face','edges'):
            b.track(review/('review-r09-'+f+'.md'),'decision')
    b.add('regions',title,'部位ごとに残る課題','見える形と、動かして初めて判定できること',
          prose(table(['領域','男性　M01','女性　F01'],judgement),
             note('再検討の条件','男性は眉の濃淡を外した両側光と鼻根断面、女性は目尻と頬の支持面を通る斜めの断面を優先する。全身では下着の縁と肌を別々に追い、肩・股・指の動きは別工程で評価する。')),
          '見えない形の正解をこの二体だけで決めない。体格差、表情、髪、衣装の追従、運動時の再現は今回の合格範囲に入れない。',
          'DV01　'+edition+'　　／　　正式採用・製品用メッシュ・実ゲームへの移行は保留')
    readings=data(b,review/('visibility-'+b.rev)/'read-classes.csv')
    ledger=[]
    for i in range(1,b.n+1):
        r=f'r{i:02}'
        vals=[]
        for pid in PEOPLE:
            for cat in ['visible','estimate_visible']:
                q=unique(readings,person=pid,revision=r,visibility=cat)
                vals.append(f"{q['in_interval']} / {q['n']}")
                if cat=='visible':
                    vals.append(f"{float(q['median_px']):.2f}")
        ledger.append([draft_num(r),*vals])
    body=prose(table(['原本','男 明瞭','中央','推定','女 明瞭','中央','推定'],ledger,'metrics',(b.n-1,)),
        t('中央は明瞭点の平面距離の中央値。単位は原画 px。原画角の顔は同じカメラ。第1稿は 16 サンプル、第2稿以降は 48 サンプルで撮影した。','small muted'))
    detail=prose('<h3>同じ点を選べたか</h3>',
          t('原画と立体の読取幅の和を取り、横と縦の両方が収まる点を数えた。登録した両瞳と、遮蔽・未観測の点を除いた。'),
          t('第5稿と第6稿の女性は鼻翼の初読が異なる。追跡した 7,700 本の光線は同じ場所に当たり、形が変わらなくても読みは動いた。'),
          note('盲検の限界','別担当の最初の目視、画像差の数値、設計点の投影を分けた。担当者は旧稿や試作も見ている。未知の人物を当てる実験はしていない。',True))
    b.add('log',title,f'{b.n}つの版を通して、点の読み方を確かめる','立体に割り当てた設計点と人の初読を区別',
        grid([body,detail],'1.52fr 1fr',gap=42),
        '読取幅は観測の曖昧さを扱う目安。推定点は明瞭点に合算せず、点の一致を外観の点数に置き換えない。',
        'qa/visibility-'+b.rev+'/read-classes.csv　　／　　'+link(b.ref('qa/review-ala-r06.md'),'同じ形を異なる位置で読んだ例'))
    technology(b)
    access(b)


def technology(b):
    section=checked(b,DV/'qa'/('section-test-'+b.rev+'.json'))
    measurements=[]
    checks=[]
    replay=[]
    distances=[]
    for pid in PEOPLE:
        root,meta=studio(pid,b.rev)
        q=unique(section['studies'],person=pid)
        assert q['input_sha256']['study.blend']==meta['blend_sha256']
        for f in q['input_sha256']:
            b.track(root/f,'evidence',q['input_sha256'][f])
        verify=checked(b,root/'audit.json')
        raw=checked(b,root/'source-audit.json')
        for report,sha in [(verify,meta['blend_sha256']),(raw,meta['source_sha256'])]:
            assert report['sha256']==sha and report['status']=='no_findings_in_scope'
            assert not any(report['external'].values())
        for k,label in [('1','立位'),('2','A')]:
            r=q['frames'][k]
            assert r['verified'] and all(not r[s] for s in ('empty','points_over_rounding_bound','unresolved_points','table_bad_rows'))
            measurements.append([pid+' '+label,f"{r['planes']}",f"{r['curves']}",f"{r['points']:,}",f"{r['max_distance_mm']:.6f}"])
        cal=checked(b,root/'calibration/summary.json')
        assert cal['passed'] and cal['blend_sha256']==meta['blend_sha256']
        checks.append([pid,str(cal['rendered_views']),str(cal['markers']),f"{cal['max_error_px']:.3f}"])
        for obj in sorted(verify['frames']['1']['distance_to_body']):
            label={'Trunks':'パンツ','Briefs':'パンツ','Bra':'ブラ','Eye.R':'右眼','Eye.L':'左眼'}[obj]
            line=[pid+' '+label]
            for pose in '12':
                rec=verify['frames'][pose]['distance_to_body'][obj]
                x=min(rec[tag]['nearest_absolute_mm'] for tag in ['triangle_centers','vertices'])
                line.append(f'{x:.3f}')
            distances.append(line)
        rec=checked(b,DV/'qa'/f'replay-{pid}-{b.rev}.json')
        assert rec['pose_signature_agreement'] and rec['replay_audit_matches_source']
        assert rec['study_sha256']==meta['blend_sha256'] and rec['source_sha256']==meta['source_sha256']
        replay.append([pid,rec['source_commit'][:10],str(sum(len(v) for v in rec['signatures'].values())),'一致'])
    counts=[sum(int(f[k]) for r in section['studies'] for f in r['frames'].values()) for k in ('planes','curves','points')]
    sec=prose('<h3>断面点を体表へ戻す</h3>',
           table(['対象','平面','輪郭','点数','最大差 mm'],measurements,'metrics'),
           t(f'面内の二軸と中心から三次元に戻し、同じ撮影版の体表三角形までの距離を検査。計 {counts[0]:,} 平面、{counts[1]:,} 本、{counts[2]:,} 点。座標の保存精度を考慮した範囲外の点は 0。'),
           note('検査の範囲','断面と撮影原本は同じ形状を指している。採用原画にこの寸法や隠れた形の指定があるわけではない。'))
    cam=prose('<h3>点を撮影して投影と照らす</h3>',
        table(['対象','画角','標識','最大差 px'],checks,'metrics'),
        t('640 px 角の検査画像で標識を再計測。投影の検査幅 1.5 px 以内。人が読んだ顔の許容幅とは別。'),
        '<h3>再生成した両姿勢の形状</h3>',
        table(['対象','生成元','照合数','判定'],replay,'metrics compact'),
        t('メッシュ別・姿勢別の座標、面と頂点の並び、材質割当と形状属性を照合。保存ファイルのバイト列は再生成時に変わる。','small muted'))
    b.add('technical','TECHNICAL　　／　　検査','同じ形を、別起動・別の方法で確かめる','Blender 4.3.2　／　Cycles CPU　／　スクリプト自動実行は無効',
        grid([sec,cam],'1.1fr 1fr',gap=49),
        '編集原本と撮影版はどちらも外部ファイル参照 0 件。同一環境の再生成で検証した。他環境や別版の Blender では未検証。',
        f'qa/section-test-{b.rev}.json　　　calibration/summary.json　　　qa/replay-*-{b.rev}.json')
    contact=prose('<h3>体表に最も近い標本</h3>',
        table(['部品','立位 mm','A 姿勢 mm'],distances,'metrics compact'),
        t('眼球と下着の全頂点・全三角形の重心を標本とし、体表までの最短距離を各姿勢で記録した。','small muted'))
    limits=prose('<h3>確認したこと</h3>',
        t('制作原本・撮影版の両方を保存後に開き直した。対象メッシュはそれぞれ一つにつながり、開放辺、表裏のずれ、自己交差、他のメッシュとの交差を検出しなかった。'),
        t('別工程で三角形の接触と交差を調べた。左の表の距離は離散的な標本に対する値で、連続した二面の厳密な最小距離は示さない。'),
        note('外観と運動の限界','隙間が小さくても、瞼と眼球が自然に接して見えるとは限らない。閉眼の成立、関節の途中の干渉、下着の圧迫やずれ、接地時のつぶれは保証できない。',True))
    b.add('contact','TECHNICAL　　／　　検査','交差がなくても、自然に見えるとは限らない','立位と A 姿勢の二つの静止形状に限定',
        grid([contact,limits],'1fr 1.25fr',gap=54),
        '眉・まぶた・鼻・唇・耳の形と接続の自然さは、単一の灰色材、別角度、面の向き、実断面でも確認する。',
        f'M01・F01　　{b.rev}/audit.json　　／　　'+link(b.ref('qa/README.md'),'検査対象と再実行手順'))


def access(b):
    files=[]
    more=''
    camera='撮影版を開き、同じフレームでカメラを選ぶ。脚や手の陰を隠す画角では近接面の切断に注意する。'
    if b.n==9:
        for path in ('qa/open-files.json','qa/reading-retest.json','REPRODUCE.md','EVIDENCE.md','coverage.csv',
                     'qa/render-contract-r09.md','qa/coverage-sources.json','qa/release_check.py'):
            b.track(DV/path,'replay')
        camera='撮影版の初期カメラは正面。シーンプロパティから DV.art_head を選び、顔の原画角は 1000 角・立位で確認する。'
        more='　　　　'+'　　　'.join(link(b.ref(path),label) for path,label in (
              ('REPRODUCE.md','再現手順'),('EVIDENCE.md','設計78項目'),('qa/open-files.json','4原本の起動'),
              ('qa/reading-retest.json','原画角の再描画'),('qa/render-contract-r09.md','照明と材料')))
    for pid in PEOPLE:
        root,meta=studio(pid,b.rev)
        b.track(root.parent/'source.blend','source',meta['source_sha256'])
        for name,title,sha in ((pid+'/source.blend','制作',meta['source_sha256']),
                               (pid+'/'+b.rev+'/study.blend','撮影',meta['blend_sha256'])):
            files.append([pid+'　'+title,link(b.raw+'/'+name,'保存'),f'{(DV/name).stat().st_size/(1024**2):.1f}',
                          f'<span class="mono">{sha[:16]}</span>'])
    left=prose('<h3>同じ版の編集原本と撮影版</h3>',
          table(['原本','BLEND','MiB','SHA-256 先頭'],files),
          t('リンクは証拠一式の固定コミット。「保存」で .blend を取得し、別名のコピーを開く。男女でファイル名が共通なので、M01 と F01 を別フォルダーに保存する。'),
          note('版の確認','各原本の SHA-256 全桁、カメラ、計測、断面の照合先は '+link(b.ref('M01/'+b.rev+'/readback.json'),'M01')+' と '+link(b.ref('F01/'+b.rev+'/readback.json'),'F01')+' の readback.json に記録。'))
    right=prose('<h3>立体と資料を照らす順序</h3>',
          t('<b>01</b>　制作原本で立位はフレーム 1、A 姿勢は 2。同じ人の二つの静止姿勢を確認する。'),
          t('<b>02</b>　'+camera),
          t('<b>03</b>　断面ビューアで人物・版・姿勢を合わせ、輪郭を選ぶ。XYZ と面内の UV は mm 単位で CSV に保存できる。'),
          t('<b>04</b>　'+link(b.ref('qa/hybrid.md'),'局所のベースと制御')+'、'+link(b.ref('M01/README.md'),'男性の生成')+'、'+link(b.ref('F01/README.md'),'女性の生成')+' から変更前と照合する。'),
          note('利用範囲','設計資料の照合まで。実ゲーム 0 / 115。正式採用、製品実装、main への変更は行っていない。',True))
    b.add('files','FILES　　／　　再現','原本を開き、断面と撮影位置をたどる','ブラウザーでファイルを保存　／　Blender 4.3.2',
          grid([left,right],'1.04fr 1fr',gap=51),
          '資料内のリンクは元データの固定版を指す。再生成するときは空の作業先を使い、保存済みの原本と分ける。',
          '固定した根拠　　'+link(INDEX+'/tree/'+b.commit+'/'+ROOT,b.commit)+more)
