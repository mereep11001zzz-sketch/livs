"""Independent triangle and support replay of the Win64 camera frames."""
from pathlib import Path
import csv,hashlib,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_foot import tree,parts,elements,internal,sculpt,frame,within

def package(run,out):
 payload={}
 for event in map(json.loads,(run/'run.jsonl').read_bytes().splitlines()):
  if event['event']!='frame':continue
  data=(run/('%04d.surface'%event['n'])).read_bytes()
  key=hashlib.sha256(data).hexdigest()
  assert key==event['surface_sha256']
  payload[key]=np.frombuffer(data,'u1')
 np.savez_compressed(out,**payload)

def replay(stage,events,bundle,dest):
 cache={};seen={};lids={}
 data={s:parts(stage/(s+'.bin')) for s in 'MF'}
 raw=np.load(bundle,allow_pickle=False)
 raw={k:raw[k].tobytes() for k in raw.files}
 assert all(hashlib.sha256(v).hexdigest()==k for k,v in raw.items())
 with dest.open('w',newline='') as file:
  rows=csv.writer(file)
  rows.writerow(['frame','stage','sex','side','lod','support','heel','ball','ankle_x','ankle_y','ankle_z','skin','shin','fold','part','rig_error'])
  for e in map(json.loads,events.read_bytes().splitlines()):
   if e['event']!='frame':continue
   key=e['surface_sha256']
   payload=np.frombuffer(raw[key],'<f').reshape(-1,3).astype(float)
   for i,s in enumerate('MF'):
    meta,layers=data[s]
    model=e['models'][i];lod=model['lod'];opt=e['config']['models'][i]
    item=e['feet'][i]
    n=item['count']
    pos=payload[:n]*1000
    mat=payload[n:n+16].reshape(4,4,3);payload=payload[n+16:]
    v,t=layers[lod][:2]
    ids=np.where(v[:,1]<230)[0]
    assert n==len(ids)
    ref=v[ids]
    delta=''
    if 'internal' in item:
     count=item['internal']
     measured=payload[:count]*1000;payload=payload[count:]
     base=[]
     for j,layer in enumerate(['Structure','Muscle','Support'],2):
      pts=sculpt(layers[j],opt)
      for _,_,lo,hi in meta['foot_paths'][layer]:base.extend(pts[lo:hi])
     delta=round(float(np.max(np.linalg.norm(np.array(base)-measured,axis=1))),6)
     assert delta<.001,delta
    for j,side in enumerate('LR'):
     mask=(ref[:,0]>0)==(side=='L')
     heel,ball=[pos[mask&((ref[:,2]>40)==flag),1].min() for flag in (False,True)]
     reported=np.array(item['heel_ball'][2-2*j:4-2*j])*1000
     assert np.max(abs(reported-[heel,ball]))<.01,(s,e['n'],reported,heel,ball)
     p=np.array(next(q for k,_,q in meta['bones'] if k=='Foot'+side))*1000
     ankle=p@mat[j,:3]+mat[j,3]*1000-np.array(item['camera_shift'])*1000
     cid=(s,side,str(opt))
     if cid not in cache:
      ob,labels,pairs=internal(list(elements(meta,layers,opt,side)))
      assert not pairs,pairs
      v2,t2,_,ix,w=layers[2]
      m=ix[:,0]==[q[0]for q in meta['bones']].index('Shin'+side)
      tri=t2[m[t2].all(1)]
      assert len(tri) and w[np.unique(tri),0].min()>.999
      cache[cid]=ob,labels,sculpt(layers[2],opt),tri
     if (key,s,side) not in seen:
      ob,labels,shin,tri=cache[cid]
      inverse=np.linalg.inv(mat[j,:3])
      local=(pos-1000*mat[j,3])@inverse
      if (s,lod,side) not in lids:
       index=np.full(len(v),-1);index[ids[mask]]=np.arange(n)[mask]
       faces=index[t];lids[s,lod,side]=faces[faces.min(1)>=0]
      faces=lids[s,lod,side]
      skin=tree(local,faces)
      folds=sum(1 for a,b in skin.overlap(skin) if a<b and not set(faces[a])&set(faces[b]))
      hits=[labels[a] for a,b in ob.overlap(skin)]
      q=(shin@mat[2+j,:3]+1000*(mat[2+j,3]-mat[j,3]))@inverse
      cross=[labels[a] for a,b in ob.overlap(tree(q,tri))]
      seen[key,s,side]=[len(hits),len(cross),folds,' '.join(sorted(set(hits+cross)))]
     rows.writerow([e['n'],e['stage'],s,side,lod,int(e['step']['support'][j]),*np.round([heel,ball,*ankle],5),*seen[key,s,side],delta])
   assert not len(payload)
 print('verified',len(raw),'distinct payloads',len(seen),'geometry tests')
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 if len(args)==2:package(*map(Path,args))
 else:replay(*map(Path,args))
