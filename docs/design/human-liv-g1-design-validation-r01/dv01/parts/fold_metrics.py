"""R09 upper lid sections after reloading the sparse Blender evaluations.

Do not interpret a turning point as a visible skin fold. Include ten additional
sections per eye to check what the three input locations miss.
"""
import argparse,csv
from pathlib import Path
import numpy as np

from eye_sections import (DV, STATIONS, STEP, SHIFT, SIDES, geometry, meta, readj,
                          digest, opening, Mesh, cut_at, unpack, table, json_save)
from lid_contact import fold, branch, crop
from lid_proof import ensure_base
from fold_control import PROBES, field, read, controls


def rows(file):
    with file.open(encoding='utf8') as stream:
        return list(csv.DictReader(stream))


def stations(p, v, t, cache, d):
    lm=readj(DV/p/'r07/landmarks.json')['face']
    xlo,xhi=Mesh(v,t).common(0)
    out=[]
    for side,label in SIDES.items():
        globe=Mesh(*geometry(cache,d,1,'Eye.'+side))
        a,b=[lm[s+'_canthus_screen_'+label][0] for s in ('inner','outer')]
        for i in range(4,17):
            f=i/20.
            x=(1.-f)*a+f*b+SHIFT
            name=next((s for s,u in STATIONS if u==f),'')
            ids=np.flatnonzero((xlo<=x)&(xhi>=x))
            out.append((side,i*5,name,x,ids,cut_at(globe,x)))
    return out


def subject(root,cache,work,p):
    folder=root/'fold'/p
    report=readj(folder/'check.json')
    evidence=readj(folder/'results.json')
    assert all(digest(folder/f)==h for f,h in evidence['files'].items())
    assert report['fold_sha256']==digest(DV/'parts/fold_control.py')
    assert all(digest(root/'r09'/f)==h for f,h in report['fold_inputs'].items())
    assert report['all_layers_exact_after_reset'] and set(report['cases'])==set(PROBES)
    regs=rows(folder/'guides.csv')
    assert all(float(r['total_mm'])==0. for r in regs)
    data=rows(folder/'aperture.csv')
    original={(r['side'],r['position']):r for r in data if r['case']=='rest'}
    for r in data:
        base=original[r['side'],r['position']]
        assert all(base[k]==r[k] for k in ('x_mm','intervals','up_z_mm','low_z_mm'))
    d=meta(p,'r09')
    assert d['blend_sha256']==report['study_sha256']==evidence['study_sha256']
    v,t=geometry(cache,d,1,'Body')
    pts=stations(p,v,t,cache,d)
    base={}
    records=[]
    missing=[]
    patches={}
    with np.load(folder/'sections.npz',allow_pickle=False) as archived:
        for case in PROBES:
            record=report['cases'][case]
            audit=record['audit']
            assert not (audit['problem_pairs'] or audit.get('degenerate') or audit.get('face_turns_gt90'))
            assert record['controls']==PROBES[case]
            sides,z,depth=controls(record['controls'])
            w,q=ensure_base(v,t,record,work/p/(case+'.npz'))
            if not np.array_equal(t,q):
                pts=stations(p,w,q,cache,d)
            for side,percent,key,x,ids,globe in pts:
                skin=cut_at(Mesh(w,q[ids]),x)
                if key:
                    raw=unpack(archived,case+'_'+side+'_'+key)
                    assert len(raw)==len(skin) and all(np.array_equal(a,b) for a,b in zip(raw,skin))
                (lo,hi),=opening(skin,globe)
                # Preserve the two sides of the margin, from the inside wall
                # to the brow. Total trace length is at most 40 mm.
                patches[case+'_'+side+'_'+str(percent)]=crop(branch(skin,hi,True),20.)
                result=fold(skin,hi)
                at=(side,percent)
                if case=='rest':
                    base[at]=(lo,hi,result)
                assert base[at][:2]==(lo,hi)
                coords=read(root/'r09',p,side)[0]
                dz=float(field(abs(x),coords,z)) if side in sides else 0.
                fill=float(field(abs(x),coords,depth)) if side in sides else 0.
                item=dict(person=p,case=case,side=side,percent=percent,control_station=key,x_mm=x,
                          z_setting_mm=dz,fill_setting_mm=fill,opening_mm=hi-lo,
                          height_mm='',surface_arc_mm='',crest_to_valley_Y_mm='',
                          hidden_midpoints='',delta_height_mm='',delta_arc_mm='',
                          delta_depth_mm='',height_response_minus_setting_mm='',
                          visible_crease_mm='')
                if result:
                    depth_mm=result['crest_y_mm']-result['valley_y_mm']
                    item.update(height_mm=result['projected_delta_z_mm'],surface_arc_mm=result['surface_arc_mm'],
                                crest_to_valley_Y_mm=depth_mm,hidden_midpoints=result['hidden_midpoints'])
                    ref=base[at][2]
                    if ref:
                        delta=item['height_mm']-ref['projected_delta_z_mm']
                        item.update(delta_height_mm=delta,delta_arc_mm=item['surface_arc_mm']-ref['surface_arc_mm'],
                                    delta_depth_mm=depth_mm-(ref['crest_y_mm']-ref['valley_y_mm']),
                                    height_response_minus_setting_mm=delta-dz)
                else:
                    missing.append([case,side,percent])
                records.append(item)
    table(folder/'valleys.csv',records)
    np.savez_compressed(folder/'profiles.npz',**patches)
    with np.load(folder/'profiles.npz',allow_pickle=False) as check:
        assert all(np.array_equal(check[k],v) for k,v in patches.items())
    info=dict(person=p,revision='r09',cases=len(PROBES),registered_guides_checked=len(regs),
        unchanged_aperture_rows=len(data),measured=len(records),missing=missing,
        matched_named_sections=sum(bool(r['control_station']) for r in records),
        hashes={f:digest(folder/f) for f in ('results.json','valleys.csv','profiles.npz')})
    json_save(folder/'metrics.json',info)
    print(p,len(records),'missing',missing[:10],len(missing))
    for k in ['inner','middle','outer','narrow','broad','depth','blend']:
        vals=[r for r in records if r['case']==k and r['control_station'] and r['height_mm']!='']
        print(p,k,'height residual / change in depth',round(max(abs(r['height_response_minus_setting_mm']) for r in vals),4),
              round(min(r['delta_depth_mm'] for r in vals),4),round(max(r['delta_depth_mm'] for r in vals),4))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('work',type=Path)
    ap.add_argument('--root',type=Path,default=DV/'parts/h02')
    opt=ap.parse_args()
    for pid in ('M01','F01'):
        subject(opt.root,opt.cache,opt.work,pid)
