from pathlib import Path
import hashlib,json,gzip,collections,subprocess,math,sys,csv
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parent;W140=ROOT/'recovered/w140/docs/design/world-skill-qualification-boundary-r01';W139=ROOT/'recovered/w139/docs/design/world-local-surface-moist-dynamics-r01';R=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def rows(p):
 p=Path(p);op=gzip.open if p.suffix=='.gz' else open
 with op(p,'rt',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def ck(n,v,detail=None):R.append(dict(test=n,result='PASS' if bool(v) else 'FAIL',detail=detail))
def pending(n,d):R.append(dict(test=n,result='NOT_VERIFIED',detail=d))
def run(lane):
 exec((P/(lane+'-check.py')).read_text(),globals());s=dict(collections.Counter(x['result'] for x in R));(P/('lane-'+lane+'.json')).write_text(json.dumps(dict(summary=s,results=R),ensure_ascii=False,indent=2)+'\n');print(s)
if __name__=='__main__':run(sys.argv[1])
