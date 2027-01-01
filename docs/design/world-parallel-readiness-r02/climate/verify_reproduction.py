import os,tempfile,subprocess,shutil,json,hashlib,math
from pathlib import Path
P=Path(__file__).resolve().parent
files=['run.py','run_refined.py','GATES-FROZEN.json','audit_geometry.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def compare(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys();return sum(compare(a[k],b[k]) for k in a)
    if isinstance(a,list):
        assert len(a)==len(b);return sum(compare(x,y) for x,y in zip(a,b))
    if isinstance(a,float):
        assert math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-10),(a,b);return 1
    assert a==b,(a,b);return 1
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    for f in files: shutil.copy2(P/f,d/f)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    for f in ['run.py','run_refined.py','audit_geometry.py']:subprocess.run(['python',str(d/f)],check=True,env=env,capture_output=True)
    report=[]
    for f in ['RESULTS.json','REFINED-RESULTS.json','GEOMETRY-CONTROLS.json']:
        orig=json.loads((P/f).read_text());copy=json.loads((d/f).read_text())
        # Refined result stores the hash of the actual first-pass result; independent ARPACK start can alter roundoff only.
        if f=='REFINED-RESULTS.json':
            assert orig.pop('source_results_sha256')==sha(P/'RESULTS.json')
            assert copy.pop('source_results_sha256')==sha(d/'RESULTS.json')
        count=compare(orig,copy)
        report.append(dict(file=f,source_sha256=sha(P/f),replay_sha256=sha(d/f),exact_bytes=sha(P/f)==sha(d/f),numeric_or_exact_fields=count))
    (P/'REPLAY-VERIFICATION.json').write_text(json.dumps({'match':True,'numeric_relative_tolerance':1e-6,'numeric_absolute_tolerance':1e-10,'scope':'independent local process replay, not remote source re-fetch or physical reference verification','files':report},indent=2)+'\n')
    print(report)
