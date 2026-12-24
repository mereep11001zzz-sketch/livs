"""Validate the evidence against the archived samples rather than the figure labels."""
from atlas import *
from appearance import measure
from fractions import Fraction
import subprocess,re

def movie():
    base=ROOT/'media'
    video=base/'H02-motion.mp4'
    stream,=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-count_frames','-show_streams','-show_entries',
        'stream=codec_type,codec_name,width,height,nb_read_frames,avg_frame_rate,duration',
        '-of','json',str(video)]))['streams']
    assert stream['codec_type']=='video' and stream['codec_name']=='h264'
    assert stream['width']==720 and stream['height']==864 and stream['nb_read_frames']=='96'
    assert Fraction(stream['avg_frame_rate'])==24 and float(stream['duration'])==4
    inspection=json.loads((base/'film-verify.json').read_text())
    assert stream==inspection['stream']
    assert len(inspection['decoded_mae_8bit'])==inspection['frames']==96
    rows=table(base/'film-frames.csv')
    assert [(r['subject'],int(r['frame'])) for r in rows]==[(p,t) for t in range(1,97) for p in SUBJECTS]
    for p in SUBJECTS:
        timeline={float(r['frame']):r for r in table(ROOT/f'data/scene/{p}-base-times.csv')}
        samples=[r for r in rows if r['subject']==p]
        for r in samples:
            t=int(r['frame'])
            f=timeline[t]
            assert float(r['seconds'])==round((t-1)/24,6)
            assert [r[k] for k in ('blink','yaw','pitch','surface')]==[f[k] for k in ('closure','yaw_deg','pitch_deg','mesh')]
            if t in (1,12,14,37,63,96):
                assert r['raw_rgb_sha256']==sha(rgb(base/f'raw/{p}-base-pose{t:03d}.png'))
        distinct=len({x['raw_rgb_sha256'] for x in samples})
        assert distinct==inspection['subjects'][p]['unique_rgb'] and distinct>10
        assert samples[0]['raw_rgb_sha256']==samples[-1]['raw_rgb_sha256']
    print('MOTION 96 decoded timepoints, one video stream, 24 fps, 192 mesh references, 12 raw RGB checks')

def colour():
    results=[]
    for p in SUBJECTS:
        for stage in ['edge','tone']:
            results.extend(measure(p,stage,ROOT/f'media/{stage}/{p}-{stage}-front.png'))
    expected=table(ROOT/'data/tone/appearance.csv')
    assert len(results)==len(expected)==56
    for a,b in zip(results,expected):
        assert {k:str(v) for k,v in a.items()}==b,b
    print('COLOUR 2 subjects, 2 materials, 14 matched regions each')

def links():
    count=0
    for f in ROOT.glob('*.md'):
        for url in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if url.startswith(('https://','http://','#','../')):
                continue
            path=ROOT/url.partition('#')[0]
            assert path.exists(),(f,url)
            count+=1
    print('STUDY LINKS',count)

if __name__=='__main__':
    if sys.flags.optimize:
        raise SystemExit('Do not disable Python assertions')
    movie()
    from blink_movie import check
    check(ROOT/'blink')
    from window_plate import load
    load(ROOT/'blink')
    from action_proof import render_comparison
    render_comparison(ROOT/'action',ROOT/'action/view',False)
    colour()
    links()
