import hashlib,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else P.parents[1]/'parallel-r01'
manifest=json.loads((base/'readback'/'PUBLICATION-MANIFEST.json').read_text())
lookup={x['path']:x for x in manifest['files']}
restored=base/'readback'/'restored'
paths=['climate/GLOBAL-QUALIFICATION-STAGES.tsv','climate/MODULE-IO.tsv','climate/README.md','climate/source/r07-README.md','climate/source/r08-README.md','climate/source/r06-README.md','climate/source/r06-GATES.json','climate/source/r06-INPUTS.json','climate/source/r06-atmosphere.py','climate/source/r21-README.md','climate/source/r21-PUBLICATION-MANIFEST.json']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records=[]
for path in paths:
    # archive members may not be listed individually in the outer publication manifest.
    orig=base/path; clone=restored/path
    if not clone.exists(): print('missing',path);continue
    h=sha(clone);expected=lookup.get(path,{}).get('sha256')
    records.append(dict(path=path,sha256=h,bytes=clone.stat().st_size,independently_retrieved_r01_copy_matches=sha(orig)==h,outer_manifest_sha256=expected,outer_manifest_match=None if expected is None else h==expected))
out={'parent_fixed_commit':'de9d5abefe5c826a77a650713f81b01b5f7d2c7e','method':'compare R01 local originals to previously independently fetched and restored R01 publication; no new remote checkout claimed','parent_manifest_sha256':sha(base/'readback'/'PUBLICATION-MANIFEST.json'),'records':records}
out['summary']={'matches':sum(r['independently_retrieved_r01_copy_matches'] and r['outer_manifest_match'] is not False for r in records),'requested':len(paths),'found':len(records)}
(P/'SOURCE-LOCK.json').write_text(json.dumps(out,indent=2)+'\n')
assert out['summary']['matches']==len(paths),out
print(out['summary'])
