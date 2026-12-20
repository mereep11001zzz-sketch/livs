"""FL-1 / FL-2. Paired Win64 frames. The mask includes brows and shaded skin."""
import argparse, csv, hashlib, io, json, shutil
from pathlib import Path

import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('evidence', type=Path)
p.add_argument('--collect', type=Path, help='original run with lossless frames')
args = p.parse_args()
ev = args.evidence
if not __debug__: raise RuntimeError('enable assertions')
log = (args.collect/'run.jsonl' if args.collect else ev/'groom-run.jsonl')
shots = {}
for row in map(json.loads, log.read_bytes().splitlines()):
    if row['event']=='frame':
        shots[row['stage']] = row
def extract(row):
    name = '%04d.png' % row['n']
    dest = ev/'frames'/name
    if args.collect:
        shutil.copyfile(args.collect/name, dest)
    with Image.open(dest) as im:
        assert im.size == (1152, 648)
        rgb = np.asarray(im.convert('RGB'), dtype=np.int32)[62:628,8:876]
    r, g, b = rgb.transpose(2,0,1)
    y = (54*r+183*g+19*b)>>8
    mask = (r>b+5)&(r>g+3)&(r<165)&(g<126)&(b<112)
    return y,mask

s = io.StringIO()
w = csv.writer(s,lineterminator='\n')
w.writerow('style,side,lod,triangles,luster,matte,fall,brightened_pct,mean_gain,luster_iou_pct,fall_iou_pct'.split(','))
for style in range(1,4):
    data = {}
    for lod in range(2):
        light,matte,fall = rows = [shots[f'{name}-{style}-{lod}'] for name in ('luster','matte','fall')]
        assert light['config'] == matte['config'] and light['span']==matte['span']
        assert [x['matte'] for x in rows] == [False,True,False]
        assert abs(light['config']['zoom']-1.02)<1e-6 and abs(fall['config']['zoom']-1.56)<1e-6
        for x in rows:
            cfg = x['config']
            assert cfg['hair']==[style,style] and cfg['alpha']==3 and cfg['models']==[{},{}]
            assert cfg['pair'] and cfg['view']==4 and abs(cfg['orbit']+.08)<1e-6
            assert all(m['lod']==lod and abs(m['swing'])<.00001 for m in x['models'])
            assert x['turn']==0 and x['blink']==0
        if lod:
            for a,b in zip(rows,base):
                assert a['config']==b['config'] and a['span']==b['span'] and a['pose']==b['pose']
        else: base=rows
        tri = 2*(416 if lod else 720)*([12,16,28] if lod else [16,24,36])[style-1]
        y,face = extract(light)
        dark,m = extract(matte)
        tips = extract(fall)[1]
        data[lod] = (tri,y-dark,face,m,tips,[x['n'] for x in rows])
    assert 2*data[1][0]<=data[0][0]
    for side,sl in [('M',slice(0,434)),('F',slice(434,None))]:
        def overlap(i):
            a,b = [data[k][i][:,sl] for k in (0,1)]
            return round(100*(a&b).sum()/(a|b).sum(),3)
        for lod,(tri,delta,face,m,tips,indices) in data.items():
            gain = delta[:,sl][m[:,sl]]
            assert len(gain)>1000 and gain.mean()>0
            w.writerow([style,side,lod,tri,*indices,round(100*np.mean(gain>5),3),
                        round(gain.mean(),4),overlap(2),overlap(4)])
out = ev/'paired.csv'
if args.collect: out.write_bytes(s.getvalue().encode())
assert out.read_text()==s.getvalue()
print('PASS paired stills, brightness response and LOD masks',hashlib.sha256(s.getvalue().encode()).hexdigest())
