"""Compare two geometric conventions on every R09 upper-lid profile.

All dimensions are millimetres. A crest or hollow is not an anatomical label.
"""
from pathlib import Path
import argparse
import numpy as np

from fold_metrics import rows
from eye_sections import DV, digest, readj, table, json_save
from lid_contact import arc


def read_curve(path):
    s=arc(path)
    mid=int(np.argmin(abs(s-20.)))
    assert abs(s[mid]-20.)<1.e-7 and abs(s[-1]-40.)<1.e-7
    q=path[mid:]-path[mid]
    y=q[:,0]
    turns=np.flatnonzero(np.diff(np.sign(np.diff(y))))+1
    lows=[j for j in turns if y[j]<=min(y[j-1],y[j+1])]
    assert len(lows)>=1 and turns[1]==lows[0]
    pts=[]
    for j in lows:
        a=y[:j].argmax()
        b=j+y[j:].argmax()
        depth=min(y[a]-y[j],y[b]-y[j])
        pts.append((depth,j,a,b))
    best=max(pts,key=lambda p:p[0])
    return q,pts,best


def test():
    # Small first hollow, stronger second one, then a shallower one.
    s=np.array([0.,1.,.968,1.1,-.8,.5,.1,.3])
    q=np.column_stack([s,np.arange(len(s))])
    q=np.vstack((q,[s[-1],7.+20.-arc(q)[-1]]))
    p,pts,best=read_curve(np.vstack(([0.,-20.],q)))
    assert np.array_equal(p,q) and len(pts)==3 and best[1]==4


def collect(folder):
    summary=readj(folder/'metrics.json')
    assert all(digest(folder/k)==v for k,v in summary['hashes'].items())
    out=[]
    base={}
    with np.load(folder/'profiles.npz',allow_pickle=False) as archive:
        for row in rows(folder/'valleys.csv'):
            side,case,pct=row['side'],row['case'],row['percent']
            key=case+'_'+side+'_'+pct
            q,pts,best=read_curve(archive[key])
            d,j,a,b=best
            s=arc(q)
            first=pts[0][1]
            assert abs(float(row['height_mm'])-q[first,1])<1.e-8
            assert abs(float(row['surface_arc_mm'])-s[first])<1.e-8
            if case=='rest':
                base[side,pct]=q[j,1],s[j],d
            start=base[side,pct]
            dz=q[j,1]-start[0]
            out.append(dict(person=row['person'],case=case,side=side,percent=pct,
                station=row['control_station'],x_mm=row['x_mm'],
                local_minima=len(pts),first_Z_mm=q[first,1],first_arc_mm=s[first],
                first_support_mm=pts[0][0],peak_Z_mm=q[j,1],peak_arc_mm=s[j],
                peak_support_mm=d,peak_Y_mm=q[j,0],crest_arc_mm=s[a],return_arc_mm=s[b],
                ending_at_crop=bool(b==len(q)-1),first_is_peak=bool(first==j),
                different_Z_mm=q[j,1]-q[first,1],peak_delta_Z_mm=dz,
                peak_delta_arc_mm=s[j]-start[1],peak_delta_support_mm=d-start[2],
                proposed_Z_mm=row['z_setting_mm'],fill_mm=row['fill_setting_mm'],
                peak_response_minus_setting_mm=dz-float(row['z_setting_mm']),
                visible_crease_width_mm=''))
    table(folder/'features.csv',out)
    return out


def compare(rows):
    summary=[]
    for pid in ['M01','F01']:
        for case in dict.fromkeys(r['case'] for r in rows):
            a=[r for r in rows if r['person']==pid and r['case']==case]
            assert len(a)==26
            named=[r for r in a if r['station']]
            assert len(named)==6
            dev=max(a,key=lambda r:abs(r['different_Z_mm']))
            summary.append(dict(person=pid,case=case,n=len(a),
                first_not_strongest=sum(not r['first_is_peak'] for r in a),
                maximum_disagreement_mm=abs(dev['different_Z_mm']),
                disagreement_side=dev['side'],disagreement_pct=dev['percent'],
                return_at_crop=sum(r['ending_at_crop'] for r in a),
                named_max_response_error_mm=max(abs(r['peak_response_minus_setting_mm']) for r in named),
                all_max_response_error_mm=max(abs(r['peak_response_minus_setting_mm']) for r in a),
                mean_support_change_mm=np.mean([r['peak_delta_support_mm'] for r in a])))
    return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=DV/'parts/h02/fold')
    root=ap.parse_args().root
    test()
    data=collect(root/'M01')+collect(root/'F01')
    out=compare(data)
    table(root/'sensitivity.csv',out)
    files=['sensitivity.csv']+[p+'/'+f for p in ['M01','F01'] for f in ['metrics.json','features.csv']]
    desc=dict(rows=len(data),first_not_strongest=sum(q['first_not_strongest'] for q in out),
        return_at_crop=sum(q['return_at_crop'] for q in out),
        maximum_disagreement_mm=max(q['maximum_disagreement_mm'] for q in out),
        arc_mm=20.,files={k:digest(root/k) for k in files})
    json_save(root/'conventions.json',desc)
    print(desc['rows'],desc['first_not_strongest'],desc['return_at_crop'],desc['maximum_disagreement_mm'])
