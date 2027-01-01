"""Verify local source hashes and deterministically regenerate the audit from immutable inputs."""
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
source=json.loads((p/'source-hashes.json').read_text())
for r in source:
 b=(p/r['local']).read_bytes()
 assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'],r['local']
out=['candidate-input.json','transaction-evidence.json','test-results.json']
before={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in out}
subprocess.run([sys.executable,str(p/'build_and_test.py')],cwd=p,check=True)
after={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in out}
assert before==after,(before,after)
results=json.loads((p/'test-results.json').read_text())
summary=dict(source_hash_count=len(source),reproduced=after,pass_count=results['pass_count'],failure_count=results['failure_count'],actual_gap_closed=0,production_authorized=False)
(p/'verify-results.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
