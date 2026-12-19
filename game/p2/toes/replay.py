"""Independent triangle and support replay of the Win64 camera frames."""
from pathlib import Path
import csv,hashlib,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'foot'))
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

def prep(meta,layers,lod,opt,side):
 names=[b[0]for b in meta['bones']]
 bind={n:np.array(q)*1000 for n,_,q in meta['bones']}
 for k,amount in opt.items():
  for n,d in meta['segments'].get(k,{}).items():bind[n]+=np.array(d)*1000*amount
 v,t=layers[lod][:2]
 ids=np.where(v[:,1]<230)[0]
 ref=v[ids]
 mask=(ref[:,0]>0)==(side=='L')
 index=np.full(len(v),-1);index[ids[mask]]=np.arange(len(ids))[mask]
 faces=index[t];faces=faces[faces.min(1)>=0]
 blocks=[];raw=[]
 for k,layer in enumerate(('Structure','Muscle','Support'),2):
  pts=sculpt(layers[k],opt)
  v,t,sh,ix,w=layers[k]
  for label,d,lo,hi in meta['foot_paths'][layer]:
   raw.extend(pts[lo:hi])
   if d!=side:continue
   tri=t[(t[:,0]>=lo)&(t[:,0]<hi)]-lo
   blocks.append((label,pts[lo:hi],tri,ix[lo:hi],w[lo:hi]))
  if k==2:
   shin=ix[:,0]==names.index('Shin'+side)
   tri=t[shin[t].all(1)]
   sub=tri[pts[tri,1].min(1)<180]
   keep,back=np.unique(sub.ravel(),return_inverse=True)
   blocks.append(('Shin',pts[keep],back.reshape(-1,3),ix[keep],w[keep]))
 origin,axis=frame(meta['subject'])
 local=(ref*[1 if side=='L' else -1,1,1]-origin)@axis
 # Follow one vertex in the distal cap of each toe, including small toes.
 centers=[-42,-16,3,22,37]if meta['subject']=='M' else [-25,-5,9,23,34]
 ends=[189,186,181,170,160]if meta['subject']=='M' else [179,173,164,151,141]
 tips=[np.linalg.norm(local-[x,13,z],axis=1).argmin()for x,z in zip(centers,ends)]
 return ids,ref,mask,faces,bind,names,blocks,np.array(raw),tips

def compress(name,p,angle):
 if not name.startswith('Ball') or angle<=0:return p
 q=p.copy()
 q[:,1]+=.2*(p[:,1].max()-p[:,1])*angle/np.radians(30.)
 return q

def piecewise(blocks,tr,roll=0.):
 parts=[]
 for name,p,tri,ix,w in blocks:
  p=compress(name,p,roll)
  q=np.einsum('ij,ijk->ik',np.column_stack([p,np.ones(len(p))]),np.sum(tr[ix]*w[:,:,None,None],axis=1))
  parts.append((name,q,tri))
 return parts

