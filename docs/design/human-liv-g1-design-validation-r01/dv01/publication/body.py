"""Matched natural, posed and detail plates. The studio frames are never reflected."""
from layout import DV, NAMES, PEOPLE, HEIGHT, LABELS, t, table, figure, v, grid, prose, note, img, studio
from plots import load, rows, cut, draw_axis


def bodies(b,pid,study):
    group=pid+'　　／　　全身'
    male=pid=='M01'
    name=NAMES[pid]
    p=b.panel
    root,meta = studio(pid,b.rev)
    pose='男性パンツ' if male else '女性ブラ・パンツ'
    # One crop for both subjects' natural stances, including the feet.
    panels = [p(pid,'body_'+k,LABELS[k],box=(.261,0,.739,1)) for k in ('front','left','right','back')]
    b.add(pid+'-body',group,name+'　立位の四面','同じ正投影　／　'+pose+'は体表と別に保存',
          grid(panels,4),
          '正背の肩と骨盤の幅を比べ、左右で骨盤・手首・踵の前後関係をたどる。側面の向きは本人を基準とした。',
          pid+'　　body_front / left / right / back　　／　　f 1　　撮影原本の SHA-256 先頭　'+meta['blend_sha256'][:16])
    oblique = p(pid,'body_q','自然立位','本人右前 33°',box=(.278,0,.722,1))
    proj = p(pid,'body_front','同じ図に設計中心を表示','補完',box=(.247,0,.753,1))
    axes = draw_axis(pid,b.rev)
    # .506 of a 2,080 mm front image gives a 319:630 aspect ratio.
    proj = proj.replace('</div><figcaption>',axes.replace('<div class="img clear">','').removesuffix('</div>')+'</div><figcaption>',1)
    vals = rows(root/'measure/lengths.csv')
    names=[('shoulder','elbow','肩 → 肘'),('elbow','wrist','肘 → 手首'),('wrist','palm','手首 → 掌'),
           ('hip','knee','股 → 膝'),('knee','ankle','膝 → 足首'),('ankle','toe','足首 → 足先')]
    spans=[]
    for a,c,label in names:
        item=[]
        for side in ('R','L'):
            q=next(z for z in vals if z['a']==a+'.'+side and z['b']==c+'.'+side and z['frame']=='1')
            item.append(f"{float(q['euclidean_mm']):.1f}")
        spans.append([label]+item)
    content=prose('<h3>中心どうしの直線距離</h3>',
            t('図の丸は内部中心の案。線は位置の関係を示す。下表の寸法は三次元の距離で、手先や足先の外面までの長さとは異なる。'),
            table(['区間','本人右 mm','本人左 mm'],spans,'metrics'),
            note('原画からは決まらないこと','骨の外形、軟骨の厚み、関節の回転軸や筋の付着面。中心の位置とその周囲の余裕は、断面で別々に検討する。',True))
    b.add(pid+'-axis',group,'斜めから量感を見て、正面に内部中心を置く','橙の点は設計上の中心　／　緑の線は位置関係',
          grid([oblique,proj,content],'1fr 1.09fr 1.67fr',gap=28),
          '肩から先の位置は両腕を広げると変わる。手指・足趾については各区間ごとの設計点と、面を貫く実断面を保存した。',
          pid+'　　internal/joint-clearance.csv　＋　measure/lengths.csv　　／　　体表は実投影、中心は配置案')
    panels=[p(pid,'body_'+k,LABELS[k],frame=2,box=(.098,.03,.902,.97)) for k in ('front','back')]
    sides=[p(pid,'body_'+k,LABELS[k],frame=2,box=(.365,.03,.635,.97)) for k in ('left','right')]
    b.add(pid+'-pose',group,'A ポーズの四面　腕を広げたときの脇と肩','同一メッシュのフレーム 2　／　各図の縦の縮尺は同じ',
          grid([panels[0],sides[0],sides[1],panels[1]],'804fr 270fr 270fr 804fr',gap=9),
          '原画に A ポーズの指定はない。腕の角度、肩口の量感と布端の関係を設計用に比較した。途中のフレームの挙動は未検証。',
          pid+'　　同じ撮影原本とカメラ　　／　　肩の外転に伴う筋・関節・布の実際の運動は未検証')
    top=[]
    for f in (1,2):
        for key in ('top','bottom'):
            # Pad both stances with the same transverse field. Lower fill is supplementary.
            top.append(p(pid,'body_'+key,('自然立位' if f==1 else 'A ポーズ')+'　'+LABELS[key],
                         '下方光あり' if key=='bottom' else '標準光',
                         frame=f,mode='bottom' if key=='bottom' else 'main',box=(.05,.354,.95,.646)))
    b.add(pid+'-ends',group,'上下面　手と肩、足裏の前後位置を確かめる','上面は画面右が ＋X、下面は −X。どちらも前方は画面上',
          grid(top,2,2),
          '下面は標準の光に下からの拡散光を足した。元の照明による下面も保存している。足裏の形から荷重分布までは決められない。',
          pid+'　　body_top / body_bottom　　／　　全図の横 1,872 mm　　身長基準・カメラの向きは固定')
    panels=[p(pid,k,label,short,frame=f) for f,short in [(1,'立位'),(2,'A ポーズ')]
            for k,label in [('shoulder_R','本人右の脇'),('shoulder_back','肩甲帯'),('pelvis','骨盤と大腿')]]
    b.add(pid+'-joins',group,'肩と脇、骨盤と大腿　同じ位置を二姿勢で比べる','上段は立位　／　下段は A ポーズ',
          grid(panels,3,2),
          '男性は肩から上腕の面の切り替えと、パンツの裾に沿う濃い縁が残る。脚を開いた動作や布の引きつれは未検証。' if male else
          '女性は肩紐脇の窪みと、肩へ続く溝に注意。パンツの脚口と大腿の関係は、立位と A ポーズの範囲で検査した。',
          pid+'　　shoulder_R 436　／　shoulder_back 796　／　pelvis 740　　単位 mm')
    if not study:
        pairs=[]
        for k,label,f in [('body_q','斜め',1),('shoulder_R','肩・立位',1),('shoulder_R','肩・A',2),('knee','膝',1)]:
            box=(.284,.061,.716,.939) if k=='body_q' else None
            pairs.append([p(pid,k,label,('保存光' if mode=='main' else '反転光'),mode=mode,frame=f,box=box)
                          for mode in ['main','clothed']])
        b.add(pid+'-fill',group,'陰の位置を変えて肩と膝の量感を見直す','下段は照明だけを左右反転　／　身体と下着は同じ材質・位置',
              grid([q[j] for j in (0,1) for q in pairs],4,2),
              '前後の厚みは腰と膝の断面も参照する。陰が移る箇所をそのまま窪みや布の貫通とは判定しない。',
              pid+'　　relief/clothed　　／　　別光は全身と下着の灰色材質を保持　　／　　24 サンプル')
    hand=[p(pid,f'hand_{s}_{k}',('右手' if s=='R' else '左手')+'　'+tag,
            '自然立位',box=(.045,.04,.955,.96))
          for s in ('R','L') for k,tag in [('front','正面'),('back','背面'),('right' if s=='R' else 'left','外側'),('q','斜め')]]
    b.add(pid+'-hand',group,'母指と四指　左右別に指の重なりを見る','同じ手の正面・背面・外側・斜め　／　左右を反転して流用していない',
          grid(hand,4,2),
          '指間の谷、母指の付け根、掌と手首が切り替わる位置を観察する。自然立位で重なる指の長さを投影だけで決めない。',
          pid+'　　hand_R / hand_L　　／　　指の断面は CP11　　／　　握り、爪の実厚、腱の通り道は未検証')
    # Paired A-pose upper limb views use enlarged optical frame if a fingertip reaches beyond the base.
    arms=[p(pid,'arm_'+s+'_'+k,('本人右' if s=='R' else '本人左')+'　'+tag,frame=2,mode='arm',box=(.245,0,.755,1))
          for s in ('R','L') for k,tag in [('dorsal','背側'),('ventral','掌側')]]
    b.add(pid+'-arms',group,'A ポーズ　前腕と指先を通して見る',
          '手指が初期枠を出るため同じ軸で 896 mm まで拡張' if male else '元の 848 mm 枠に指先まで収まることを確認',
          grid(arms,4),
          '上肢に合わせた別の投影軸。斜線があるところは視野の手前で切れた体表。肘を曲げたときの皮膚や腱の動きは未検証。',
          pid+'　　arm_R / arm_L　　／　　arms/margins.json　　枠から外れる頂点数と縁の余裕を記録')
    leg=[p(pid,'leg_'+s+'_'+k,('右脚' if s=='R' else '左脚')+'　'+tag,box=(.346,.02,.654,.98)) for s in ('R','L')
         for k,tag in [('front','正面'),('right' if s=='R' else 'left','外側'),('back','背面')]]
    b.add(pid+'-legs',group,'立位の下肢　膝と足首の軸をたどる','全て 1,070 mm の正投影枠から同じ範囲を表示',
          grid(leg,6,gap=9),
          '脚の手前の面と、向こう側の脚が重なる部分は区別して読む。膝の向きと踵の接続は曲げた状態でも別に確かめる必要がある。',
          pid+'　　leg_R / leg_L　　／　　斜線はカメラの開始面での断面　　／　　CP12〜CP15')
    foot=[]
    for s in ('R','L'):
        for k,tag in [('front','趾先'),('right' if s=='R' else 'left','外側'),('left' if s=='R' else 'right','内側'),('bottom','足裏')]:
            foot.append(p(pid,'foot_'+s+'_'+k,('右足' if s=='R' else '左足')+'　'+tag,
                          '下方光あり' if k=='bottom' else '',mode='bottom' if k=='bottom' else 'main'))
    b.add(pid+'-foot',group,'足の内外と足裏　踵から趾先まで','左右の足を同じ 384 mm 枠で撮影　／　下面では前が上',
          grid(foot,4,2),
          '足底の接触面積や圧力はこの図から判定できない。足の厚みと隙間は、同じ床高を通る断面と合わせて読む。',
          pid+'　　foot_R / foot_L　　／　　横からは反対の足との間に開始面を置いた　　／　　上面と踵の図も別途収録')
