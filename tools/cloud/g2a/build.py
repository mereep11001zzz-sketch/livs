"""One producer for artificial input tables. No scoring tables or case switches."""
from dataclasses import replace
from hashlib import sha256
import numpy as np
from common import RULES as Q, digest, frame, require
from structure import BASE, PARTS, stations, structure, volumes
from surfaces import N, HALF, ellipse, loft, ellipsoid, support, area_curve, solve_bulge, Surface
from branch import pelvic_surface
from metrology import same_boundary


def trunk(t, name, areas):
    p = Q['sections'][name]
    ratio=np.interp(t,[0,.5,1],p['r'])
    z0,z1=p['z']
    xy=ellipse(areas,ratio,2*N)
    n=len(t)
    rings=np.concatenate([xy,np.broadcast_to((z0+(z1-z0)*t)[:,None,None],(n,2*N,1))],axis=2)
    keys={'waist':('pelvis_waist','waist_thorax'),'thorax':('waist_thorax','cervical')}
    return loft(rings,*keys[name],HALF)


def limb(t, key, graph, areas, ratios, layer):
    kind,side=key.split('.')
    name='.'+side
    def xyz(k):
        return graph['joints'][k+name]['xyz_m']
    a,b=Q['sections'][kind]['path']
    points=(1-t[:,None])*xyz(a)+t[:,None]*xyz(b)
    basis=graph['parts'][key]['frame_rows']
    if kind in ('upper','lower'):
        bisector=frame(graph['parts']['upper'+name]['frame_rows'][2]+
                       graph['parts']['lower'+name]['frame_rows'][2])
        # Common miter through the elbow. Interpolate inclination, not distance.
        u=t if kind=='upper' else 1-t
        w=np.clip((u-.65)/.35,0,1)
        w=w*w*(3.-2*w)
        axes=np.array([frame((1-f)*basis[2]+f*bisector[2])[:2] for f in w])
    else:
        axes=basis[:2]
    ratio=np.interp(t,[0,.5,1],ratios)
    if kind=='upper' and layer>0:
        # Shared correction after the initial thorax overlap. Shear only
        # soft cross-sections parallel to their own station, so no area or
        # axial spacing changes. Zero slope and offset at GH and midpoint.
        u=np.minimum(t,.5)
        relief=.021*(u/.2)**2*((.5-u)/.3)**3
        offset=relief*(1 if side=='R' else -1)*[0.,.25,.82,1.][layer]
        points+=offset[:,None]*basis[0]
    rings=points[:,None,:]+ellipse(areas,ratio) @ axes
    ports={'thigh':('knee','hip'),'shank':('ankle','knee'),
           'upper':('elbow','shoulder'),'lower':('wrist','elbow')}
    low,high=ports[kind]
    return loft(rings[::-1],low+name,high+name,HALF)


def section_shells(key, spec, graph, mode):
    kind=key.split('.')[0]
    v=volumes(spec['tissues_kg'][key])
    orig=volumes(BASE['tissues_kg'][key])
    length,ap,ratio=stations(kind,spec,sum(v))
    length0,base,_=stations(kind,BASE,sum(orig))
    require(v[0]==orig[0],'bone mass change is locked')
    t=np.linspace(0,1,2*HALF+1)
    solids=[]
    for i in range(4):
        ratio_soft = sum(v[1:i+1])/sum(v[1:])
        def build(gain):
            def area(x):
                ramp='direct' if mode=='field-local' else mode
                requested=area_curve(x,ap,ramp)
                bone=area_curve(x,base,ramp)*(orig[0]/sum(orig))*(length0/length)
                require(np.all(requested>bone),'insufficient soft volume at '+key)
                a=bone+ratio_soft*(requested-bone)
                if i==3:
                    a=requested
                # Both halves have zero correction on the three prescribed cuts.
                return a*(1.+gain*np.sin(2*np.pi*x)**2)
            if kind=='pelvis':
                branch_rule='field' if mode=='field-local' else mode
                return pelvic_surface(area,spec['half_stance_m'],branch_rule)
            if kind in ('waist','thorax'):
                return trunk(t,kind,area(t))
            return limb(t,key,graph,area(t),ratio,i)
        solids.append(solve_bulge(build,sum(v[:i+1])))
    return solids


def dome(key, spec):
    """The mass proxy terminates at a pole. Its inner solids end separately."""
    vol=volumes(spec['tissues_kg'][key])
    length,areas,_=stations('head',spec,sum(vol))
    t=np.linspace(0,1,2*HALF+1)[:-1]
    def build(gain):
        a=area_curve(t,areas,'direct')*(1.+gain*np.sin(2*np.pi*t)**2)
        xy=ellipse(a,1,2*N)
        rings=np.concatenate([xy,np.broadcast_to((1.48+length*t)[:,None,None],
                                                    (len(t),2*N,1))],axis=2)
        return loft(rings,'cervical',None,HALF,[0,0,1.8])
    base,k=solve_bulge(build,sum(vol))
    anchor=np.array([0,0,1.48])
    return [(replace(base,v=anchor+(base.v-anchor)*(sum(vol[:i])/sum(vol))**(1/3)),k)
            for i in range(1,5)]


def hand(key, spec, graph):
    v=volumes(spec['tissues_kg'][key])
    fixed=volumes(BASE['tissues_kg'][key])
    config=Q['sections']['hand']
    a=config['width_m']/2
    c=config['length_m']/2
    q=graph['parts'][key]
    axes=q['frame_rows']
    center=q['origin_m']-axes[2]*c
    result=[]
    for i in range(4):
        outer=sum(fixed) if i==0 else sum(v)
        scale=(sum(v[:i+1])/outer)**(1/3)
        radii=scale*np.array([a,outer*3/(4*np.pi*a*c),c])
        result.append((ellipsoid(center,radii,axes),0.))
    return result


