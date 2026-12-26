from pathlib import Path
import subprocess as s,hashlib,json,concurrent.futures
p=Path(__file__).resolve().parent;repo=p.parent/'livs-geo-cache'
r09='ea3fe1a4fcfc2180365ac9182c01979f96d5d535'; base='cdf73059c0fbf1bc4726bc79205ace9c0397a695'; ex='cfd50235efca968d9a875535bb905f657554b108'; lid='5787d2b64ff6929439e4920e34c7bede2ef9be18'
g='docs/design/human-liv-g1-design-validation-r01/dv01/'
pairs=[(r09,g+x) for x in ['qa/review-r09-face.md','qa/review-r09-full.md','qa/review-r09-technical.md','views/r09/F01-facial.jpg','views/r09/M01-facial.jpg','qa/section-test-r09.json']]+[(ex,'docs/design/livs-skill-architecture-r01/executable-r01/README.md'),(lid,'docs/design/livs-h02-eyelid-validation-r01/README.md'),(base,'docs/design/human-liv-projection-contract-r01/README.md'),(base,'docs/design/human-liv-projection-contract-r01/visual-crosswalk.csv')]
def get(z):
 ref,r=z
 b=s.check_output(['git','-C',str(repo),'show',ref+':'+r])
 blob=s.check_output(['git','-C',str(repo),'rev-parse',ref+':'+r],text=True).strip()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob
 (p/'source'/r.replace('/','__')).write_bytes(b)
 return dict(commit=ref,path=r,blob=blob,sha256=hashlib.sha256(b).hexdigest(),size=len(b))
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 out=list(pool.map(get,pairs))
(p/'source-extra.json').write_text(json.dumps(out,indent=2)+'\n')
