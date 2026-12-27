import zipfile
for tag,root,pin in [('139',W139,'d1369e5c2dbf9565a62a7ae0764201f2411aa3dc0af0cec0be8f99ab6713b6aa'),('140',W140,'71f6519938db3754b63b032aa92ed08a186d10975c37a599c7ba15b742132e9f')]:
 z=ROOT/'recovered'/f'LIVS-WORLD{tag}-verified-evidence.zip';ck(tag+' recovered prior exact archive pin',sha(z)==pin)
 with zipfile.ZipFile(z) as a:
  paths=a.namelist();ck(tag+' archive files unique',len(paths)==len(set(paths)),len(paths))
  for p in paths:
   f=ROOT/'recovered'/('w'+tag)/p;ck(tag+' exact extracted path '+p,f.is_file() and hashlib.sha256(a.read(p)).hexdigest()==sha(f))
 for m in root.glob('*/integrity-sha256.txt'):
  for line in m.read_text().splitlines():
   h,n=line.split(maxsplit=1);f=m.parent/n.strip().lstrip('*');ck(tag+' prior internal '+str(f.relative_to(root)),f.is_file() and sha(f)==h)
 q=read(root/f'w{tag}-qa/crosscheck-summary.json');raw=gzip.decompress((root/f'w{tag}-qa/crosscheck.json.gz').read_bytes());ck(tag+' prior independent QA raw hash/tally',hashlib.sha256(raw).hexdigest()==q['raw_sha256'] and json.loads(raw)['summary']==q['summary'],q['summary'])
pending('prior exact Git tree independent object verification','recovered archive pin and all internal file manifests verified; no Git operation in W141, prior exact Git verification preserved as historical evidence')
