import csv, json, hashlib, subprocess, tempfile
from pathlib import Path
from collections import Counter
from PIL import Image
from xml.etree import ElementTree as ET
from itertools import combinations
P=Path(__file__).parent
S=Path('/tmp/livs-w103-brand-refs')
records=json.loads((P/'brand-visual-candidates.json').read_text())
queue=json.loads((P/'brand-visual-queue-224.json').read_text())
def lum(h):
 s=[int(h[i:i+2],16)/255 for i in (1,3,5)]
 return sum(a*b for a,b in zip([.2126,.7152,.0722],[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in s]))
def contrast(a,b):
 x,y=sorted([lum(a),lum(b)])
 return round((y+.05)/(x+.05),3)
sizes=[16,24,32]; marks={}
with tempfile.TemporaryDirectory(dir=P) as td:
 for sz in sizes:
  masks={}
  for r in records:
   id=r['brand_id']; f=Path(td)/f'{id}-{sz}.png'
   subprocess.run(['inkscape',str(P/r['identity']['mono_svg']),f'--export-width={sz}',f'--export-filename={f}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   png=Image.open(f).convert('RGBA'); mask=png.getchannel('A'); bbox=mask.getbbox()
   assert png.size==(sz,sz) and bbox
   bits=bytes(1 if x>=128 else 0 for x in mask.getdata())
   masks[id]=bits
   marks.setdefault(id,{})[str(sz)]={'bitmap_size':list(png.size),'ink_bbox':bbox,'opaque_half_threshold_pixels':sum(bits),'ink_ratio':round(sum(bits)/(sz**2),3)}
  assert len(set(masks.values()))==9
  for id,mask in masks.items():
   marks[id][str(sz)]['minimum_pairwise_mask_hamming']=min(sum(a!=b for a,b in zip(mask,other)) for oid,other in masks.items() if oid!=id)
for r in records:
 colors=r['identity']['palette_roles']; marks[r['brand_id']]['contrast_principal_neutral']=contrast(colors['principal'],colors['neutral'])
 marks[r['brand_id']]['text_contrast_4_5_preliminary_pass']=marks[r['brand_id']]['contrast_principal_neutral']>=4.5
# Domestic shared references: attach same contract, never assert individualized source or prototype.
counts={x["sector"]:int(x['D_candidate_count']) for x in csv.DictReader((S/'domestic-sector-summary.csv').open())}
rows=[]
for x in csv.DictReader((S/'domestic-sector-map.tsv').open(),delimiter='\t'):
 rows.append({'sector':x['sector'],'D_candidate_count':counts[x['sector']],'source_ids':x['source_ids'].split(','),'domain_fields':x['scope_specific_fields'].split(','),'evidence_gap':x['gaps'],'identity_contract_ref':'world104-brand-design-contract/R01','status':'common sector template only; individual review required'})
assert len(rows)==15 and sum(x['D_candidate_count'] for x in rows)==172
(P/'domestic-sector-visual-template.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
assert len(queue)==224 and len({x['brand_id'] for x in queue})==224
summary={'source_commit':'3f30b737b4a28fa0270c0ac1baede2fcce1a4271','svg_files':len(list(P.glob('*.svg'))),'rendered_boards':5,'visual_candidates':len(records),'candidate_refs_all':len(queue),'individual_references':52,'shared_sector_references':172,'shared_sectors':15,'marks':marks,'literal_pixel_test':'all 16/24/32 mono raster marks are nonempty and pairwise distinct; this is not a perceptual readability or trademark guarantee','visual_board_review':'identity and product boards 01-03 viewed at raster resolution; contact sheet is a visual index only','outstanding':['G13 lower shelf support/cross section, load, connector and collision unverified; graphic suggests floating shelf; do not model directly','G17 side mockup cannot verify front seat/overall width; add front, plan and dimensional fit, brake and stability tests','L11 16 px monocolor shield internal leaf and stem detail loses resolution; revised negative-space design remains subject to legibility test','L01 bottle diagram aspect is conceptual, not measured; verify true proportions and volume in 3D','G19 real capacity/thermal/electrical operation not specified','Trademark/physical function/official adoption not verified']}
(P/'validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v['contrast_principal_neutral'] for k,v in marks.items()},ensure_ascii=False))
