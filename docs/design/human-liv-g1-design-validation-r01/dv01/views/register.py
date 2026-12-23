"""Calibrate unmodified supplemental drawings and stand projections on the same metric plane.
The drawing's scale is a comparison hypothesis. No vertex generation or image morphing.
"""
from pathlib import Path
import json, sys, csv
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from intake import HERE, R02, R03, AUD, intake, DES
from points import points
import refresh
sys.path.insert(0,str(HERE.parent/'shared'))
from optic import HEIGHT, project, AXES, vec, DV
from checkpoint import profiles,readj,digest
VIEWS=['front','left','right','back']
WORDS=['正面','本人左','本人右','背面']
SERIES={'S01':'追加資料　下着四面','R03':'R03　全身・体操着','R02':'R02　全身・下着','H02':'R02　頭部'}
def main_component(mask):
    labels,n=nd.label(nd.binary_closing(mask))
    bins=np.bincount(labels.ravel());bins[0]=0
    assert n>0 and bins.max()>10000
    return labels==bins.argmax()

@lru_cache(32)
def reference(person,series,idx,band=0):
    """R03 uses the original audit's crop and detection. R02 removes horizontal chart rules."""
    name='male' if person=='M01' else 'female'
    view=VIEWS[idx]
    head=series=='H02'
    if series=='R03':
        r=next(p for p in readj(AUD/'segmentation.json') if
               p['person']==person and p['threshold']==32 and p['view']==view)
        path=(R03 if idx else R02)/r['source']
        im=Image.open(path).convert('RGB')
        crop=r['crop'];scale=HEIGHT[person]/(r['floor']-r['top'])
        rgb=np.asarray(im.crop(crop))
        m=main_component(np.linalg.norm(rgb-np.asarray(r['bg_rgb']),axis=-1)>32+8*band)
        if not band:
            assert np.array_equal(m,np.asarray(Image.open(AUD/f'{person}-{view}-mask.png'))>0)
        top=r['top']
    elif series=='S01':
        name=person+'-underwear-four.jpg'
        im=refresh.board(name)
        path=DES/'human-liv-reference-refresh-r01'/name
        c=refresh.COLUMNS[person];crop=(c[idx],0,c[idx+1],im.height)
        rgb=np.asarray(im.crop(crop))
        high,low=rgb.max(2),rgb.min(2)
        m=(high-low>27+band*7)|(high<139-band*6)
        m=main_component(nd.binary_opening(m,np.ones((3,1))))
        top,floor=(33,[856,856,856,855][idx]) if person=='M01' else (65,[960,955,954,956][idx])
        scale=HEIGHT[person]/(floor-top)
    else:
        path=R02/(name+('-head-r02.png' if head else '-body-r02.png'))
        im=Image.open(path).convert('RGB')
        limits=[0,543,1086,1629,2172] if head else [0,477,766,1057,1536]
        crop=(limits[idx],0,limits[idx+1],635 if head else 953)
        rgb=np.asarray(im.crop(crop))
        high,low=rgb.max(2),rgb.min(2)
        m=(high-low>23+band*7)|(high<122-band*6)
        m=main_component(nd.binary_opening(m,np.ones((3,1))))
        if head:
            # One scale per plate. Front crown and chin come from R02; depth not observed.
            top,chin=(57,474) if person=='M01' else (43,490)
            lm=readj(DV/person/'r01/landmarks.json')
            scale=(HEIGHT[person]-lm['face']['chin_tip'][2])/(chin-top)
        else:
            top,floor=(41,941) if person=='M01' else (55,946)
            scale=HEIGHT[person]/(floor-top)
    pts=points(person,series,idx,im.size)
    if head:
        center=skull_center(m,top,scale)+crop[0]
    else:
        center=np.mean([p['pixel'][0] for k,p in pts.items() if k.startswith('ankle')])
    return dict(source=str(path.relative_to(DES)),mask=m,rgb=rgb,crop=crop,points=pts,mm_px=scale,uv=[center,top])
def skull_center(mask,top,mm):
    j=round(top+45/mm)
    xx=np.where(mask[j-3:j+4])[1]
    return (int(xx.min())+int(xx.max()))/2
