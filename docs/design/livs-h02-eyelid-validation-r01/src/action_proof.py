"""Compare only like-for-like exposures. Bind the final timed slates to the moving palette study."""
from atlas import *
from appearance import measure
from film import silent
import subprocess

HOLD=(1,12,14,37,63,96)
ORDER=[('front',1,'正面'),('detail',1,'本人左眼の拡大'),('oblique',1,'斜め'),
       ('front',14,'閉眼'),('front',37,'視線を上へ'),('front',63,'視線を下へ')]
W,H=880,1064

def records(folder):
    active=table(folder/'links.csv')
    keys={(r['subject'],float(r['frame']),r['side']):r for r in active}
    assert len(keys)==len(active)==860
    focus={(r['check'][:3],float(r['time']),r['side']):r for r in table(ROOT/'data/focus/focus-times.csv') if r['check'].endswith('base')}
    assert set(keys)==set(focus)
    for key,a in keys.items():
        b=focus[key]
        assert a['seven_supports']==b['geometry'] and not b['alerts'] and float(a['err_deg'])<=.001
    for p in SUBJECTS:
        for line in table(ROOT/f'data/scene/{p}-base-times.csv'):
            for side in 'RL':
                r=keys[p,float(line['frame']),side]
                assert r['closure']==line['closure'] and r['mesh']==line['mesh'] and line['valid_contact']=='1'
        info=json.loads((folder/f'mcp/{p}-base.json').read_text())
        assert info['sha256']==hashlib.sha256((folder/f'{p}-base.blend').read_bytes()).hexdigest()
    return keys

def render_comparison(folder,out,draw):
    coords=records(folder)
    report=[]
    fields=[]
    for p in SUBJECTS:
        items=[]
        for shot,t,title in ORDER:
            old=ROOT/'media/focus'/(f'{p}-base-{shot}.png' if t==1 else f'{p}-base-pose{t:03d}.png')
            new=out/'pair'/f'{p}-base-{shot}-{t:03d}.png'
            a,b=rgb(old),rgb(new)
            assert a.shape==b.shape==((400,840,3) if t==1 else (304,640,3))
            report.append(dict(subject=p,view=shot,frame=t,skin=coords[p,t,'L']['mesh'],
                           prior=sha(a),transfer=sha(b),**diff(a,b)))
            for stage,frame,label_text in (('focus',old,'仕上げ形'),('action',new,'材質を変更')):
                desc=title+'　'+label_text
                if t==1 and shot=='front':
                    values=list(measure(p,stage,frame))
                    fields+=values
                    desc+=f"　原画とのRGB差 {values[0]['mae']:.2f}"
                items.append((desc,frame))
        if draw:
            grid(out,p+'-pair.png','21   /   MOTION',p+'　同じ眼瞼に材質を移す',
                 '左が仕上げ形、右が肌・虹彩・眉土台を調整した動作原本。上3段は開眼、下3段は同じフレームの比較。',
                 '肌の色は頂点に固定。目頭の追加面は使用していない。正面の数値は原画の瞳の中点を中心とした範囲の8ビット絶対差。',
                 items,w=760,h=362)
        prior={r['tag']:r['mae'] for r in fields if r['subject']==p and r['stage']=='focus'}
        study={r['tag']:r['mae'] for r in fields if r['subject']==p and r['stage']=='action'}
        worse=[k for k in prior if k!='field' and prior[k]<study[k]]
        print('ACTION COLOR',p,prior['field'],study['field'],'worse',worse)
    for name,rows in [('pair.csv',report),('color.csv',fields)]:
        if draw:
            write(out/name,rows)
        else:
            assert table(out/name)==[{k:str(v) for k,v in r.items()} for r in rows]
    if draw and (out/'stills').exists():
        ref=json.loads((ROOT/'inputs/registration.json').read_text())
        src=Image.open(ROOT/ref['path'])
        items=[]
        for p in SUBJECTS:
            x,y=ref[p]['origin']
            a,b=round(x-80),round(y-38)
            concept=src.crop((a,b,a+160,b+76)).resize((800,380),Image.Resampling.NEAREST)
            items.extend([(p+'　採用原画B　160 × 76 px',concept),
                         (p+'　動作原本の中立　800 × 380 px',out/f'stills/{p}-base-001.png')])
        grid(out,'reference.png','22   /   B','原画Bと動作原本の中立形',
             '原画下段の目の位置を基準に同じ大きさで配置。右は動作映像の第1フレームと同じレンダー。',
             '正面の見える形と色だけを比較する。目頭・眉の形、髪の影、頬との移り変わりに差が残る。奥行きや本人の同一性は未確定。',
             items,w=800,h=380)

