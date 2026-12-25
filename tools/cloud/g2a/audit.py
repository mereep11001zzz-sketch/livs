"""Measure the archived geometry. Never fill a volume or tensor from the case ID."""
from collections import defaultdict
from hashlib import sha256
import time
import numpy as np

from common import RULES as Q, LIMIT, require, save, digest, frame
from structure import PARTS, TISSUES, ORDER, RHO, signed
from metrology import moments, combine, errors, within, shift
from independent import measure, physical


def flux_sum(items):
    """Flat aggregation about world zero, independent of producer hierarchy."""
    M=sum(m['mass_kg'] for m in items)
    c=np.array([sum(m['com_m'][i]*m['mass_kg'] for m in items)/M for i in range(3)])
    J=np.zeros((3,3))
    for m in items:
        p=np.array(m['com_m'])
        J+=np.array(m['inertia_kg_m2']) + m['mass_kg']*((p@p)*np.eye(3)-np.outer(p,p))
    J-=M*((c@c)*np.eye(3)-np.outer(c,c))
    return dict(volume_m3=sum(m['volume_m3'] for m in items),
                mass_kg=M,com_m=c,inertia_kg_m2=J)


def section(v,center,axis,area,ratio):
    """The cut is already in the raw mesh. Measure actual edges in the section plane."""
    xyz=(v-center)@axis.T
    x,y,z=xyz.T
    span=np.ptp(xyz[:,:2],axis=0)
    actual=.5*(x@np.roll(y,-1)-y@np.roll(x,-1))
    expected=np.array([np.sqrt(4*area*ratio/np.pi),np.sqrt(4*area/np.pi/ratio)])
    offset=np.max(abs((xyz.max(axis=0)+xyz.min(axis=0))*.5))
    return dict(center_m=center,axes=axis,width_depth_m=span,analytic_m=expected,
                area_m2=actual,analytic_area_m2=area,
                max_error_m=max(offset,max(abs(z)),max(abs(span-expected))),
                centroid_offset_m=offset)


def landmark_checks(key,outer,spec,graph):
    family=key.split('.')[0]
    suffix=key[len(family):]
    params=Q['sections'][family]
    info=graph['parts'][key]
    ref=np.array(info['frame_rows'])
    tissue=spec['tissues_kg'][key]
    volume=sum(v/rho for v,rho in zip(tissue,Q['density']))
    out={}
    def j(node):
        return np.array(graph['joints'][node+suffix]['xyz_m'])
    def cut(name,center,area,r,axes=ref):
        indices=outer.mid if name=='mid' else outer.ports[name][1]
        out[name]=section(outer.v[indices],center,axes,area,r)
    if family=='hand':
        local=(outer.v-j('WR'))@ref.T
        dims=np.ptp(local,axis=0)
        want=np.array([.09,6*volume/(np.pi*.09*.18),.18])
        out['proxy']=dict(span_m=dims,analytic_m=want,
            max_error_m=max(max(abs(dims-want)),abs(local[:,2].max())))
    elif family=='foot':
        sole=outer.v[outer.ports['sole'][1]]
        a0=(volume-.00039)*2/.075-.0035
        x=j('ANK')[0]
        points=outer.v[(abs(outer.v[:,2]-.015)<1e-10) &
                       (abs(outer.v[:,0]-x)<.05-1e-10) &
                       (outer.v[:,1]>-.07+1e-10)&(outer.v[:,1]<.19-1e-10)]
        out['base']=section(points,np.array([x,0,.015]),ref,a0,.70)
        cut('ankle',j('ANK'),.0035,1.05)
        cut('mid',np.array([x,0,.0525]),(a0+.0035)/2,.875)
        errors=[max(abs(sole[:,2])),max(abs(sole.min(axis=0)-[x-.05,-.07,0])),
                max(abs(sole.max(axis=0)-[x+.05,.19,0]))]
        for node in ('HEEL','MTP','TOE'):
            p=j(node)
            errors.append(max(abs(p[0]-x),max(-.07-p[1],p[1]-.19,0),abs(p[2]-(.015 if node=='MTP' else 0))))
        out['plate']=dict(minimum_m=sole.min(axis=0),maximum_m=sole.max(axis=0),
                          landmarks_m=[j(k) for k in ('HEEL','MTP','TOE')],max_error_m=max(errors))
    else:
        a,b=params['ends']
        r0,rm,r1=params['r']
        if 'path' in params:
            p,q=map(j,params['path'])
            L=np.linalg.norm(p-q)
            mid=(p+q)/2
            for name in outer.ports:
                start=outer.ports[name][0]>0
                ratio=r0 if start else r1
                axes=ref
                if name.startswith('elbow'):
                    axes=frame((j('GH')-j('EL'))/np.linalg.norm(j('GH')-j('EL'))+
                               (j('EL')-j('WR'))/np.linalg.norm(j('EL')-j('WR')))
                if name.startswith('knee'):
                    ratio=spec['knee_ratio']
                cut(name,p if start else q,a if start else b,ratio,axes)
        else:
            bottom,top=params['z']
            L=top-bottom
            mid=np.array([0.,0.,(bottom+top)/2])
            for name,(sign,indices) in outer.ports.items():
                if name.startswith('hip'):
                    cut(name,np.array([signed(name)*spec['half_stance_m'],0.,.95]),a/2,r0)
                elif sign==1:
                    cut(name,np.array([0.,0.,top]),b,r1)
                else:
                    cut(name,np.array([0.,0.,bottom]),a,r0)
            if family=='head':
                apex=outer.v[outer.v[:,2].argmax()]
                out['apex']=dict(xyz_m=apex,max_error_m=np.max(abs(apex-j('TOP'))))
        cut('mid',mid,(4*volume/L-a-b)/2,rm)
    return out


