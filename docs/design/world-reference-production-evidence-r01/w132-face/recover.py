from pathlib import Path
import subprocess as s, hashlib,json
p=Path(__file__).resolve().parent; repo=p.parent/'livs-geo-cache'
ref='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
rel=[
'docs/design/01-human-liv-style-guide.md',
'docs/design/human-liv-adult-reference-r02/original-concept.png',
'docs/design/human-liv-g1-design-validation-r01/README.md',
'docs/design/human-liv-g1-design-validation-r01/visual-review-r07-next.md',
'docs/design/human-liv-individuality-r01/vr01-vr02-reference-r01/face-axis-review.csv',
'docs/design/human-liv-individuality-r01/vr01-vr02-reference-r01/face-relief-workflow.md',
'docs/design/human-liv-reference-refresh-r01/head-close-manifest.json',
'docs/design/human-liv-head-quant-r02/README.md',
'docs/design/human-liv-head-quant-r02/source-data.json',
'docs/design/human-liv-face-identity-r04/README.md',
'docs/design/human-liv-face-identity-r04/local-contract.csv',
'docs/design/human-liv-integration-r01/completion-matrix.csv',
'docs/design/livs-skill-architecture-r01/executable-integration-design-r01.md',
'.agents/skills/livs-face-anatomy-sculpt/SKILL.md',
'docs/design/human-liv-production-master-r01/README.md',
'docs/design/human-liv-head-sections-r01/README.md',
'docs/design/human-liv-part-decomposition-r01/h02-eye-variation-r01/eyelid-crease-comparison-r01.png',
'docs/design/human-liv-style-alignment-r01/head-turnaround-style-draft.png',
]
out=[]
for r in rel:
 b=s.check_output(['git','-C',str(repo),'show',ref+':'+r])
 blob=s.check_output(['git','-C',str(repo),'rev-parse',ref+':'+r],text=True).strip()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob
 n=r.replace('/','__');(p/'source'/n).write_bytes(b);out.append(dict(commit=ref,path=r,blob=blob,sha256=hashlib.sha256(b).hexdigest(),size=len(b)))
(p/'source-manifest.json').write_text(json.dumps(out,indent=2)+'\n')