def slate(t,eyes,rows):
    im=Image.new('RGB',(W,H),INK)
    d=ImageDraw.Draw(im)
    label(d,40,24,'LIVS    /    HUMAN LIV    +    H02',19,GOLD,'m')
    label(d,W-40,24,f'{t:02d} / 96     24 fps',18,LIGHT,'m','rt')
    task=('中立' if t<=9 else '閉眼と再開眼' if t<=24 else '視線を上へ' if t<=42 else
          '正面へ' if t<=53 else '視線を下へ' if t<=67 else '正面へ' if t<=76 else
          '2回目の瞬き' if t<=93 else '中立に復帰')
    label(d,40,56,task,31,IVORY,'b')
    label(d,W-40,67,'眼瞼と眼窩の動作試験',19,LIGHT,'r','rt')
    for j,p in enumerate(SUBJECTS):
        r=rows[p,t,'L']
        y=115+j*435
        label(d,40,y,p,21,GOLD,'m')
        label(d,W-40,y,f"blink  {float(r['closure'])*100:5.1f}%        yaw  {float(r['yaw_deg']):+5.1f}        pitch  {float(r['pitch_deg']):+5.1f}",19,IVORY,'m','rt')
        assert eyes[p].shape==(380,800,3)
        im.paste(Image.fromarray(eyes[p]),(40,y+33))
    d.rectangle((40,993,840,998),fill=MUTED)
    d.rectangle((40,993,40+round(t*800/96),998),fill=GOLD)
    label(d,40,1019,'Blender 4.3.2   /   Cycles CPU',16,LIGHT,'m')
    label(d,W-40,1016,'閉鎖率・左右角・上下角　　角度は度',17,LIGHT,'r','rt')
    return im

def film(folder,source,out,tmp):
    rows=records(folder)
    tmp.mkdir(exist_ok=True,parents=True)
    (out/'stills').mkdir(exist_ok=True,parents=True)
    stamps=[]
    for t in range(1,97):
        eyes={}
        for p in SUBJECTS:
            f=source/f'{p}-base-{t:03d}.png'
            eyes[p]=rgb(f)
            ref=rows[p,t,'L']
            stamps.append(dict(subject=p,frame=t,seconds=round((t-1)/24,6),closure=ref['closure'],
                               yaw_deg=ref['yaw_deg'],pitch_deg=ref['pitch_deg'],surface=ref['mesh'],
                               right=rows[p,t,'R']['seven_supports'],left=ref['seven_supports'],raw_rgb=sha(eyes[p])))
            if t in HOLD:
                shutil.copyfile(f,out/'stills'/f.name)
        im=slate(t,eyes,rows)
        im.save(tmp/f'f{t:03d}.png',compress_level=1)
    write(out/'motion.csv',stamps)
    stream,pts,err=silent(tmp,out/'H02-action.mp4',W,H,96,24)
    report=dict(stream=stream,pts=pts,decoded_mae_8bit=err)
    (out/'check.json').write_text(json.dumps(report,indent=2)+'\n')
    print('ACTION VIDEO',len(stamps),'captures',stream['width'],stream['height'],'fps',stream['avg_frame_rate'],
          'frames',len(err),'max frame MAE',max(err))

def verify(folder,out):
    source=records(folder)
    render_comparison(folder,out,False)
    record=table(out/'motion.csv')
    assert len(record)==192
    assert [(r['subject'],int(r['frame'])) for r in record]==[(p,t) for t in range(1,97) for p in SUBJECTS]
    stream,=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_entries',
        'stream=codec_type,codec_name,width,height,nb_read_frames,avg_frame_rate,duration',
        '-of','json',str(out/'H02-action.mp4')]))['streams']
    report=json.loads((out/'check.json').read_text())
    assert stream==report['stream'] and stream['codec_type']=='video' and stream['codec_name']=='h264'
    assert (stream['width'],stream['height'])==(W,H)
    assert stream['nb_read_frames']=='96' and stream['avg_frame_rate']=='24/1' and float(stream['duration'])==4
    assert len(report['decoded_mae_8bit'])==len(report['pts'])==96
    assert np.max(abs(np.arange(96)/24-report['pts']))<=1e-6
    for r in record:
        p,t=r['subject'],int(r['frame'])
        assert float(r['seconds'])==round((t-1)/24,6)
        k=source[p,t,'L']
        assert [r[f] for f in ('closure','yaw_deg','pitch_deg')]==[k[f] for f in ('closure','yaw_deg','pitch_deg')]
        assert r['surface']==k['mesh'] and r['left']==k['seven_supports'] and r['right']==source[p,t,'R']['seven_supports']
        if t in HOLD:
            assert r['raw_rgb']==sha(rgb(out/f'stills/{p}-base-{t:03d}.png'))
    for p in SUBJECTS:
        frames=[r['raw_rgb'] for r in record if r['subject']==p]
        assert frames[0]==frames[-1] and len(set(frames))>10
        print('ACTION SEALED',p,len(set(frames)),'distinct frames, both endpoints equal')
    print('ACTION 860 support links, 12 material pairs, 192 animation records and 12 stills verified')

def compare(out):
    prior=ROOT/'action/view'
    pixels=[]
    names={p.relative_to(prior) for p in prior.rglob('*.png')}
    assert len(names)==27 and names=={p.relative_to(out) for p in out.rglob('*.png')}
    for name in sorted(names):
        a,b=rgb(prior/name),rgb(out/name)
        pixels.append(dict(path=name.as_posix(),original=sha(a),rerendered=sha(b),**diff(a,b)))
    write(out/'pixels.csv',pixels)
    assert not any(r['pixels_changed'] for r in pixels)
    for name in ('motion.csv','color.csv','pair.csv','check.json'):
        assert (prior/name).read_bytes()==(out/name).read_bytes(),name
    print('ACTION comparison matched: 27 actual images and charts, 192 frame hashes and timing, 12 pairs, color measurements and decoded MAE')

if __name__=='__main__':
    if sys.flags.optimize:
        raise SystemExit('Re-enable Python assertions')
    folder,out=map(Path,sys.argv[1:3])
    if len(sys.argv)==5:
        film(folder,Path(sys.argv[3]),out,Path(sys.argv[4]))
        render_comparison(folder,out,True)
    verify(folder,out)
    if sys.argv[-1]=='compare':
        compare(out)
