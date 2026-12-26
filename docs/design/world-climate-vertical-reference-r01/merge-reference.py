import json,pathlib,sys,hashlib
out=pathlib.Path(sys.argv[1]);rows=[];sources={}
for s in sys.argv[2:]:
 label,p=s.split(':',1);p=pathlib.Path(p);r=json.load(open(p));sources[label]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'count':len(r)}
 for a in r:
  x={**a,'source_set':label}
  if label=='station':x['group']='IGRA_STATION_'+x['station_id']
  if label=='correspondence' and x['id']=='C7-C-ALT-02':x['source_set']='alternate_motif_not_replacement'
  rows.append(x)
assert len(rows)==len({r['id'] for r in rows})
out.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');out.with_name('merged-reference-provenance.json').write_text(json.dumps(sources,indent=2)+'\n')
