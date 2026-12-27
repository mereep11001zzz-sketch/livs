from pathlib import Path
import collections, hashlib, json
ROOT=Path(__file__).resolve().parent.parent
P=ROOT/'w142-qa'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name,r):
    tally=dict(collections.Counter(x['result'] for x in r))
    (P/f'{name}.json').write_text(json.dumps(dict(summary=tally,results=r),indent=2,ensure_ascii=False)+'\n')
    print(name,tally,flush=True)
def ck(r,name,condition,detail=None):
    r.append(dict(test=name,result='PASS' if bool(condition) else 'FAIL',detail=detail))
def unknown(r,name,detail):
    r.append(dict(test=name,result='NOT_VERIFIED',detail=detail))