@lru_cache(8)
def master(person,rev):
    root=DV/person/rev
    sha=readj(root/'readback.json')['blend_sha256']
    if digest(root/'study.blend')!=sha:raise ValueError('study SHA')
    with (root/'renders.csv').open() as f:
        files={d['file']:d for d in csv.DictReader(f)}
    return dict(root=root,sha=sha,photos=files,lm=readj(root/'landmarks.json'),cs=readj(root/'cameras.json'),cuts=profiles(root))
def model(person,rev,head,idx):
    data=master(person,rev)
    key=('head_' if head else 'body_')+VIEWS[idx]
    image='1-'+key+'.png'
    path=data['root']/'renders'/image
    doc=data['photos'][image]
    spec=data['cs'][key]
    assert doc['study_sha256']==data['sha'] and digest(path)==doc['png_sha256']
    assert spec['projection']=='ORTHO' and np.allclose(spec['uvw'],AXES[VIEWS[idx]])
    pm=np.array(Image.open(path))
    assert pm.shape==(spec['n'],spec['n'],4)
    mask=pm[...,3]>=128
    mm=spec['width_mm']/spec['n']
    u0,v0=project(spec,[0,0,HEIGHT[person]])
    cx=skull_center(mask,v0,mm) if head else u0
    obj=dict(source=str(path.relative_to(DES)),study=data['sha'],mask=mask,crop=(0,0,*mask.shape),
             mm_px=mm,uv=[cx,v0],shift=(cx-u0)*mm,spec=spec)
    pts={}
    for tag,xyz in data['lm']['face' if head else 'joints'].items():
        if xyz is not None:pts[tag]=project(spec,xyz)
    if not head:
        for side in ['R','L']:
            pts['middle_tip.'+side]=project(spec,data['lm']['extra']['fingers']['middle.'+side][-1])
    obj.update(points=pts)
    return obj

class Grid:
    def __init__(self,person,series):
        self.person=person;self.series=series
        self.head=series=='H02'
        self.H=HEIGHT[person]
        self.step=.5 if self.head else 1.
        self.top=self.H+(12 if self.head else 35)
        self.x=np.arange(-174.,174.01,.5) if self.head else np.arange(-423.,423.01,1.)
        self.z=np.arange(self.top,self.H-283-.01 if self.head else -35.01,-self.step)
    def image_indices(self,obj):
        x0,v=obj['uv']
        x=(x0-obj['crop'][0])+self.x/obj['mm_px']
        y=(v-obj['crop'][1])+(self.H-self.z)/obj['mm_px']
        a=np.rint(x).astype(int);b=np.rint(y).astype(int)
        h,w=obj['mask'].shape
        keep=((b>=0)&(b<h))[:,None]&((a>=0)&(a<w))[None,:]
        return np.ix_(b.clip(0,h-1),a.clip(0,w-1)),keep
    def raster(self,obj):
        ix,keep=self.image_indices(obj)
        return obj['mask'][ix]&keep
    def coords(self,obj,uv):
        return (np.array(uv)-obj['uv'])*obj['mm_px']*np.array([1,-1])+[0,self.H]
    def pixel(self,xy):
        return (np.array(xy)-[self.x[0],self.top])*[1/self.step,-1/self.step]
    def row(self,z):
        return int(round((self.top-z)/self.step))
    def region(self):
        if self.head:
            return [('whole',self.H-239,self.H-5),('vault',self.H-85,self.H-5),
                    ('eye_ear',self.H-173,self.H-85),('jaw',self.H-239,self.H-173)]
        return [('whole',40,self.H-20),('head',.872*self.H,self.H-20),('shoulders',.716*self.H,.872*self.H),
                ('torso_arms',.562*self.H,.716*self.H),('hips_hands',.38*self.H,.562*self.H),
                ('legs',.14*self.H,.38*self.H),('ankles_feet',40,.14*self.H)]
    def strip(self,obj,refpts):
        return {k:self.coords(obj,p['pixel']) for k,p in refpts.items()}
    def curve(self,xy):
        return self.pixel(xy)

def iou(a,b):
    u=(a|b).sum()
    return float((a&b).sum()/u) if u else None
def extent(row,grid):
    xs=grid.x[row]
    if not len(xs):return None
    return (xs.min(),xs.max(),len(xs)*grid.step)
