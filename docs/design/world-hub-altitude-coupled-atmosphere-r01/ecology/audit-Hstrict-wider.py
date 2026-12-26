#!/usr/bin/env python3
"""Independent same-owner fixed-endpoint necessary screen and actual Hstrict bounded-profile candidate readback; K5 sensitivity only."""
import pathlib,json,sys,hashlib,numpy as np
base,territory,doc,o=map(pathlib.Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
z=np.fromfile(base/'Hstrict-z.bin','<i2');z5=np.fromfile(base/'K5-z.bin','<i2');L=np.fromfile(base/'D-land.bin','u1').astype(bool);acc=np.fromfile(base/'Hstrict-acc.bin','<i4');spill=np.fromfile(base/'Hstrict-spill.bin','<i4');T=np.load(territory)['territorial_index_candidate'].ravel()
j=json.load(open(doc));assert j['source_height_sha256']==h(base/'Hstrict-z.bin')
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,3000);rr,cc=np.divmod(y,3000);a=np.arcsin(1-2*(r+.5)/1500);b=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((b-a)/2)**2+np.cos(a)*np.cos(b)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def minneed(Z,ep,owners,G):
 r,c=divmod(ep,3000);n=[r*3000+(c-1)%3000,r*3000+(c+1)%3000]
 if r>0:n.append(ep-3000)
 if r<1499:n.append(ep+3000)
 u=[x for x in n if L[x] and T[x] in owners]
 return min(max(0,abs(int(Z[x])-int(Z[ep]))-10*G*km(ep,x)) for x in u) if u else None
report=[];found=0;no=0;proof=0;loops=0;endpoint5=[]
for r in j['rows']:
 old=np.array(r['original_cells']);owners=set(T[old]);assert owners==set(r['old_candidate_owner_codes'])
 rec={'route_id':r['route_id'],'endpoint_requirements':{},'actual_profiles':[],'no_discrete_path':[],'proof_cases':[]}
 for g in [6,12]:
  rec['endpoint_requirements'][str(g)]={'Hstrict':[float(minneed(z,ep,owners,g)) for ep in [old[0],old[-1]]],'K5_sensitivity_only':[float(minneed(z5,ep,owners,g)) for ep in [old[0],old[-1]]]}
 for x in r['necessary_screen_and_search']:
  B=x['offset_bound_m'];G=x['grade_bound_pct'];need=rec['endpoint_requirements'][str(G)]['Hstrict']
  assert np.allclose(need,x['min_required_adjacent_deviation_from_ground_m'],rtol=0,atol=1e-8)
  ok=max(need)<=B+1e-9;assert ok==x['continuous_first_edge_necessary_condition_pass']
  if not ok:proof+=1;rec['proof_cases'].append({'offset_bound_m':B,'grade_pct':G,'bounded_continuous_first_edge_impossible':True});continue
  if 'path_cells' not in x:no+=1;rec['no_discrete_path'].append({'offset_bound_m':B,'grade_pct':G,'buffer_cells':x['buffer_cells'],'search_result':x['search_result']});continue
  p=np.array(x['path_cells']);off=np.array(x['deck_offset_m']);assert p[0]==old[0] and p[-1]==old[-1] and off[0]==off[-1]==0 and L[p].all() and set(T[p])<=owners and np.max(abs(off))<=B
  rr,cc=np.divmod(p,3000);assert np.all(abs(np.diff(rr))+np.minimum(abs(np.diff(cc)),3000-abs(np.diff(cc)))==1)
  d=km(p[:-1],p[1:]);g=np.max(abs(np.diff(z[p].astype(float)+off))/(10*d));assert g<=G+1e-8 and abs(float(g)-x['max_deck_grade_pct'])<1e-8
  under=int(((spill[p]>z[p])&(spill[p]>z[p].astype('i4')+off)).sum());repeat=len(p)-len(set(p));assert under==x['profile_below_positive_diagnostic_spill_cells'] and repeat==x['repeated_projection_cells'] and abs(d.sum()-x['distance_km'])<1e-8
  # Duplicate projected cells with different deck offsets are graph states, not valid separated engineering alignment.
  rec['actual_profiles'].append({'offset_bound_m':B,'grade_bound_pct':G,'buffer_cells':x['buffer_cells'],'distance_km':float(d.sum()),'deck_grade_pct':float(g),'repeated_projection_cells':repeat,'profile_below_positive_spill_cells':under,'road_acc1000_contacts':int((acc[p]>=1000).sum()),'positive_diagnostic_spill_contacts':int((spill[p]>z[p]).sum()),'facility_verified':False});found+=1;loops+=bool(repeat)
 report.append(rec)
out={'source_SHA256':h(doc),'Hstrict_height_sha256':h(base/'Hstrict-z.bin'),'K5_height_sha256':h(base/'K5-z.bin'),'independent_necessary_screen_failures':proof,'actual_bounded_profiles_verified':found,'profiles_with_repeated_cells':loops,'discrete_search_no_candidate_after_necessary_pass':no,'records':report,'K5_scope':'Endpoint adjacent elevation sensitivity only; no routes re-run or Hstrict profiles extrapolated. Existing endpoints must stay fixed. First-edge mathematical proof scoped to native four-neighbor same-prior-owner graph, not subgrid engineering.','adopted':False}
(o/'wider-bounded-audit.json').write_text(json.dumps(out,indent=2)+'\n');print('screen',proof,'found',found,'loops',loops,'no result discrete',no)
