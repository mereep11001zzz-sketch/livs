"""Keep the R04 landmark IDs and observation masks stable while comparing DV01 drafts."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared'))
from cut import table, json_save
from optic import PUPILS, DV, DESIGN
from identity import digest, readj

REFERENCE=DESIGN/'human-liv-face-identity-r04/landmarks.csv'
REF_HASH='dfaf3ce8b14da3a84c9cc58700aadde0f2f536197f7bb6eaf33faf142328ba6d'
PARENT_HASH='76f3b98075040716043d264fbdf465369a984e6433b37a3841f5a92b7d3acf83'
CLASSES=['visible','estimate_visible','occluded','unobserved']


def read(p):
    with open(p,encoding='utf8') as f:return list(csv.DictReader(f))


def verify(pid,rev,points,lookup):
    p=DV/pid/rev
    profile=read(p/'comparison/face.csv')
    assert [r['feature'] for r in profile]==[r['feature'] for r in points]
    assert len(profile)==41
    assert len(set(r['feature'] for r in profile))==41
    assert all(r['person']==pid and r['revision']==rev for r in profile)
    sh=readj(p/'render-points.json')['render_sha256']
    assert sh==readj(p/'comparison/face-summary.json')['render_sha256']
    assert digest(p/'renders/1-art_head.png')==sh
    assert readj(p/'cameras.json')['art_head']==readj(DV/pid/'r01/cameras.json')['art_head']
    for r,src in zip(profile,points):
        for a,b in [('source_x','x_px'),('source_y','y_px'),('source_read_px','uncertainty_px'),
                    ('visibility','visibility'),('group','group')]:
            assert r[a]==src[b],(pid,rev,r['feature'],r[a],src[b])
        if r['feature'] in PUPILS:
            assert r['status']=='registration' and r['within_read_interval']==''
        elif r['visibility'] in CLASSES[:2]:
            assert r['status']=='compared'
            score=max(abs(float(r[a])) for a in ['du','dv'])
            bound=float(r['source_read_px'])+float(r['render_read_px'])
            assert abs(score-bound)<.001 or (score<=bound)==(r['within_read_interval']=='True')
        else:
            assert r['status']==r['visibility'] and not r['distance_px'] and not r['within_read_interval']
        lookup.setdefault(r['feature'],{})[rev]=r
    rows=[]
    comparison={}
    for code in CLASSES:
        rr=[r for r in profile if r['visibility']==code and r['status']!='registration']
        measured=[r for r in rr if r['status']=='compared']
        dist=[float(r['distance_px']) for r in measured]
        miss=[[r['feature'],float(r['distance_px'])] for r in measured if r['within_read_interval']=='False']
        comparison[code]=dict(count=len(rr),within=len(measured)-len(miss),miss=miss)
        rows.append(dict(person=pid,revision=rev,visibility=code,n=len(rr),assessed=len(measured),
                    in_interval=len(measured)-len(miss) if measured else '',median_px=round(statistics.median(dist),4) if dist else '',
                    max_px=max(dist) if dist else '',outside='|'.join(m[0] for m in miss),render_sha256=sh))
    return rows,comparison


def run(out,versions,parent):
    assert digest(REFERENCE)==REF_HASH
    if parent:assert digest(parent)==PARENT_HASH
    out.mkdir(exist_ok=True,parents=True)
    records=[];measurements=[];obs={}
    for pid in ['M01','F01']:
        points=[r for r in read(REFERENCE) if r['person']==pid]
        lookup={}
        obs[pid]={}
        for rev in versions:
            rows,obs[pid][rev]=verify(pid,rev,points,lookup)
            records+=rows
            if parent and rev=='r03':
                assert obs[pid][rev]==readj(parent)['people'][pid]['observations']
        for name,data in lookup.items():
            ref=data[versions[0]]
            r=dict(person=pid,feature=name,group=ref['group'],visibility=ref['visibility'],status=ref['status'])
            for rev,row in data.items():
                assert row['status']==ref['status']
                for k in ['du','dv','distance_px','within_read_interval']:
                    r[rev+'_'+k]=row[k]
            measurements.append(r)
    table(out/'read-classes.csv',records)
    table(out/'read-by-point.csv',measurements)
    json_save(out/'classes.json',dict(art_landmarks_sha256=REF_HASH,registration=list(PUPILS),
        source_classification='unchanged',read_rule='Each absolute axis delta within sum of reading tolerances. Exclude registration.',
        observations=obs,independent_r03_sha256=PARENT_HASH if parent else None,
        r03_matches_independent=bool(parent and 'r03' in versions)))
    for r in records:
        if r['assessed']:print(*(r[k] for k in ['person','revision','visibility','in_interval','assessed','median_px','outside']))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('versions',nargs='+')
    ap.add_argument('--parent',type=Path)
    a=ap.parse_args()
    run(a.out,a.versions,a.parent)
