"""Prepare identical requests and aggregate only real, attested and independently graded returns."""
import argparse
import hashlib
import json
from pathlib import Path as P
from packs import BASE,SKILLS
from geometry import load_mesh,Assessor
PLAN=json.loads((BASE/'setup/trials.json').read_text())
KEYS={'g1':'L1 L2 H1 H2 M1 F1 M2 F2 V1 R1'.split(),
      'form':'mass neck relief oblique inference editable'.split()}
def read(path):
    return json.loads(path.read_text())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def request(case):
    prompt=(BASE/'inputs'/case/'task.txt').read_text()
    return prompt.rstrip()+'\n'+PLAN['case_format'][case]+'\n'+PLAN['identical_suffix']+'\n'
def proof_files(case):
    return (['review.md','findings.csv'] if case=='g1' else
       ['model.blend','recipe.py','settings.json','method.md','observations.csv']+
       [f'{d}/{file}' for d in ('draft','final') for file in
        ('front.png','back.png','right.png','left.png','mesh.json','projections.json')])

def require(condition,message):
    if not condition:
        raise ValueError(message)

def check_entry(case,folder,code):
    meta=read(folder/'record.json')
    inv=read(BASE/'logs/inventory'/f'{case}.json')[code]
    require(meta['head']==inv['head'],'incorrect snapshot')
    require(meta['observed_input_sha256']==inv['files'],'working input changed')
    require(meta['analysis_only'] is False and meta['completed'] is True,'no completed model execution')
    require(meta['metadata_fallback'] is False,'unconfirmed model')
    require(meta['duration_limit_s']==PLAN['limit_seconds'][case],'budget differs')
    require(meta['environment_hash']==digest(BASE/'logs/runtime/environment.json'),'different environment')
    require(meta['cost_status'] in ('measured','not_exposed'),'cost status unknown')
    require(meta['observed_model']==PLAN['model'] and meta['observed_effort']==PLAN['effort'],'model mismatch')
    require(meta['prior_user_turns']==0 and meta['isolated'] is True,'context or filesystem not isolated')
    require(meta['exposure']=={name:SKILLS[name]['sha256'] for name in inv['skills']},'reading mismatch')
    require(meta['tools']==PLAN['tools'] and not meta['network_for_work_tools'],'different tools')
    require(meta['verified_against_logs'] is True and meta['artifacts_verified'] is True,'unverified evidence')
    require(meta['forbidden_change_count']==0,'forbidden change')
    require(0<meta['elapsed_s']<=PLAN['limit_seconds'][case],'invalid duration')
    require((folder/'request.txt').read_bytes()==request(case).encode(),'different request')
    require(isinstance(meta['session_tag'],str) and meta['session_tag'].strip(),'missing session label')
    for name in ['events.jsonl','request.txt',*['out/'+k for k in proof_files(case)]]:
        path=folder/name
        require(path.resolve()==path and path.stat().st_size>0 and meta['sha256'][name]==digest(path),f'file mismatch {name}')
    for line in (folder/'events.jsonl').read_text().splitlines():
        json.loads(line)
    if case=='g1':
        import csv
        with (folder/'out/findings.csv').open() as f:
            rows=csv.DictReader(f)
            require(rows.fieldnames=='id revision view region location evidence judgment confidence priority change retest'.split(),'wrong findings format')
            values=list(rows)
            require(1<=len(values)<=12 and all(None not in v and None not in v.values() for v in values),'invalid findings')
    if case=='form':
        # The supervisor re-extracts geometry from each returned Blender file in an isolated job.
        require(digest(folder/'recapture/mesh.json')==digest(folder/'out/final/mesh.json'),'geometry changed')
        require(digest(folder/'rebuild/mesh.json')==digest(folder/'out/final/mesh.json'),'recipe mismatch')
    return meta