def replay(stage,events,bundle,dest):
 cache={};seen={};previous={};starts={};baseline={}
 data={s:parts(stage/(s+'.bin')) for s in 'MF'}
 raw=np.load(bundle,allow_pickle=False)
 raw={k:raw[k].tobytes() for k in raw.files}
 assert all(hashlib.sha256(v).hexdigest()==k for k,v in raw.items())
 with dest.open('w',newline='') as file:
  rows=csv.writer(file)
  rows.writerow(['frame','stage','sex','side','lod','support','heel','ball','angle','roll','pip','dip','toe','gap','drift','step','internal','skin','fold','parts','rig_error','pivot_error','tendon','tip1','tip2','tip3','tip4','tip5'])
  for e in map(json.loads,events.read_bytes().splitlines()):
   if e['event']!='frame':continue
   key=e['surface_sha256']
   payload=np.frombuffer(raw[key],'<f').reshape(-1,3).astype(float)
   for i,s in enumerate('MF'):
    meta,layers=data[s];meta['subject']=s
    model=e['models'][i];lod=model['lod'];opt=e['config']['models'][i]
    item=e['feet'][i];n=item['count']
    pos=payload[:n]*1000
    count=len(meta['bones'])
    assert count==model['bones']
    tr=payload[n:n+4*count].reshape(count,4,3).copy()
    tr[:,3,:]*=1000
    payload=payload[n+4*count:]
    delta=''
    for j,side in enumerate('LR'):
     cid=(s,side,lod,str(opt),e['config']['view'])
     if cid not in cache:cache[cid]=prep(meta,layers,lod,opt,side)
     ids,ref,mask,faces,bind,names,blocks,base,tips=cache[cid]
     assert n==len(ids)
     if 'internal' in item:
      measured=payload[:len(base)]*1000
      expected=base.copy()
      start=0
      for group in ('Structure','Muscle','Support'):
       for name,d,lo,hi in meta['foot_paths'][group]:
        sub=slice(start,start+hi-lo)
        expected[sub]=compress(name,expected[sub],item['heel_rise'][int(d=='R')])
        start+=hi-lo
      delta=round(float(np.max(np.linalg.norm(expected-measured,axis=1))),6)
      if j==1:payload=payload[len(base):]
     heel,ball=[pos[mask&((ref[:,2]>40)==flag),1].min() for flag in (False,True)]
     reported=np.array(item['heel_ball'][2-2*j:4-2*j])*1000
     assert np.max(abs(reported-[heel,ball]))<.01,(s,e['n'],reported,heel,ball)
     def at(name,location):return np.r_[location,1.]@tr[names.index(name)]
     def angle(name,parent):
      a=tr[names.index(name),:3]@np.linalg.inv(tr[names.index(parent),:3])
      return np.degrees(np.arccos(np.clip((np.trace(a)-1)*.5,-1,1)))
     pivots=[np.linalg.norm(at(k,bind[k])-at(parent,bind[k]))for k,parent,_ in meta['bones']if k.startswith('Toe') and k.endswith(side)]
     selected=item['toe'] or 1;label=str(selected)+side
     degree=angle('Toe'+label,'Foot'+side)
     pip=angle('ToeMid'+label,'Toe'+label) if selected!=1 else 0.
     dip=angle('ToeEnd'+label,('ToeMid'if selected!=1 else 'Toe')+label)
     skinpos=pos-np.array(item['camera_shift'])*1000
     support=e['step']['support'][j]
     # Integrate displacement while the same surface vertex touches.
     # Also compare a given vertex to the start of its whole contact.
     drift=step=gap=''
     roll=np.degrees(item['heel_rise'][j])
     if not (e['stage'].endswith(('-walk','-stop')) or e['stage']=='profile' or e['stage'].startswith('frozen-')):
      previous.pop(cid,None);starts.pop(cid,None)
     else:
      feet=mask&(ref[:,2]>40)
      heights=skinpos[:,1]
      active=feet&(heights<=2.0)
      close=skinpos[:,[0,2]]
      if cid in previous and previous[cid][2]!=e['n']-1:
       previous.pop(cid);starts.pop(cid,None)
      if cid in previous:
       last,was,_=previous[cid]
       both=active&was
       if both.any():step=np.max(np.linalg.norm(close[both]-last[both],axis=1))
      previous[cid]=close,active,e['n']
      if cid not in starts:starts[cid]={}
      held=starts[cid]
      for k in list(held):
       if not active[k]:del held[k]
      for k in np.where(active)[0]:held.setdefault(k,close[k])
      if held:drift=max(np.linalg.norm(close[k]-q)for k,q in held.items())
      if support:gap=ball
     if (key,s,side) not in seen:
      posed=piecewise(blocks,tr,item['heel_rise'][j])
      ob,labels,pairs=internal(posed)
      skin=tree(pos,faces)
      folds=sum(1 for a,b in skin.overlap(skin) if a<b and not set(faces[a])&set(faces[b]))
      hits=[labels[a] for a,b in ob.overlap(skin)]
      issues=set(hits+['+'.join(x)for x in pairs])
      seen[key,s,side]=[len(pairs),len(hits),folds,' '.join(sorted(issues))]
     # Report movements relative to the parent instead of the walking camera.
     a=tr[names.index('Foot'+side)]
     local=(pos[tips]-a[3])@np.linalg.inv(a[:3])
     if cid not in baseline:baseline[cid]=local
     move=np.linalg.norm(local-baseline[cid],axis=1)
     name,p,tri,ix,w=next(b for b in blocks if b[0]==('HallucisBrevis'if selected==1 else 'DigitorumBrevis'+str(selected)))
     tendon=piecewise([(name,p,tri,ix,w)],tr)[0][1]
     trace=np.linalg.norm((tendon-a[3])@np.linalg.inv(a[:3])-p,axis=1).max()
     def num(v):return round(float(v),5)if v!=''else ''
     rows.writerow([e['n'],e['stage'],s,side,lod,int(support),*map(num,[heel,ball,degree,roll,pip,dip]),item['toe'],*map(num,[gap,drift,step]),*seen[key,s,side],delta,num(max(pivots)),num(trace),*map(num,move)])
   assert not len(payload)
 print('verified',len(raw),'distinct payloads',len(seen),'geometry tests')
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 if len(args)==2:package(*map(Path,args))
 else:replay(*map(Path,args))
