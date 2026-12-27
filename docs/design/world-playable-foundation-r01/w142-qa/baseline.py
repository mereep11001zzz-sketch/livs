from common import *
import zipfile
r=[]
j=json.loads((P/'preregister.json').read_text())['fixed_baseline']
z=ROOT/'LIVS-WORLD141-verified-evidence.zip';m=ROOT/'w141-package-expected.json'
ck(r,'fixed W141 ZIP SHA',sha(z)==j['zip_sha256'],sha(z));ck(r,'fixed W141 manifest SHA',sha(m)==j['manifest_sha256'],sha(m))
expected=json.loads(m.read_text())['files']; expected={x['path']:x for x in expected}
with zipfile.ZipFile(z) as f:
    inf=f.infolist(); names=[x.filename for x in inf]
    ck(r,'exact archive name set',len(names)==j['entries']==len(set(names)) and set(names)==set(expected),{'entries':len(names),'expected':len(expected)})
    ck(r,'exact aggregate uncompressed bytes',sum(x.file_size for x in inf)==j['uncompressed_bytes'],sum(x.file_size for x in inf))
    for name,x in sorted(expected.items()):
        v=f.read(name)
        ck(r,'zip exact '+name,len(v)==x['bytes'] and hashlib.sha256(v).hexdigest()==x['sha256'])
        prefix='docs/design/world-original-production-skill-r01/'
        p=ROOT/(name[len(prefix):] if name.startswith(prefix) else 'w141-design-index.md')
        if p==ROOT/'README.md':p=ROOT/'w141-root/README.md'
        if p.is_file():ck(r,'scratch exact '+name,p.read_bytes()==v)
        else:unknown(r,'scratch exact '+name,'not present in scratch, archived original valid')
for k,f in [('asset_sha256','w141-asset-aligned/FX01/asset.glb'),('clock_sha256','w141-hydro/clock-contract.py')]:
    ck(r,'trusted '+k,sha(ROOT/f)==j[k],sha(ROOT/f))
fixed={'w141-ledger/source/ledger.py':'e85736e1f0a246e6784e8ece7d84bc6a192b49173a483c417bbaed853defec2d','w141-asset-r3-strict/strict.py':'9d9dc18dddfcc90d0509749c0574f2f5b958ad9cbd22a49f67802bde7d26bf2b'}
for fn,h in fixed.items():
    p=ROOT/fn
    if p.exists():ck(r,'fixed dependency '+fn,sha(p)==h,sha(p))
    else:unknown(r,'fixed dependency '+fn,'not at proposed path; locate using archive manifest')
write('baseline',r)