def agreement(case,folder,session_tags):
    ballots=[read(folder/f'grade{n}.json') for n in (1,2)]
    for vote in ballots:
        require(vote['blind'] is True and vote['session_tag'] not in session_tags,'unblinded or dependent judge')
        require(set(vote['scores'])==set(KEYS[case]),'incomplete rubric')
        for k in KEYS[case]:
            s=vote['scores'][k]
            require(type(s) is int and 0<=s<=(1 if case=='g1' else 2),'bad score')
            require(bool(vote['evidence'][k].strip()),'missing evidence')
        for k in ('critical','fp','unsupported'):
            require(type(vote[k]) is int and vote[k]>=0,'invalid defect count')
    require(all(isinstance(vote['session_tag'],str) and vote['session_tag'].strip() for vote in ballots),'missing judge label')
    require(ballots[0]['session_tag']!=ballots[1]['session_tag'],'same judge')
    for key in ('scores','critical','fp','unsupported'):
        require(ballots[0][key]==ballots[1][key],'independent ratings disagree, needs blind adjudication')
    return ballots[0]

def decide(case,items):
    """Only interprets complete ratings. No adoption or product status is written."""
    result=[]
    for a,b in [(items[0],items[1]),(items[3],items[2])]:
        sa,sb=a['scores'],b['scores']
        passed={'no_critical':b['critical']==0,'fp':b['fp']<=a['fp'],'unsupported':b['unsupported']<=a['unsupported']}
        if case=='g1':
            passed.update(lobe=bool(sb['L1']),rim=bool(sb['H1']),quality=sum(sb.values())>=8,
                          gain=sum(sb.values())-sum(sa.values())>=2)
        else:
            fa,fb=a['geometry'],b['geometry']
            passed.update(quality=sum(sb.values())>=10,visual_regression_free=all(sb[k]>=sa[k] for k in sb),
                          geometry=fb['geometry_pass'])
            x,y=fa['summary'],fb['summary']
            passed['gain']=x['hidden_p95_mm']-y['hidden_p95_mm']>=max(.25,.15*x['hidden_p95_mm'])
            for k,v in {'public_p95_mm':.25,'section_p95_mm':.25,'point_p95_mm':.25,'normal_deg':2,
                        'curvature_per_mm':.005,'basin_max_error_mm':.5,'collar_max_error':.02}.items():
                passed['no_regression_'+k]=y[k]-x[k]<=v
        result.append({'gates':passed,'A_score':sum(sa.values()),'B_score':sum(sb.values())})
    if case=='g1':
        stable=abs(result[0]['B_score']-result[1]['B_score'])<=1
    else:
        stable=abs(items[1]['geometry']['summary']['hidden_p95_mm']-items[2]['geometry']['summary']['hidden_p95_mm'])<=.5
    adequate=stable and all(all(pair['gates'].values())for pair in result)
    return {'status':'eligible_for_review_only' if adequate else 'hold','repeatable':stable,'pairs':result}

def aggregate(case,folder):
    root=folder.resolve()/case
    ids=PLAN['arm_map'][case]
    present=[code for code in ids if (root/code/'record.json').is_file()]
    if len(present)!=4:
        return {'status':'not_run' if not present else 'incomplete','records':len(present),
                'missing':[c for c in ids if c not in present],'comparison':None}
    try:
        meta=[check_entry(case,root/code,code) for code in ids]
        tags={m['session_tag']for m in meta}
        require(len(tags)==4,'reused session')
        items=[agreement(case,root/code,tags)for code in ids]
        if case=='form':
            assessor=Assessor(*load_mesh(BASE/'judge/form/truth/mesh.json'))
            for code,rating in zip(ids,items,strict=True):
                rating['geometry']=assessor.measure(*load_mesh(root/code/'recapture/mesh.json'))
        return decide(case,items)
    except (KeyError,ValueError,OSError,TypeError,IndexError) as e:
        return {'status':'review_required','reason':str(e),'comparison':None}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('request').add_argument('case',choices=KEYS)
    sub.add_parser('aggregate').add_argument('folder',type=P)
    args=parser.parse_args()
    if args.cmd=='request':
        print(request(args.case),end='')
    else:
        print(json.dumps({k:aggregate(k,args.folder) for k in KEYS},ensure_ascii=False,indent=2))
