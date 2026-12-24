"""Follow the whole first blink in both edited and unedited upper lids, without image interpolation."""
from atlas import *
from film import silent
import subprocess

TICKS=range(9,25)
COLUMNS=('focus','glide')
PRIOR=(11,12,13,14,17,20)
TITLES={'focus':'初回の被覆','glide':'早く解放'}
SOURCES=('focus','release','glide')

def crosscheck(out):
    recs=table(out/'interval.csv')
    fields=table(out/'valleys.csv')
    def key(r):
        return r['subject'],r['trial'],int(r['frame']),r['side']
    obs={key(r):r for r in recs}
    assert len(obs)==len(recs)==192 and len(fields)==11712
    def keep(seq):
        return [v for v in seq if int(v['frame']) in PRIOR]
    for csv_name,rows in [('interval.csv',recs),('valleys.csv',fields)]:
        held=keep(table(ROOT/'data/glide'/csv_name))
        assert held==keep(rows) and len(held)==(72 if rows is recs else 72*61)
    timings={k:{(r['subject'],float(r['frame'])):r for r in table(ROOT/'data'/k/'times.csv')} for k in SOURCES[1:]}
    by_key={k:[] for k in obs}
    for row in fields:
        by_key[key(row)].append(row)
    time={}
    peaks=[]
    for p in SUBJECTS:
        original={float(r['frame']):r for r in table(ROOT/f'data/scene/{p}-mono-times.csv')}
        for t in TICKS:
            ref=original[t]
            assert ref['valid_contact']=='1'
            time[p,t]=ref
            for k in SOURCES:
                mesh=ref['mesh']
                if k!='focus':
                    active=timings[k][p,t]
                    assert active['valid_contact']=='1' and float(active['other_delta_mm'])==float(active['rim_delta_mm'])==0
                    assert all(ref[w]==active[w] for w in ('closure','yaw_deg','pitch_deg','upper_R','lower_R','upper_L','lower_L'))
                    assert active['before']==mesh
                    mesh=active['after']
                for side in 'RL':
                    row=obs[p,k,t,side]
                    assert row['mesh']==mesh
                    seq=by_key[p,k,t,side]
                    assert [int(r['t_pct']) for r in seq]==list(range(20,81))
                    values=[float(r['outer_dip_mm']) for r in seq]
                    assert np.median(values)==float(row['median']) and max(values)==float(row['max_dip'])
                    assert int(row['marker_count'])==sum(int(r['marker_visible']) for r in seq)
        for k in SOURCES:
            for side in 'RL':
                def high(steps):
                    return max((obs[p,k,t,side] for t in steps),key=lambda r:float(r['median']))
                a,b=high(PRIOR),high(TICKS)
                peaks.append(dict(subject=p,trial=k,side=side,six_frame=a['frame'],six_peak=a['median'],
                               all_frame=b['frame'],all_peak=b['median'],full_peak_outside_six=int(int(b['frame']) not in PRIOR),
                               station_max_at_peak=b['max_dip'],location_pct=b['max_pct']))
    return obs,time,peaks

def raw(k,p,t):
    if t in PRIOR:
        group='glide' if k=='glide' else 'focus' if t in (12,14) else 'release/before'
        return Path('media')/group/f'{p}-mono-pose{t:03d}.png'
    return Path('frames')/k/f'{p}-mono-front-{t:03d}.png'

def scene(out,obs,timing):
    for i,t in enumerate(TICKS):
        for p in SUBJECTS:
            for k in COLUMNS:
                name=raw(k,p,t)
                image=rgb((ROOT if t in PRIOR else out)/name)
                assert image.shape==(304,640,3)
                r=timing[p,t]
                yield dict(frame=t,source_seconds=round((t-1)/24,6),video_seconds=i/4,subject=p,trial=k,
                           closure=r['closure'],yaw_deg=r['yaw_deg'],pitch_deg=r['pitch_deg'],
                           median_R=obs[p,k,t,'R']['median'],median_L=obs[p,k,t,'L']['median'],
                           surface=obs[p,k,t,'L']['mesh'],image=name.as_posix(),raw_rgb_sha256=sha(image)),image

def movie(out,tmp,obs,timing):
    tmp.mkdir(parents=True,exist_ok=True)
    w,h=1360,904
    stamps=[]
    for rec,data in scene(out,obs,timing):
        p,k,t=rec['subject'],rec['trial'],rec['frame']
        stamps.append(rec)
        if p==SUBJECTS[0] and k==COLUMNS[0]:
            im=Image.new('RGB',(w,h),INK)
            d=ImageDraw.Draw(im)
            label(d,32,20,'LIVS    /    H02     +     FULL BLINK',19,GOLD,'m')
            label(d,w-32,20,f'F{t:02d}     /     09 - 24       24 fps  >  4 fps      1/6 x',18,LIGHT,'m','rt')
            for j,name in enumerate(COLUMNS):
                label(d,32+656*j,55,TITLES[name],28,IVORY,'b')
                label(d,672+656*j,62,name+'  /  mono',19,GOLD,'m','rt')
        x,y=32+656*COLUMNS.index(k),104+SUBJECTS.index(p)*358
        label(d,x,y,f"{p}   blink {float(rec['closure'])*100:5.1f} %",19,LIGHT,'m')
        label(d,x+640,y,f"R {float(rec['median_R']):+7.4f}      L {float(rec['median_L']):+7.4f} mm",19,IVORY,'m','rt')
        im.paste(Image.fromarray(data),(x,y+30))
        if p==SUBJECTS[-1] and k==COLUMNS[-1]:
            for n in TICKS:
                x=32+81*(n-9)
                d.rectangle((x,824,x+75,831),fill=GOLD if n==t else MUTED)
            label(d,32,852,'本人の右眼 R・左眼 L　／　各61断面で測った上瞼の谷の中央値（設計値）　　画像の右が本人の左眼',19,IVORY)
            label(d,w-32,854,'Blender   /   CPU',17,LIGHT,'m','rt')
            im.save(tmp/f'f{t-8:03d}.png',compress_level=1)
    write(out/'frames.csv',stamps)
    stream,pts,err=silent(tmp,out/'H02-blink.mp4',w,h,len(TICKS),4)
    report=dict(stream=stream,pts=pts,decoded_mae_8bit=err)
    (out/'check.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FULL BLINK',stream,'MAE',max(err))