def port_normals(mesh,indices):
    """One open skin on a cut. Return actual adjacent geometric triangle normals."""
    n=len(mesh.v)
    u=mesh.f.ravel()
    v=np.roll(mesh.f,-1,axis=1).ravel()
    edges=np.minimum(u,v)*n+np.maximum(u,v)
    ix=np.argsort(edges)
    k=np.roll(indices,-1)
    codes=np.minimum(indices,k)*n+np.maximum(indices,k)
    loc=ix[np.searchsorted(edges[ix],codes)]
    require(np.array_equal(edges[loc],codes),'missing port edge')
    a,b,c=mesh.v[mesh.f[loc//3]].transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    return normal/np.linalg.norm(normal,axis=1)[:,None]


def seams(solids,graph):
    out={}
    for label,parts in graph['interfaces'].items():
        if len(parts)!=2:
            continue
        a,b=[solids[k][-1][0] for k in parts]
        sa,x=a.ports[label]
        sb,y=b.ports['ankle' if label.startswith('ankle') else label]
        require(sa==-sb and len(x)==len(y),'reversed or mismatched cut')
        dist=np.linalg.norm(a.v[x]-b.v[y],axis=1)
        cos=(port_normals(a,x)*port_normals(b,y)).sum(axis=1)
        angle=np.rad2deg(np.arccos(cos.clip(-1,1)))
        out[label]=dict(owners=parts,vertex_pairs=len(x),max_delta_m=dist.max(),
                        normal_turn_deg_median_max=[np.median(angle),max(angle)])
    require(len(out)==11,'wrong number of graph interfaces')
    return out


def verify_graph(spec,graph):
    require(len(set(graph['parts']))==16 and set(PARTS)==set(graph['parts'])==set(spec['tissues_kg']),
            'part identity')
    require(graph['units']==Q['units'] and graph['density_kg_m3']==dict(zip(TISSUES,RHO.tolist())),
            'unit or density mismatch')
    names=[]
    for key,part in graph['parts'].items():
        name=key.split('.')[0]
        require((name in Q['proxies'])==part['proxy'],'wrong proxy role')
        require(part['side']==(key[-1] if '.' in key else 'C'),'wrong side')
        mat=np.asarray(part['frame_rows'])
        require(np.linalg.det(mat)>.999999999 and np.max(abs(mat@mat.T-np.eye(3)))<1e-12,'part frame')
        for k in TISSUES:
            require(part['tissue_ids'][k]==key+'.'+k,'swapped tissue ID')
            names.append(part['tissue_ids'][k])
    require(len(set(names))==64,'not 64 unique tissues')
    seen=set()
    for joint,item in graph['joints'].items():
        name=joint.split('.')[0]
        suffix=joint[len(name):]
        p=Q['joints_m'][name].copy()
        if name in ('HIP','KNEE','ANK','HEEL','MTP','TOE'):
            p[0]=spec['half_stance_m']
        if name=='KNEE':
            p[2]=spec['knee_z_m']
        p[0]*=signed(joint)
        require(np.array_equal(p,item['xyz_m']),'joint moved '+joint)
        parent=Q['parents'][name]
        require(item['parent']==(parent+suffix if parent in Q['mirror'] else parent),'parent mismatch')
        seen.add(joint)
    require(len(seen)==len(Q['joints_m'])+len(Q['mirror']),'missing joint')
    return dict(parts=16,regions=len(names),joints=len(seen),
                proxy_ids=[k for k,v in graph['parts'].items() if v['proxy']])


def evaluate(spec,graph,solids,data):
    ids=verify_graph(spec,graph)
    failed=[]
    def expect(test,key):
        if not test:
            failed.append(key)
    regions={}
    measurements={}
    independent=[]
    total=defaultdict(float)
    target=defaultdict(float)
    physical_refs={}
    cuts={}
    for key in PARTS:
        bundle=solids[key]
        outline=bundle[-1][0]
        env=measure(*outline.closed(),1.)
        cuts[key]=landmark_checks(key,outline,spec,graph)
        for name,row in cuts[key].items():
            expect(row['max_error_m']<=LIMIT['m'],key+'/'+name+' dimension')
            if 'analytic_area_m2' in row:
                expect(abs(row['area_m2']-row['analytic_area_m2'])<1e-10,key+'/'+name+' area')
        primary=[]
        other=[]
        inner=None
        mass_goal=np.array(spec['tissues_kg'][key])[ORDER]
        for i,((surf,k),tissue,rho) in enumerate(zip(bundle,TISSUES,RHO)):
            name=key+'.'+tissue
            v,f=surf.layer(inner)
            m=moments(v,f,rho)
            ref=measure(v,f,rho)
            inner=surf
            primary.append(m)
            other.append(ref)
            target[tissue]+=mass_goal[i]
            total[tissue]+=m['mass_kg']
            diff=errors(m,ref)
            expect(physical(m['inertia_kg_m2']) and within(diff),name+' tensor/CoM')
            expect(max(abs(q['mass_kg']-mass_goal[i]) for q in [m,ref])<=LIMIT['kg'],name+' mass')
            regions[name]=dict(target_kg=mass_goal[i],density_kg_m3=rho,mesh=m,flux=ref,
                               delta_kg=m['mass_kg']-mass_goal[i],difference=diff,
                               closed=True,free_section_area_gain=k)
        m=combine(primary)
        ref=flux_sum(other)
        independent.extend(other)
        balance=m['volume_m3']-env['volume_m3']
        diff=errors(m,ref)
        expect(abs(balance)<=LIMIT['partition_volume_m3'],key+' partition sum')
        expect(abs(m['mass_kg']-sum(mass_goal))<=LIMIT['kg'],key+' part mass')
        expect(within(diff) and physical(m['inertia_kg_m2']),key+' hierarchy')
        measurements[key]=dict(goal_kg=sum(mass_goal),mesh=m,flux=ref,difference=diff,
                                exterior_m3=env['volume_m3'],partition_residual_m3=balance)
        meta=graph['parts'][key]
        axes=np.array(meta['frame_rows'])
        com=axes@(m['com_m']-meta['origin_m'])
        j=axes@m['inertia_kg_m2']@axes.T
        physical_refs[key]=dict(revision=graph['body_revision'],mass_kg=m['mass_kg'],
                                centroid_local_m=com,at_centroid_local_kg_m2=j,
                                at_joint_local_kg_m2=j+shift(m['mass_kg'],com))
        expect(within(errors(dict(mass_kg=m['mass_kg'],com_m=axes.T@com+meta['origin_m'],
                                  inertia_kg_m2=axes.T@j@axes),ref)),key+' local frame round trip')
    whole=combine([m['mesh'] for m in measurements.values()])
    all_flux=flux_sum(independent)
    e=errors(whole,all_flux)
    skin=measure(data['exterior_v'],data['exterior_f'],1.)
    balance=whole['volume_m3']-skin['volume_m3']
    expect(abs(balance)<=LIMIT['partition_volume_m3'],'welded volume')
    expect(abs(whole['mass_kg']-sum(target.values()))<=LIMIT['kg'],'whole mass')
    for t in TISSUES:
        expect(abs(total[t]-target[t])<=LIMIT['kg'],t+' total')
    expect(physical(whole['inertia_kg_m2']) and within(e),'whole inertia or CoM')
    connections=seams(solids,graph)
    for k,row in connections.items():
        expect(row['max_delta_m']<=LIMIT['seam_coordinate_m'],k+' contour drift')
    # Independent operation of the same marker in each specimen; label before distance.
    right=solids['thigh.R'][-1][0]
    surface=right.v[right.mid]
    marker=dict(id='thigh.R/medial',owner='thigh.R',station=.5,angle_rad=np.pi,
                xyz_m=surface[surface[:,0].argmin()])
    closest_left=solids['thigh.L'][-1][0].v[:,0].max()
    gap=right.v[:,0].min()-closest_left
    expect(gap>0,'inter-thigh clearance')
    return dict(input_sha=graph['input_sha'],geometry_sha=graph['geometry_sha'],
                body_revision=graph['body_revision'],ids=ids,failures=failed,
                exterior_m3=skin['volume_m3'],exterior_triangles=skin['triangle_count'],
                partition_residual_m3=balance,whole=whole,whole_flux=all_flux,difference=e,
                tissue_kg=total,target_tissue_kg=target,parts=measurements,tissues=regions,
                neutral_proxies=physical_refs,sections=cuts,interfaces=connections,
                right_marker=marker,thigh_x_gap_lower_bound_m=gap)


def run(folder,spec,graph,solids,data):
    start=time.monotonic()
    r=evaluate(spec,graph,solids,data)
    save(folder/'measure.json',r)
    save(folder/'measurement-time.json',dict(seconds=time.monotonic()-start,normalized=digest(r)))
    print('Measured',len(r['tissues']),'regions. Errors:',r['failures'])
    print('mass kg',r['whole']['mass_kg'],'volume L',1000*r['whole']['volume_m3'],
          'gap mm',r['thigh_x_gap_lower_bound_m']*1000,'max mass error kg',
          max(abs(q['delta_kg']) for q in r['tissues'].values()))
    require(not r['failures'],'measurements failed')
