from pathlib import Path
import hashlib,json,glob
P=Path(__file__).resolve().parent
tree={l.split('\t',1)[1]:l.split()[2] for l in Path('w142-remote-tree.txt').read_text().splitlines() if '\t' in l and l.startswith('100644 blob ')}
inputs={}
paths=['w142-climate/coupled-ice.py','w142-climate/design-freeze.json','w142-climate/design-freeze.sha256','w142-climate/final-run/coupled-results.json','w141-hydro/coupled.py']
paths+=glob.glob('recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-hydro/representative-columns.csv')+glob.glob('recovered/w140/docs/design/world-skill-qualification-boundary-r01/w140-hydro/fixed-temperature-boundary-requirement.csv')
W='recovered/w139/docs/design/world-local-surface-moist-dynamics-r01/w139-food/'
paths += [W+x for x in ('daily.csv.gz','household-supply-peak.csv','README.md','assumptions.json','quality-gate.json')]
for path in paths:
 b=Path(path).read_bytes();blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 matches=[k for k,v in tree.items() if v==blob and k.endswith(path.split('/docs/design/')[-1]) or v==blob and k.endswith(path)]
 assert len(matches)==1,(path,blob,matches)
 inputs[path]={'fixed_commit':'3fadb6a0b528159322c16410ca8af8971d62d94c','repository_path':matches[0],'git_blob_sha1':blob,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
for path in sorted(glob.glob('livs-country-specific-r01/country-setting-*.tsv')+glob.glob('livs-country-specific-r01/population-sensitivity-*.tsv')):
 b=Path(path).read_bytes();inputs[path]={'fixed_commit':'791155d27fc33d5ef00e42570c2f77435dd5136b','repository_path':'docs/design/world-177-country-setting-r01/'+Path(path).name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'evidence':'previous packet fixed diff verified; local retained'}
(P/'source-manifest.json').write_text(json.dumps(inputs,ensure_ascii=False,indent=2))
print('manifest',len(inputs))
