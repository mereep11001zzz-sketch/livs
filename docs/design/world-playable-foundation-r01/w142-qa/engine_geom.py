from common import *
import numpy as np, struct, math
from scipy.spatial.transform import Rotation
r=[]
g=ROOT/'w141-asset-aligned/FX01/asset.glb';a=ROOT/'w142-engine/FX01-original.glb'
ck(r,'exact actual input GLB pinned',sha(g)==sha(a)=='55405bf51596f536e8d10d1feb876ea454d08bc05eb7ef7cf1aec0964be1d217',sha(a))
raw=a.read_bytes();magic,version,size=struct.unpack_from('<4sII',raw);num,_=struct.unpack_from('<II',raw,12);js=json.loads(raw[20:20+num]);start=20+num;nb,_=struct.unpack_from('<II',raw,start);bin=raw[start+8:start+8+nb]
ck(r,'source GLB framing',magic==b'glTF' and version==2 and size==len(raw) and start+8+nb==len(raw))
nodes={n['extras']['assetId']:n for n in js['nodes']}
def local(coords):
    if 'matrix' in coords:return np.array(coords['matrix']).reshape(4,4).T
    A=np.eye(4);A[:3,:3]=Rotation.from_quat(coords.get('rotation',[0,0,0,1])).as_matrix()@np.diag(coords.get('scale',[1,1,1]));A[:3,3]=coords.get('translation',[0,0,0]);return A
def accessor(i):
    a=js['accessors'][i];v=js['bufferViews'][a['bufferView']]
    st=a.get('byteOffset',0)+v.get('byteOffset',0);length=a['count']
    if a['componentType']==5126: dtype='<f4';count={'VEC3':3,'VEC2':2}[a['type']]
    else:dtype={5121:'<u1',5123:'<u2',5125:'<u4'}[a['componentType']];count=1
    b=np.dtype(dtype).itemsize
    return np.ndarray((length,count),dtype=dtype,buffer=bin,offset=st,strides=(v.get('byteStride',count*b),b)).copy()
out={}
for ident in ('FX01-A','FX01-B'):
    l=nodes[ident+'-leaf'];v=np.concatenate([accessor(p['attributes']['POSITION']) for p in js['meshes'][l['mesh']]['primitives']])
    actual_min=v.min(0);actual_max=v.max(0);ck(r,ident+' exact local box from POSITION',np.max(abs(actual_min-[0,0,-.02]))<1e-6 and np.max(abs(actual_max-[.95,2.05,.02]))<1e-6,{'min':actual_min.tolist(),'max':actual_max.tolist()})
    h=local(nodes[ident])[:3,3];offs=local(nodes[ident+'-latch'])[:3,3]
    ck(r,ident+' distinct source hinge + marker',np.max(abs(h-([0,0,0] if ident.endswith('A') else [3,0,0])))<1e-6 and np.max(abs(offs-[.95,1.,0]))<1e-6)
    out[ident]={'source_vertices':v.tolist(),'hinge_m':h.tolist(),'latch_local_m':offs.tolist()}
# Independent analytic oriented box distances heldout, using W141 source local bounds; all mm.
held=[]
for height in [2020,2050]:
  for deg in (0,37,90):
    th=math.radians(deg);R=np.array([[math.cos(th),0,math.sin(th)],[0,1,0],[-math.sin(th),0,math.cos(th)]])
    for label,x,y,z,rad,want in [('high-mid',475,2035,0,5,height==2050),('side touch',475,1000,25,5,True),('side outside',475,1000,25.1,5,False),('corner outside',954,1000,24,5,False),('corner inside',953,1000,23,5,True),('base below',475,-6,0,5,False)]:
      pt=np.array([x,y,z]);world=R@pt
      cl=np.clip(pt,[0,0,-20],[950,height,20]);d=float(np.linalg.norm(pt-cl));ck(r,f'analytic {height} {deg} {label}',(d<=rad+1e-10)==want,{'dist_mm':d,'radius_mm':rad})
      held.append({'height_mm':height,'angle_deg':deg,'world_xyz_mm':world.tolist(),'radius_mm':rad,'want_contact':want,'label':label})
(P/'engine-geometry-oracle.json').write_text(json.dumps(dict(source=out,heldout=held),indent=2)+'\n')
write('engine-geom',r)
