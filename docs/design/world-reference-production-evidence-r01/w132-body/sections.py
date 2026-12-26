from pathlib import Path
import json,csv,hashlib,subprocess,os
P=Path(__file__).resolve().parent
REF='016a599d8882dd12ab385d0799194a40fc4fdd41'
PRE='docs/design/livs-skill-architecture-r01/g2a-r01/'
files={'README.md':'93ef4474ee6a305d1258e39186f2b65266407f29','stage1/matched-technical.md':'076ebac6e3d169f721915cc214a8c158a2b1958d','stage1/review/matched-visual.md':'a633bab0f4b46897c419c4eae857ffd76e04d958','stage1/review/matched-key.json':'5cfa6c4c3ac7c97340e1a38d27618c7e405f0220','stage1/diagnosis.json':'b80ce942041c10dc79d673eb7e36bd3d392463b2','stage1/direct/geometry.npz':'22f15f6b39bfce1360879464feedd39310a9d4f5','stage1/direct/measure.json':'cca6a02fd8acd567a7b87aa595e5be03ecf8fb5f','stage1/direct/input.json':'c92ac1eae4d1b3670f962ac25415c7882942dfd8','stage1/field-local/geometry.npz':'b7f83d963cb90ff61ca138aeb1dbe87e2099552d','stage1/field-local/measure.json':'a5ac1f894350171d820d624ad506097bfdfb63a9','stage1/field-local/input.json':'c92ac1eae4d1b3670f962ac25415c7882942dfd8','stage1/review/K-local.jpg':'a1056bc06953b4b199b466d1bfe33a0b29e91cb4','stage1/review/M-local.jpg':'8d712cb385817db05b65cc1cd7acf5fa39f8afd7'}
manifest=[]
for path,ref in files.items():
 local=P/'source'/path.replace('/','__')
 if not local.exists():
  local.parent.mkdir(exist_ok=True);repo=os.environ.get('LIVS_REPO',str(P.parent/'livs-geo-cache'))
  with local.open('wb') as f:subprocess.run(['git','-C',repo,'show',REF+':'+PRE+path],stdout=f,check=True)
 b=local.read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert sha==ref,path
 manifest.append({'commit':REF,'path':PRE+path,'git_blob':sha,'sha256':hashlib.sha256(b).hexdigest(),'size':len(b)})
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
rows=[]
for mode,k in [('K','direct'),('M','field-local')]:
 d=json.load(open(P/'source'/f'stage1__{k}__measure.json'))
 for part,ss in d['sections'].items():
  for key,s in ss.items():
   if 'width_depth_m' not in s:continue
   rows.append({'mode':mode,'part':part,'section':key,'center_m':json.dumps(s['center_m']),'axes':json.dumps(s['axes']),
                'actual_width_mm':s['width_depth_m'][0]*1000,'actual_depth_mm':s['width_depth_m'][1]*1000,
                'target_width_mm':s['analytic_m'][0]*1000,'target_depth_mm':s['analytic_m'][1]*1000,
                'actual_area_m2':s['area_m2'],'target_area_m2':s['analytic_area_m2'],'max_error_mm':s['max_error_m']*1000,
                'source':'P0 artificial exact measurement, not human dimensions','biological_target':None})
with open(P/'fixed-sections.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('source blobs',len(manifest),'sections',len(rows))
