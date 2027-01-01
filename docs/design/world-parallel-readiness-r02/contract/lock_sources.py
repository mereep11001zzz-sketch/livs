"""Copies byte-exact previously independently retrieved R01 contract sources."""
import hashlib,json,pathlib,shutil
P=pathlib.Path(__file__).resolve().parent
old=P.parent.parent/'parallel-r01'
M=json.loads((old/'readback/PUBLICATION-MANIFEST.json').read_text())
assert (old/'readback/PUBLICATION-MANIFEST.json').read_bytes()==(old/'PUBLICATION-MANIFEST.json').read_bytes()
wanted=['root/contract_registry.py','root/ADAPTER-LOCATORS.json','root/TYPE-CATALOG.json','root/RESOLVER-SUMMARY.json','root/CONTRACT-SOURCE-CHECK.json']
sel=[r for r in M['files'] if r['path'].startswith('root/contract-original/') or r['path'] in wanted]
assert len(sel)>45
rows=[]
for r in sel:
    path=r['path']; rel=path.removeprefix('root/')
    a=old/'readback/restored'/path;b=old/path
    assert a.read_bytes()==b.read_bytes()
    v=a.read_bytes()
    assert len(v)==r['bytes'] and hashlib.sha256(v).hexdigest()==r['sha256']
    q=P/'source'/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(v)
    rows.append({**r,'copy':'source/'+rel})
out={'repository':'mereep11001zzz-sketch/livs','requested_parent_fixed':'de9d5abefe5c826a77a650713f81b01b5f7d2c7e','verified_archive_fixed':'045a4808c6f22b65d78d3432fd9d71331c80fa60','verification':'Prior independent readback from fixed R01 archive, byte exact against its publication manifest and current working source. Parent handles latest receipt verification.','publication_manifest_sha256':hashlib.sha256((old/'readback/PUBLICATION-MANIFEST.json').read_bytes()).hexdigest(),'files':rows}
(P/'SOURCE-LOCK.json').write_text(json.dumps(out,indent=2)+'\n')
print(len(rows),'source files locked')
