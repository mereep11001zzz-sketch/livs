import pathlib,json,hashlib,importlib.util,numpy as np
O23=pathlib.Path(__file__).resolve().parent;P22=O23.parents[1]/'parallel-r22/body';LOCK23=[]
def lock22(name):
 f=P22/name;sha=hashlib.sha256(f.read_bytes()).hexdigest();r=next(x for x in json.load(open(P22.parent/'PUBLICATION-MANIFEST.json'))['files'] if x['path']=='body/'+name)
 assert sha==r['sha256']==hashlib.sha256((P22.parent/'readback/restored/body'/name).read_bytes()).hexdigest()
 LOCK23.append(dict(path=str(f.relative_to(O23.parents[1])),bytes=f.stat().st_size,sha256=sha));return f
for x in ('model.py','solver.py','audit.py','R22-CHAIN-CHECK.json','TRACK-SUMMARY.json'):lock22(x)
spec=importlib.util.spec_from_file_location('locked_r22_model',P22/'model.py');M22=importlib.util.module_from_spec(spec);spec.loader.exec_module(M22)
for k in dir(M22):
 if not k.startswith('_') and k not in ('O23','P22','LOCK23','lock22','M22'):globals()[k]=getattr(M22,k)
END22={n:json.load(open(lock22(f'R22-far-{n}.json'))) for n in (120,240,480)}
assert all(x['completed'] and x['hold_pass'] and x['terminal_pass'] for x in END22.values())
BASE_OBS23=[[ (name,np.array(a),np.array(b)) for name,a,b in o] for o in obs]
def fixture23(case):
 # Synthetic tabletop dimensions; keep other fixtures and upright support geometry.
 y=.715 if case not in ('lower','lower-near','unsupported') else .685
 x0=.72 if case!='unsupported' else .96;x1=1.43 if case!='unsupported' else 1.43;z0=-.65;z1=.65
 result=[]
 for o in BASE_OBS23:
  new=[]
  for label,a,b in o:
   a=a.copy();b=b.copy()
   if label=='table/top':a[0]=x0;b[0]=x1;a[1]+=y-.7;b[1]+=y-.7;a[2]=z0;b[2]=z1
   elif label.startswith('table/'):
    # Adjust actual support members by affine map matching changed outer tabletop extents.
    for c in (a,b):
     c[0]=x0+(c[0]-.7)*(x1-x0)/.8;c[1]*=(y-.04)/.66;c[2]=z0+(c[2]+.7)*(z1-z0)/1.4
   new.append((label,a,b))
  result.append(new)
 return dict(case=case,height=y,x_bounds=[x0,x1],z_bounds=[z0,z1],obstacles=result)
def geom23(q,fix):
 st=state15(q);rows=[]
 for o in fix['obstacles']:
  lo,up,pair,fb=Q4.exact_space(st,o);floor=min(float(x[0][1]) for x in st['feet'][:2]);rows.append(dict(ok=bool(lo>=-.001 and not fb and floor>=-1e-6),clearance_m=lo,pair=pair,box_hits=fb,floor_min_m=floor))
 return rows
if __name__=='__main__':
 print([(a,b.tolist(),c.tolist()) for a,b,c in BASE_OBS23[0]],flush=True)

# After every locked prior artifact is checked, keep only the current endpoint fields.
# Ancestor trajectories are not needed by the kinematics/dynamics functions.
import gc,types,re
END22={n:{k:r[k] for k in ('endpoint','velocity','completed','hold_pass','terminal_pass')} for n,r in END22.items()}
visited=set()
def trim_history(ns):
 if id(ns) in visited:return
 visited.add(id(ns))
 for name,val in list(ns.items()):
  if isinstance(val,types.ModuleType) and (name.startswith('M') or name.endswith('MOD')) and 'parallel-r' in str(getattr(val,'__file__','')):trim_history(vars(val))
  if re.fullmatch(r'END\d+|R\d+END',name) and name!='END22':ns.pop(name,None)
trim_history(globals());gc.collect()
