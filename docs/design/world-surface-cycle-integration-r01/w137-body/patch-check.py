"""Disjoint contact patch ownership. Each actual interface face counted once.
Measured footprint area is a reference, not clinical fit: different specimens and definition.
"""
import pathlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent
ref={'GMED':{'GT_LAT':[438,58],'GT_POST':[196.5,48.4]},'GMIN':{'GT_ANT':[280.9,None]},'QUAD':{'AIIS':[13.4*26,None]}}
out={}
for mode,fn in [('K','results.json'),('L','L-results.json')]:
 r=json.load(open(P/fn));d=np.load(P/f'candidate-{mode}.npz');names=list(d['material_names']);v=d['vertex_v'];q=d['interface_q'];own=d['interface_owner'];L=r['landmarks_m'];M=r['muscle_paths']
 cs=v[q].mean(1);step=float(d['step_m'])
 mpatch={}
 for side,suffix in [(1,'R'),(-1,'L')]:
  for m,p in M.items():
   n=m+'_'+suffix;mid=names.index(n);candidate={}
   for endpoint in p['origin']+p['insertion']:
    if endpoint.startswith('DISTAL_'):continue
    if endpoint in ['IT_BAND','FASCIA_ORIGIN']:sub='FASCIA'
    elif endpoint.startswith(('GT_','GLUTEAL_','FEMORAL_','LESSER_')):sub='FEMUR'
    else:sub='PELVIS'
    target=names.index(sub+'_'+suffix);pos=np.array(L[endpoint]);pos[0]*=side
    candidate[endpoint]=(target,pos)
   assignment={}
   for target in sorted(set(t for t,_ in candidate.values())):
    es=[k for k,(t,p0) in candidate.items() if t==target]
    pts=np.array([candidate[k][1] for k in es])
    f=((own[:,0]==mid)&(own[:,1]==target))|((own[:,0]==target)&(own[:,1]==mid))
    cent=cs[f]
    if len(cent):
     dist=np.linalg.norm(cent[:,None,:]-pts[None,:,:],axis=2);pick=np.argmin(dist,axis=1);di=dist[np.arange(len(cent)),pick]
    else:pick=np.array([],int);di=np.array([])
    for j,endpoint in enumerate(es):
     count=int(((pick==j)&(di<.025)).sum()); area=float(count*step**2*1e6)
     assignment[endpoint]={'substrate':names[target],'assigned_faces_25mm_nearest_disjoint':count,'area_mm2':area,'reference_footprint_area_mm2':ref.get(m,{}).get(endpoint),'local_contact_nonzero':count>0}
   mpatch[n]=assignment
 out[mode]=mpatch
(P/'disjoint-patch-results.json').write_text(json.dumps(out,indent=2)+'\n')
for m,rows in out.items():
 print(m,[(k,a,v['area_mm2']) for k,x in rows.items() for a,v in x.items() if v['reference_footprint_area_mm2'] and k.endswith('R')])
