import pathlib,json,hashlib,numpy as np,sys
b=pathlib.Path('w118-recovered/terrain-base'); s=pathlib.Path('w118-recovered/routes-source'); o=pathlib.Path('w120-ecology')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
h=json.load(open(s/'hubs.json')); t=json.load(open(s/'transport-terminals.json')); old=json.load(open(s/'review.json'))['input_sha256']
assert all(sha(s/n)==old[n] for n in ['road-corridors.json','sea-corridors.json','transport-terminals.json','hubs.json','routes.json'])
d={q['hub_id']:q for q in h}; assert len(d)==len(h)==397 and len(set(q['cell_id'] for q in h))==397
l=np.fromfile(b/'D-land.bin','u1'); sea=np.fromfile(b/'D-sea.bin','u1'); a=np.fromfile('w118-recovered/K3-work/anchor.bin','u1'); z=np.fromfile(b/'K5-z.bin','i2')
assert sha(b/'K5-z.bin')=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0'
assert len(t)==len(set(q['hub_id'] for q in t))==356
assert all(q['cell']==d[q['hub_id']]['cell_id'] and q['country_id']==d[q['hub_id']]['country_id'] for q in t)
rows=[]
for q in h:
 i=q['cell_id']; r,c=divmod(i,3000); assert l[i] and a[i]
 lon=(c+.5)*360/3000-180;lat=np.degrees(np.arcsin(1-2*(r+.5)/1500))
 assert abs(lon-q['longitude'])<1e-5 and abs(lat-q['latitude'])<1e-5
 ids=np.array([rr*3000+cc%3000 for rr in range(max(0,r-2),min(1500,r+3)) for cc in range(c-2,c+3) if rr!=r or cc%3000!=c]); ids=ids[l[ids].astype(bool)]
 assert len(ids)
 rows.append({'hub_id':q['hub_id'],'country_id':q['country_id'],'cell_id':i,'longitude':q['longitude'],'latitude':q['latitude'],'native_media':'land','K5_height_m':int(z[i]),'K5_neighbor24_median_m':float(np.median(z[ids])),'K5_hub_minus_median_m':float(z[i]-np.median(z[ids]))})
medium={}
for k,mask in [('port_land_cell',l),('port_ocean_cell',sea),('airport_cell',l)]:
 q0=[q for q in t if isinstance(q.get(k),int)]
 wrong=[{'hub_id':q['hub_id'],'cell_id':q[k],'actual_medium':'land' if l[q[k]] else 'ocean' if sea[q[k]] else 'inland_water','selected_sea_terminal':q.get('selected_sea_terminal',False),'selected_air_terminal':q.get('selected_air_terminal',False)} for q in q0 if not mask[q[k]]]
 medium[k]={'source_candidates':len(q0),'matching_native_medium':len(q0)-len(wrong),'legacy_wrong_medium':wrong}
report={'source_hashes':{n:old[n] for n in ['road-corridors.json','sea-corridors.json','transport-terminals.json','hubs.json','routes.json']},'frozen_hubs':len(h),'fixed_native_centers_unique_land_anchors':397,'old_terminal_ids_exact':356,'added_hubs_without_legacy_terminal_record':sorted(set(d)-set(q['hub_id'] for q in t)),'legacy_terminal_medium':medium,'hubs':rows,'limits':'Old terminal candidate media discrepancies are inherited, not validated facilities. No declared hub coordinate changes.'}
(o/'hub-baseline-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print({k:{'source_candidates':v['source_candidates'],'valid':v['matching_native_medium'],'wrong':len(v['legacy_wrong_medium'])} for k,v in medium.items()})
