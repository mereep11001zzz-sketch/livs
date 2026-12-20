"""Audit actual Win64 frame landmarks against the 4 headless shape profiles."""
import math,json,csv
from pathlib import Path
def verify(root,ev,surface=None):
 with (surface or root/'face/surface.csv').open(newline='') as f: rows=list(csv.DictReader(f))
 assert len(rows)==1056
 by_id={}
 for row in rows:
  tag=row['sex'],int(row['lod']),int(row['profile']),int(row['phase']),int(row['step'])
  by_id[tag]=row
  assert all(int(row[key])==0 for key in ['pairs','upper_skin','lower_skin','tongue_skin','upper_lower','lower_tongue','tongue_upper'])
  assert float(row['min_globe_mm'])>=0
 assert len(by_id)==1056
 for species in ['M','F','MX','FX']:
  for lod in (0,1):
   for profile in [0,1,-1,2]:
    def sample(phase,j,metric):
     return float(by_id[(species,lod,profile,phase,j)][metric])
    for side in ['eyeL_mm','eyeR_mm']:
     assert sample(0,10,side)<.60
     for j in range(1,11):
      assert sample(0,j,side)<sample(0,j-1,side)
      assert abs(sample(2,j,side)-sample(0,j,side))<.01
      assert abs(sample(1,j,side)-sample(0,0,side))<.01
      assert abs(sample(2,j,'gape_mm')-sample(1,j,'gape_mm'))<.01
      assert sample(1,j,'gape_mm')>sample(1,j-1,'gape_mm')
    assert 0<=sample(1,0,'gape_mm')<1 and sample(1,10,'gape_mm')>=12
    assert sample(0,0,'upperL_mm')-sample(0,10,'upperL_mm')>sample(0,10,'lowerL_mm')-sample(0,0,'lowerL_mm')>0
 print('PASS face: 1056 head-local skin, globe and anterior oral mesh comparisons, minimum clearance',min(float(x['min_globe_mm']) for x in rows),'mm')
 events=[json.loads(line) for line in (ev/'face-run.jsonl').read_text().splitlines()]
 frames=[r for r in events if r['event']=='frame']
 assert len(frames)==866 and [r['n'] for r in frames]==list(range(866))
 def stage(name):return [x for x in frames if x['stage']==name]
 peak_error=0.;closed=[];opened=[]
 for profile in [0,-1,1,2]:
  for lod in [0,1]:
   prefix='face-%d-%d-'%(profile,lod)
   series=[r for r in frames if r['stage'].startswith(prefix)]
   assert len(series)==89
   rest=stage(prefix+'rest')[-1]
   blink=stage(prefix+'blink')
   mouth=stage(prefix+'open')
   both=stage(prefix+'both')
   assert 'B' in blink[0]['keys'] and 'B' in both[0]['keys'] and 'J' in mouth[0]['keys']
   assert 'J' in stage(prefix+'shut')[0]['keys']
   assert abs(stage(prefix+'angle')[-1]['config']['orbit']-1.49)<.001
   for index,sex in enumerate('MF'):
    base=rest['models'][index]['expression']
    first=rest['config']['models'][index]
    for k in ['Skull','Lid','Brow','Cheek','Age','Nose','Lip','Ear','Jaw']:
     expected=profile if profile!=2 else (.75 if k in ['Brow','Nose','Lip','Cheek'] else -.5)
     assert first.get(k,0)==expected
    for row in series:
     m=row['models'][index]
     assert row['config']['models'][index]==first and m['sex']==sex and m['visible'] and m['lod']==lod
     e=m['expression']
     w,h=e['weights']
     assert abs(row['blink']-(w+h/2))<1e-5
     for n,key in enumerate(['eyeL_mm','eyeR_mm']):
      assert e['eyes'][n][4] and abs(e['eyes'][n][3]-base['eyes'][n][3])<.00001
      if row['blink']>.999:
       closed.append(e['eyes'][n][2])
       assert e['eyes'][n][2]<.60
      if row['blink']==0:assert abs(e['eyes'][n][2]-base['eyes'][n][2])<.01
     jaw=row['pose']['74']
     if jaw>.999:opened.append(e['gape']);assert e['gape']>12
     if jaw<1e-6:assert e['gape']<1
     assert abs(e['angle']-math.degrees((.158 if sex=='M' else .17)*jaw))<.06
     assert math.dist(e['pivot'],[base['pivot'][0],base['pivot'][1]-.0016*jaw,base['pivot'][2]+.003*jaw])<.00001
     reference=by_id[(sex,lod,profile,1,round(jaw*10))]
     err=abs(e['gape']-float(reference['gape_mm']))
     peak_error=max(err,peak_error)
     assert err<.01
    for part in [blink,both]:
     y=[v['models'][index]['expression']['eyes'][0][2] for v in part]
     assert y[0]>y[3]>y[6] and y[6]<y[9]<y[-1] and y[6]<.6
     assert abs(y[-1]-base['eyes'][0][2])<.1
    assert all(abs(r['models'][index]['expression']['gape']-mouth[-1]['models'][index]['expression']['gape'])<.01 for r in both)
    ret=series[-1]['models'][index]['expression']
    assert max(math.dist(a,b) for a,b in zip(base['lips'],ret['lips']))<.1
    assert mouth[-1]['models'][index]['expression']['lips'][2][1]<base['lips'][2][1]-.01
    print('PASS',sex,lod,profile,'peak blink, open, simultaneous, return',blink[6]['n'],mouth[-1]['n'],both[6]['n'],series[-1]['n'])
 for title in ('special-both','turn-both'):
  r=max(stage(title),key=lambda x:x['blink'])
  assert r['blink']>.999
  for model in r['models']:
   e=model['expression']
   assert max(eye[2] for eye in e['eyes'])<.6 and e['gape']>12
   assert model['sex'].endswith('X')==(title=='special-both')
 print('PASS frame trace',len(frames),'max closed mm',round(max(closed),5),'open range mm',round(min(opened),3),round(max(opened),3),'max runtime/sweep gape difference mm',round(peak_error,5))
 return frames