def plate(out,obs):
    im,d=page(1660,1508,'16   /   TIME','開き直る直前の上瞼',
            '本人左眼を等倍で切り出し。数字は61断面で測った谷の中央値（設計mm）。折れの見え方や色の濃さとは別の量。')
    for j,p in enumerate(SUBJECTS):
        top=185+630*j
        label(d,42,top,p,27,INK,'b')
        for m,t in enumerate([9,12,14,20,21,22,23,24]):
            x=176+180*m
            label(d,x+86,top+5,f'f{t:02d}',19,TEAL if t in PRIOR else BRICK,'m','mt')
            for n,k in enumerate(COLUMNS):
                y=top+42+166*n
                if m==0:
                    label(d,42,y+42,TITLES[k],19,INK,'b')
                    label(d,42,y+76,k,16,MUTED,'m')
                src=(ROOT if t in PRIOR else out)/raw(k,p,t)
                with Image.open(src) as eye:
                    im.paste(eye.crop((399,92,571,217)).convert('RGB'),(x,y))
                v=float(obs[p,k,t,'L']['median'])
                label(d,x+86,y+133,f'{v:+.4f}',18,INK if n==0 else TEAL,'m','mt')
        y0=top+559
        def xy(t,v):
            return (196+round(1380*(t-9)/15),y0-round(v*264))
        for a in (0,.3,.6):
            x,y=xy(9,a)
            label(d,x-24,y,f'{a:.1f}',16,MUTED,'m','rm')
            d.line((x,y,1576,y),fill=LINE,width=2)
        for t in TICKS:
            x,y=xy(t,0)
            label(d,x,y+16,f'f{t:02d}',17,TEAL if t in PRIOR else BRICK,'m','mt')
        for k,c in zip(COLUMNS,(INK,TEAL)):
            dots=[xy(t,float(obs[p,k,t,'L']['median'])) for t in TICKS]
            d.line(dots,fill=c,width=3)
            for x,y in dots:
                if k=='focus':
                    d.rectangle((x-6,y-6,x+6,y+6),fill=c)
                else:
                    d.ellipse((x-5,y-5,x+5,y+5),fill=c,outline=IVORY)
    footer(im,d,'■ 濃紺は初回、● 緑は早期解放。横軸の赤字は追加の10時刻、緑字は先に調べた6時刻。母集団は同じ開閉の16コマ。')
    im.save(out/'overview.png')

def check(out):
    obs,timing,peaks=crosscheck(out)
    assert table(out/'peaks.csv')==[{k:str(v) for k,v in r.items()} for r in peaks]
    rows=table(out/'frames.csv')
    assert len(rows)==64
    assert rows==[{k:str(v) for k,v in r.items()} for r,_ in scene(out,obs,timing)]
    for p in SUBJECTS:
        for k in COLUMNS:
            seq=[r for r in rows if r['trial']==k and r['subject']==p]
            assert seq[0]['raw_rgb_sha256']==seq[-1]['raw_rgb_sha256']
            assert seq[0]['surface']==seq[-1]['surface']
    stream,=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_entries',
        'stream=codec_type,codec_name,width,height,nb_read_frames,avg_frame_rate,duration',
        '-of','json',str(out/'H02-blink.mp4')]))['streams']
    trial=json.loads((out/'check.json').read_text())
    assert stream==trial['stream'] and (stream['codec_name'],stream['width'],stream['height'])==('h264',1360,904)
    assert stream['nb_read_frames']=='16' and stream['avg_frame_rate']=='4/1' and float(stream['duration'])==4
    assert trial['pts']==[i/4 for i in range(16)] and len(trial['decoded_mae_8bit'])==16
    print('BLINK: 64 RGB and pose links, 192 profiles, 11712 samples, 72 prior profiles matched, all 4 endpoints restored')

if __name__=='__main__':
    if sys.flags.optimize:
        raise SystemExit('Re-enable Python assertions')
    out=Path(sys.argv[1])
    if len(sys.argv)==3:
        obs,time,peaks=crosscheck(out)
        write(out/'peaks.csv',peaks)
        plate(out,obs)
        movie(out,Path(sys.argv[2]),obs,time)
    check(out)