def bands(g,r,m):
    out=[]
    for k,lo,hi in g.region():
        use=(g.z>=lo)&(g.z<hi)
        ov=iou(r[use],m[use])
        edges=[]
        for a,b in zip(r[use],m[use]):
            x,y=extent(a,g),extent(b,g)
            if x is not None and y is not None:
                edges.append([y[0]-x[0],y[1]-x[1],(y[1]-y[0])-(x[1]-x[0]),y[2]-x[2]])
        a=np.asarray(edges)
        out.append(dict(region=k,z_from_mm=round(lo,2),z_to_mm=round(hi,2),iou=round(ov,6),
            median_abs_edge_mm=round(float(np.median(abs(a[:,:2]))),3),
            p90_abs_edge_mm=round(float(np.percentile(abs(a[:,:2]),90)),3),
            signed_outer_width_change_mm=round(float(np.median(a[:,2])),3),
            signed_filled_width_change_mm=round(float(np.median(a[:,3])),3)))
    return out

def landmarks(g,ref,current,idx):
    obs=ref['points'];q=g.strip(ref,obs)
    projections={k:g.coords(current,c) for k,c in current['points'].items()}
    rows=[]
    for k,pt in q.items():
        a=obs[k]
        u,v=a['pixel'];budget=a['read_px']*ref['mm_px']
        x,y=pt
        b=projections.get(k)
        if b is None:raise ValueError(k)
        z_bias=b[1]-y
        kind=('eye_level_only' if idx in (1,2) and k.startswith('pupil') else 'feature_proposal') if g.head else (
            'tip_proxy' if k.startswith('middle_tip') else 'internal_joint_proposal')
        if idx in (1,2) and k.startswith('ear_rim_outer'):kind='nonhomologous_frontal_and_lateral_rim'
        rows.append(dict(feature=k,source_x_px=round(u,3),source_y_px=round(v,3),
            reading_window_mm=round(max(budget),2),ref_screen_mm=round(x,3),ref_z_mm=round(y,3),
            model_screen_mm=round(b[0],3),model_z_mm=round(b[1],3),
            d_screen_mm=round(b[0]-x,3) if kind not in ('eye_level_only','nonhomologous_frontal_and_lateral_rim') else '',d_z_mm=round(z_bias,3) if not kind.startswith('nonhomologous') else '',status=kind))
    return rows
def intervals(g,mask,z):
    # Retain disconnected intervals (hand, central contour, hand), never bridge occlusions.
    idx=g.row(z)
    if idx>=len(mask) or idx<0:return []
    flag=mask[idx];e=np.flatnonzero(np.diff(np.r_[False,flag,False]))
    return [(g.x[a],g.x[b-1]) for a,b in e.reshape(-1,2)]
def as_intervals(L):
    return '|'.join(f'{a:.2f}..{b:.2f}' for a,b in L)
def cuts(g,m,rev,idx,mask,refmask):
    co=master(g.person,rev)['cuts']
    ux=np.array(AXES[VIEWS[idx]][0])
    table=[]
    for k,(pl,contours) in co.items():
        if not k.startswith('H' if g.head else 'T') or len(k)!=3 or not k[1:].isdigit():continue
        z=pl['center'][2]
        if g.row(z)>=len(g.z):continue
        projected=[]
        for c in contours:
            pts=vec(pl['center'])+np.outer(c[:,0],pl['u'])+np.outer(c[:,1],pl['v'])
            u=pts@ux-m['shift']
            projected.append((u.min(),u.max()))
        if not projected:continue
        a,b=projected[pl['selected']]
        drawn=intervals(g,refmask,z);actual=intervals(g,mask,z)
        table.append(dict(plane=k,title=pl['title'],z_mm=round(z,3),
             drawing_intervals_mm=as_intervals(drawn),render_intervals_mm=as_intervals(actual),
             body_cut_all_projected_intervals_mm=as_intervals(projected),
             main_cut_start_mm=round(a,3),main_cut_end_mm=round(b,3),
             main_cut_span_mm=round(b-a,3)))
    return table
def registered(person,series,idx,revisions):
    g=Grid(person,series)
    r=reference(person,series,idx)
    m={rev:model(person,rev,g.head,idx) for rev in revisions}
    masks={rev:g.raster(obj) for rev,obj in m.items()}
    return g,r,m,g.raster(r),masks
