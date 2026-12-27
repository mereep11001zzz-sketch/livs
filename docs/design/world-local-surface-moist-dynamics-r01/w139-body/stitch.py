"""Resolve only cut-border T-junctions by splitting triangles at existing collinear shared vertices.
No vertex displacements and no global remesh. Preserve raw R/S for diagnostic.
"""
import pathlib,json,numpy as np,runpy
P=pathlib.Path(__file__).resolve().parent
env=runpy.run_path(str(P/'build.py'),run_name='stitch_import');topo=env['topo']
out={}
for mode in ['R','S']:
 d=np.load(P/f'candidate-{mode}.npz');v=d['exterior_v'];f=d['exterior_f'].copy();steps=[]
 for i in range(6):
  de=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);es=np.sort(de,axis=1);u,n=np.unique(es,axis=0,return_counts=True);bad=u[n==1]
  if not len(bad):break
  badids=np.unique(bad);vs=v[badids];splits={}
  for a,b in bad:
   A=v[a];B=v[b];ab=B-A;t=(vs-A)@ab/(ab@ab);dist=np.linalg.norm(vs-(A+t[:,None]*ab),axis=1);sel=(t>1e-9)&(t<1-1e-9)&(dist<2e-10)
   if sel.any():splits[(int(a),int(b))]=badids[sel][np.argsort(t[sel])].tolist()
  if not splits:break
  outfaces=[];nchange=0
  for tri in f:
   hit=False
   # split fan across edge; all tested T-junction faces have one subdivided edge.
   found=[]
   for j in range(3):
    a,b,c=map(int,[tri[j],tri[(j+1)%3],tri[(j+2)%3]])
    key=tuple(sorted([a,b]))
    if key in splits:found.append((a,b,c,splits[key] if a<b else splits[key][::-1]))
   if len(found)==1:
    a,b,c,mid=found[0];seq=[a,*mid,b];outfaces.extend([[x,y,c] for x,y in zip(seq,seq[1:])]);nchange+=1
   elif len(found)>1:
    # split polygon edges and use existing centroid as one new vertex only if required; no such case intended.
    raise RuntimeError('multiple T-junction edges on one triangle')
   else:outfaces.append(tri)
  f=np.asarray(outfaces,np.int32);steps.append({'pass':i,'bad_before':len(bad),'edge_splits':len(splits),'triangles_split':nchange})
 r=topo(v,f);r['steps']=steps;r['all_vertex_bytes_unchanged']=bool(np.array_equal(v,d['exterior_v']));out[mode+'2']=r
 np.savez_compressed(P/f'candidate-{mode}2.npz',exterior_v=v,exterior_f=f,source_v_count=d['source_v_count'],source_sha256=d['source_sha256'])
(P/'stitch-results.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