def foot(key, spec, graph, mode):
    v=volumes(spec['tissues_kg'][key])
    orig=volumes(BASE['tissues_kg'][key])
    config=Q['sections']['foot']
    center=graph['parts'][key]['origin_m'][:2]
    result=[]
    for i,tau in enumerate([.012,.013,.014,.015]):
        total=sum(orig) if i==0 else sum(v)
        a1=config['ankle_area']
        a0=2*(total-np.prod(config['plate_m']))/(.09-.015)-a1
        require(a0>0,'sole exceeds foot volume')
        # The distinct internal ledges keep co-planar plates from coinciding.
        base=support([a0,a1],center,config['plate_m'],config['y_m'],tau,1.,mode)
        factor=np.sqrt(sum(v[:i+1])/base.volume()) if i<3 else 1.
        result.append((replace(base,v=np.c_[center+(base.v[:,:2]-center)*factor,base.v[:,2]]),0.))
    return result


def make_part(key,spec,graph,mode):
    kind=key.split('.')[0]
    if kind=='hand':
        return hand(key,spec,graph)
    if kind=='foot':
        return foot(key,spec,graph,mode)
    if kind=='head':
        return dome(key,spec)
    return section_shells(key,spec,graph,mode)


def stitch(solids):
    """Match semantic cuts before welding. Never weld by geometric proximity."""
    externals = {}
    for key in PARTS:
        surface=solids[key][-1][0]
        for port,(sign,loop) in surface.ports.items():
            label=port+'.'+key[-1] if port in ('sole','ankle') else port
            externals.setdefault(label,[]).append((key,sign,loop))
    offsets, vertices, faces = {}, [], []
    count=0
    for key in PARTS:
        surface=solids[key][-1][0]
        offsets[key]=count
        vertices.append(surface.v)
        faces.append(surface.f+count)
        count+=len(surface.v)
    p=np.concatenate(vertices)
    ids=np.arange(count)
    closed={'sole.L','sole.R','shoulder.R','shoulder.L','wrist.R','wrist.L'}
    ports={}
    for label,entries in externals.items():
        k,s,c=entries[0]
        i=c+offsets[k]
        if label in closed:
            require(len(entries)==1,'duplicated extremity')
            faces.append(np.c_[i,np.roll(i,-1),np.full(len(i),count)][:,::s])
            vertices.append(p[i].mean(axis=0,keepdims=True))
            count+=1
        else:
            require(len(entries)==2,'missing or duplicated interface '+label)
            l,h,d=entries[1]
            j=d+offsets[l]
            require(s==-h,'seam winding')
            same_boundary(label,label,p[i],p[j],np.arange(len(i)),np.arange(len(j)))
            ids[j]=i
        ports[label]=[v[0] for v in entries]
    points=np.concatenate(vertices)
    faces=np.vstack(faces)
    full=np.r_[ids,np.arange(len(ids),len(points))]
    used,reindex=np.unique(full[faces].ravel(),return_inverse=True)
    return points[used],reindex.reshape(-1,3),ports


def build(spec,mode):
    require(mode in ('direct','field','field-local'),'unknown reconstruction')
    graph=structure(spec)
    solids={k:make_part(k,spec,graph,mode) for k in PARTS}
    v,f,ports=stitch(solids)
    graph['interfaces']=ports
    graph['method']=mode
    graph['surface_rule']=('shared-shoulder-clearance-02' if mode!='field-local'
                           else 'matched-linear-area-local-fork-03')
    graph['body_revision']=digest([Q,Q['id'],spec,mode,graph['surface_rule']])
    return graph,solids,v,f


def archive(graph,solids,v,f):
    """The outer surface is one editable object and each partition has a recipe."""
    out={'parts':np.array(PARTS),'exterior_v':v,'exterior_f':f.astype('<i4'),
         'revision':np.array(graph['body_revision'])}
    for key,stack in solids.items():
        for i,(s,k) in enumerate(stack):
            points,ff=s.closed()
            a=key+'_'+str(i)+'_'
            out[a+'v']=points
            out[a+'f']=s.f.astype('<i4')
            out[a+'cap']=ff[len(s.f):].astype('<i4')
            out[a+'mid']=s.mid.astype('<i4')
            out[a+'gain']=np.asarray(k)
            for name,(sign,indices) in s.ports.items():
                out[a+'port_'+name]=np.r_[sign,indices].astype('<i4')
    return out


def unpack(data):
    layers={}
    for key in data['parts']:
        stack=[]
        for i in range(4):
            a=key+'_'+str(i)+'_'
            pts=data[a+'v']
            ports={k[len(a+'port_'):]: (int(data[k][0]),data[k][1:].astype(int))
                   for k in data if k.startswith(a+'port_')}
            s=Surface(pts[:len(pts)-len(ports)],data[a+'f'].astype(int),ports,data[a+'mid'])
            stack.append((s,float(data[a+'gain'])))
        layers[str(key)]=stack
    return layers


def shape_sha(data):
    h=sha256()
    for key,value in sorted(data.items()):
        a=np.ascontiguousarray(value)
        h.update(digest([key,a.dtype.str,a.shape]).encode())
        h.update(a.tobytes())
    return h.hexdigest()
