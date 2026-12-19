"""Exercise MTP extension and interphalangeal flexion on independently edited feet.
No heel roll or world-space gait in this test; use replay.py for those.
"""
from pathlib import Path
import csv,sys,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from replay import prep,parts,sculpt,tree,frame,internal,piecewise
from inspect_foot import cases

def rotate(theta):
 c,b=np.cos(theta),np.sin(theta)
 return np.array([[1.,0,0],[0,c,b],[0,-b,c]])

def inspect(stage,out,s,seed):
 meta,layers=parts(stage/(s+'.bin'));meta['subject']=s
 origin,Q=frame(s)
 with out.open('w',newline='')as file:
  rows=csv.writer(file)
  rows.writerow('case side lod state internal skin fold issue'.split())
  for name,opt in cases(seed):
   for side in 'LR':
    basis=Q if side=='L' else Q*np.array([1,1,-1])[:,None]*[1,1,-1]
    tasks={}
    for lod in [0,1]:
     ids,ref,mask,faces,bind,names,blocks,base,tips=prep(meta,layers,lod,opt,side)
     v=sculpt(layers[lod],opt)[ids]
     ix,w=[x[ids]for x in layers[lod][3:5]]
     for state in ('rest','lift','curl'):
      if state not in tasks:
       tr=np.zeros((len(names),4,3))
       tr[:,:3]=np.eye(3)
       for index,(k,parent,_)in enumerate(meta['bones']):
        if not k.startswith('Toe')or not k.endswith(side):continue
        flag=k.startswith('ToeEnd') or k.startswith('ToeMid')
        if flag:angle=(23 if 'Mid' in k or k[-2]=='1' else 23*.61) if state=='curl' else 0
        else:angle=dict(rest=0,lift=-17,curl=-13)[state]
        r=tr[names.index(parent)]
        tr[index,:3]=basis@rotate(np.radians(angle))@basis.T@r[:3]
        tr[index,3]=r[3]+bind[k]@(r[:3]-tr[index,:3])
       tasks[state]=tr,*internal(piecewise(blocks,tr))
      tr,ob,labels,pairs=tasks[state]
      pose=piecewise([('skin',v,faces,ix,w)],tr)[0][1]
      skin=tree(pose,faces)
      hits=[labels[a] for a,b in ob.overlap(skin)]
      folds=sum(1 for a,b in skin.overlap(skin) if a<b and not set(faces[a])&set(faces[b]))
      issues=sorted(set(hits+['+'.join(x)for x in pairs]))
      rows.writerow([name,side,lod,state,len(pairs),len(hits),folds,' '.join(issues)])
if __name__=='__main__':
 stage,out,s,*seed=sys.argv[sys.argv.index('--')+1:]
 inspect(Path(stage),Path(out),s,seed[0] if seed else None)
