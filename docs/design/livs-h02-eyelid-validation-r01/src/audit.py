"""Geometry audit used both on generated trials and re-opened Blender evaluated coordinates."""
import sys,os,json,time,csv
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mathutils.bvhtree import BVHTree
from eye import *
from support import layers, signed_volume
from functools import lru_cache

def writecsv(path,rows):
    if not rows:
        raise ValueError('empty report')
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def jf(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if hasattr(x,'item'):
        return x.item()
    raise TypeError(type(x))

def writejson(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=jf,allow_nan=False)+'\n')

def dec(x):
    return round(float(x),6)

def norm(x):
    return np.linalg.norm(x,axis=-1)

def crease(g,tree):
    """Meridional cuts in the central, constant-x portion of this chart. No visibility from a label."""
    half=g.shape[1]//2
    upper=g[:FOLD+1,:half+1,:].astype(float)
    xpos=upper[0,:,0]
    ts=(xpos-xpos[0])/(xpos[-1]-xpos[0])
    rows=[]
    for i in range(20,81):
        t=i/100
        j=np.searchsorted(ts,t)
        path=lerp(upper[:,j-1],upper[:,j],(t-ts[j-1])/(ts[j]-ts[j-1]))
        if np.ptp(path[:,0])>1e-5:
            raise ValueError('not a constant-x section')
        x,y,z=path[-1]
        hit,normal,face_index,distance=tree.ray_cast((x,-100.,z),(0.,1.,0.))
        if hit is None:
            raise ValueError('missed the folded surface')
        depth=y-hit[1]
        visible=depth<=.02
        rows.append(dict(t_pct=i,x=dec(x),z_margin=dec(path[0,2]),z_fold=dec(z),
                         anterior_fold=dec(-y),anterior_hit=dec(-hit[1]),occlusion=dec(depth),
                         visible=int(visible),visible_mm=dec(z-path[0,2]) if visible else None,
                         edge_chord_mm=dec(norm(path[-1]-path[0])),section_arc_mm=dec(norm(np.diff(path,axis=0)).sum()),
                         from_outer_lip_mm=dec(norm(np.diff(path[LIP:],axis=0)).sum()),hit_face=face_index))
    return rows

def far_fields(v,ix):
    return v[ix[:,-9:]]

def build_tree(v,ix):
    faces=chart_faces(ix)
    return BVHTree.FromPolygons(v.tolist(),faces.tolist()),faces

def contact(v,ix,eyes,closed,tree=None,faces=None):
    if tree is None:
        tree,faces=build_tree(v,ix)
    n=ix.shape[-1]
    nr=ix.shape[1]-1
    cross=0
    contact_count=0
    overlap_examples=[]
    for i,j in tree.overlap(tree):
        if i>=j or not set(faces[i]).isdisjoint(faces[j]):
            continue
        ri,ci=divmod(i,n)
        rj,cj=divmod(j,n)
        # Only the same or adjacent opposing edge at the closed free margin may touch.
        if closed and ri//nr==rj//nr and ri%nr==rj%nr==0 and abs(ci+cj-(n-1))<=1:
            contact_count+=1
        else:
            cross+=1
            if len(overlap_examples)<4:
                overlap_examples.append((i,j))
    allv=v[ix].astype(float)
    mid=n//2
    a=allv[:,RIM,1:mid]
    b=allv[:,RIM,:mid:-1]
    sep=a[...,2]-b[...,2]
    min_surface=[]
    max_back=[]
    for g,e in zip(allv,eyes.values()):
        min_surface.append(tree.find_nearest(e['center'])[-1]-e['radius'])
        max_back.append(np.max(norm(g[RIM]-e['center'])-e['radius']))
    gap=dec(min(min_surface))
    back=dec(max(max_back))
    inv=dec(np.min(sep))
    span=dec(np.max(norm(a-b)))
    valid=bool(np.isfinite(v).all() and gap>=-.005 and back<=.20 and inv>=-.005 and (not closed or span<=.01) and cross==0)
    return dict(valid_contact=int(valid),min_globe_mm=gap,max_back_mm=back,min_aperture_mm=inv,
                max_rim_distance_mm=span,closed=int(closed),rim_contacts=contact_count,
                self_pairs=cross,first_pairs=json.dumps(overlap_examples,separators=(',',':')))

def surface(v,ix):
    """Position, area, adjacent face normals and outer curvature monitors are distinct."""
    grid=v[ix].astype(float)
    quads=grid[:,:-1]
    fwd=np.roll(quads,-1,axis=2)
    outer=grid[:,1:]
    outer1=np.roll(outer,-1,axis=2)
    n0=np.cross(fwd-quads,outer1-quads)
    n1=np.cross(outer1-quads,outer-quads)
    areas=np.minimum(norm(n0),norm(n1))*.5
    n=(n0+n1)
    n[0]*=-1
    n/=np.maximum(1e-14,norm(n))[...,None]
    def angle(a,b):
        return np.rad2deg(np.arccos(np.clip(np.sum(a*b,axis=-1),-1,1)))
    # Ring 45 and beyond covers the outer regional integration.
    regional=n[:,band(45):]
    circ=angle(regional,np.roll(regional,-1,2))
    radial=angle(regional[:,1:],regional[:,:-1])
    seam=np.r_[0:ix.shape[-1]//8, -ix.shape[-1]//8:0]
    shared=angle(n[0,-1,seam],n[1,-1,seam])
    dif=np.diff(grid[:,band(45):],axis=1)
    d=norm(dif)
    k=angle(dif[:,1:]/np.maximum(1e-12,d[:,1:, :,None]),dif[:,:-1]/np.maximum(1e-12,d[:,:-1,:,None]))
    k=np.deg2rad(k)/np.maximum(1e-8,(d[:,1:]+d[:,:-1])/2)
    return dict(min_tri_area=round(float(areas.min()),10),zero_tri=int(np.count_nonzero(areas<1e-10)),
                seam_angle_deg=dec(shared.max()),seam_gap_mm=dec(np.max(norm(grid[1,-1,seam]-grid[0,-1,seam]))),
                outer_angle_deg=dec(max(radial.max(),circ.max())),outer_over_20=int(np.sum(radial>20)+np.sum(circ>20)),
                radial_turn_p99_per_mm=dec(np.percentile(k,99)),
                outer_backfaces=int((n[:,29:,:,1]>=0).sum()))

def summarize(e,g,tree):
    cr=crease(g,tree)
    cols=[cr[i] for i in (0,30,60)]
    row=dict(visibility=''.join(str(v['visible']) for v in cols),observed_samples=sum(s['visible'] for s in cr))
    for label,v in zip(('inner','center','outer'),cols):
        row[label+'_proj']=v['visible_mm']
        row[label+'_arc']=v['section_arc_mm']
    n=g.shape[1]
    row.update(width_mm=dec(abs(g[0,0,0]-g[0,n//2,0])),height_mm=dec(g[0,n//4,2]-g[0,n*3//4,2]),
               upper_lip_mm=dec(norm(g[LIP,n//4]-g[0,n//4])),lower_lip_mm=dec(norm(g[LIP,n*3//4]-g[0,n*3//4])),
               medial_z=dec(g[0,0,-1]),lateral_z=dec(g[0,n//2,-1]))
    return row,cr
