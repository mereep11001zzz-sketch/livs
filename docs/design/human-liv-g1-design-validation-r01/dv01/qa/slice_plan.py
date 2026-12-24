"""Fixed world sections and review spans, derived solely from R07 before R08 comparisons."""
from pathlib import Path
import argparse
import numpy as np
from layer_replay import DV,meta,readj,digest
from cut import unit,json_save


def plan(pid):
    root=DV/pid/'r07'
    m=meta(pid,'r07')
    lm=readj(root/'landmarks.json')
    face={k:np.array(value,float) for k,value in lm['face'].items() if value is not None}
    height=1800 if pid=='M01' else 1700
    levels=np.arange(1.37,height,3.0)
    levels=np.round(levels,2)
    frames={}
    for frame in (1,2):
        joints=dict(lm['joints'])
        if frame==2:
            joints.update(lm['joints_A'])
        joints={k:np.array(value,float) for k,value in joints.items()}
        windows={}
        cuts={}
        def add_window(name,z):
            index=np.argmin(abs(levels-z))
            start=max(0,min(len(levels)-45,int(index)-22))
            windows[name]={'anchor_z':float(z),'z_mm':levels[start:start+45].tolist()}
        def add_cut(name,origin,u,depth,vertical,kind,side):
            # The face traces and arm/leg cross-sections include the inboard side.
            u=unit(u)
            v=np.array([0.,0.,1.])
            cuts[name]={'center':np.asarray(origin).tolist(),'u':u.tolist(),'v':v.tolist(),
              'n':np.cross(u,v).tolist(),'half_u':depth,'half_z':vertical,'zone':kind,'side':side}
        if frame==1:
            add_window('upper_face',face['lower_lid_screen_left'][2])
            add_window('lower_face',face['lip_contact_mid'][2])
            add_window('chin_neck',face['chin_tip'][2])
            add_window('waist',joints['lumbar'][2])
            add_cut('middle',[0,face['lip_contact_mid'][1],face['lip_contact_mid'][2]],
                    [0,1,0],112,145,'center','midline')
        for side,x,label in [('R',1,'left'),('L',-1,'right')]:
            def j(k):
                return joints[k+'.'+side]
            def f(k):
                return face[k+'_screen_'+label]
            def add(k,origin,depth,vertical,kind,sag=False):
                add_cut(k+'.'+side,origin,[0 if sag else x,1,0],depth,vertical,kind,side)
            for k in ['shoulder','elbow','wrist']+(['hip','knee','ankle'] if frame==1 else []):
                # Keep separate R/L spans when the anchors differ in z, particularly F01 A.
                key=k if joints[k+'.R'][2]==joints[k+'.L'][2] else k+'.'+side
                add_window(key,j(k)[2])
            add('shoulder',j('shoulder'),109,117,'upper')
            add('axilla',.75*j('shoulder')+.25*j('elbow')+[-x*47.,0.,0.],96,96,'upper')
            add('upper_arm',.52*j('shoulder')+.48*j('elbow'),92,110,'upper')
            add('elbow',j('elbow'),88,103,'upper')
            add('forearm',.5*(j('elbow')+j('wrist')),82,115,'upper')
            add('wrist',j('wrist'),72,81,'upper')
            add('palm',j('palm'),64,82,'upper')
            if frame==1:
                for k in ('brow_inner','inner_canthus','lower_lid','outer_canthus','nose_wing',
                          'mouth_corner','jaw_turn','ear_lobe'):
                    add(k,f(k),62,64,'face')
                add('malar',.65*f('outer_canthus')+.35*f('nose_wing'),56,68,'face')
                add('pupil_sag',f('lower_lid'),62,64,'face',True)
                add('alar_sag',f('nose_wing'),58,47,'face',True)
                add('jaw_sag',.55*f('jaw_turn')+.45*face['chin_tip'],100,70,'face',True)
                add('hip',j('hip'),165,149,'lower')
                add('thigh',.55*j('hip')+.45*j('knee'),142,165,'lower')
                add('knee',j('knee'),113,132,'lower')
                add('shin',.52*j('knee')+.48*j('ankle'),102,159,'lower')
                add('ankle',j('ankle'),108,105,'lower')
                add('sole',.25*j('ankle')+.75*j('toe'),125,75,'lower')
                add('heel_sag',j('ankle'),178,114,'lower',True)
        frames[str(frame)]=dict(windows=windows,sections=cuts)
    return dict(person=pid,base='r07',unit='mm',landmarks_sha256=digest(root/'landmarks.json'),
        source_sha256=m['source_sha256'],study_sha256=m['blend_sha256'],cameras_sha256=m['cameras_sha256'],
        z_start_mm=1.37,z_step_mm=3.,z_count=len(levels),height=height,frames=frames,
        stations_mm=[3.,5.,10.],arc_step_at_most_mm=.25,probe_z_step_mm=.5,
        notes=['Standing and A stacks include every layer of Body and every separate garment, not eyes.',
               'Each named span covers 45 horizontal planes. Spans can overlap, and distances can switch parts.',
               'The oblique and sagittal planes are fixed in world coordinates. Both sides use an outward U component.',
               'Half extents are display windows, not anatomical assignments or error tolerances.',
               'Curvature and distances are diagnostic only. No approval thresholds.'])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('dest',type=Path)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    args.dest.mkdir(parents=True,exist_ok=True)
    for pid in ('M01','F01'):
        p=args.dest/(pid+'-plan.json')
        d=plan(pid)
        if args.write:
            json_save(p,d)
        assert d==readj(p),p
        for k,f in d['frames'].items():
            print(pid,k,d['z_count'],len(f['windows']),len(f['sections']),digest(p))


if __name__=='__main__':
    main()
