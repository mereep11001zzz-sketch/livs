import numpy as np,json,pathlib,hashlib
r=pathlib.Path(__file__).resolve().parents[1];p=r/'w120-terrain';k5=np.fromfile(r/'w119-terrain-k5/work/K.bin','i2');land=np.fromfile(r/'w118-recovered/terrain-base/D-land.bin','u1').astype(bool)
ledger=json.load(open(p/'hub-candidate-ledger.json'));hubs=json.load(open(r/'w118-recovered/routes-source/hubs.json'));terminal={x['hub_id']:x for x in json.load(open(r/'w118-recovered/routes-source/transport-terminals.json'))};ids=[x['hub_id'] for x in hubs];cells=np.array([x['cell_id'] for x in hubs]);assert len(ids)==len(set(ids))==len(set(cells))==397
assert [x['hub_id'] for x in ledger]==ids and np.array_equal(cells,[x['cell_id'] for x in ledger])
a=np.fromfile(r/'w118-recovered/K3-work/anchor.bin','u1').astype(bool);a[cells]=False
res={}
for label in ['H1','H2','Hmix','Hstrict']:
 raw=np.fromfile(p/label/'K.bin','i2');z=np.load(p/label/'height-patch-from-K5.npz');re=k5.copy();re[z['cell_id']]=z['height_m']; delta=raw[cells].astype('i4')-k5[cells];good=np.array([(x['K5_min_exit_pct'] or 0)<=6 if x.get('K5_min_exit_pct') is not None else False for x in ledger]);res[label]={'patch_exact':bool(np.array_equal(raw,re)),'sha256':hashlib.sha256(raw.tobytes()).hexdigest(),'changed_cells':int(np.count_nonzero(raw!=k5)),'changed_hubs':int(np.count_nonzero(delta)),'old_good_changed':int(np.sum(good&(delta!=0))),'nonhub_anchors_exact':bool(np.array_equal(raw[a],k5[a])),'water_exact':bool(np.array_equal(raw[~land],k5[~land])),'hub_delta_abs_ge500_count':int(np.sum(abs(delta)>=500))}
 if label=='Hstrict':
  affected=[]
  def distance(i,j):
   a,b=divmod(i,3000);c,d=divmod(j,3000);lon1=(b+.5)*2*np.pi/3000;lon2=(d+.5)*2*np.pi/3000;lat1=np.arcsin(1-2*(a+.5)/1500);lat2=np.arcsin(1-2*(c+.5)/1500);return 1250*2*np.arcsin(np.sqrt(np.sin((lat1-lat2)/2)**2+np.cos(lat1)*np.cos(lat2)*np.sin((lon1-lon2)/2)**2))
  for i,x in enumerate(ledger):
   if delta[i]==0:continue
   t=terminal.get(x['hub_id'],{});port=t.get('port_land_cell'); row={'hub_id':x['hub_id'],'country_id':x['country_id'],'cell_id':int(cells[i]),'old_height_m':int(k5[cells[i]]),'new_height_m':int(raw[cells[i]]),'delta_m':int(delta[i]),'coast_hint':x['coast_hint'],'actual_coast_km':x['actual_coast_km'],'port_candidate':port is not None,'selected_sea_terminal':bool(t.get('selected_sea_terminal'))}
   if port is not None:row.update(port_land_cell=port,port_height_m=int(raw[port]),port_distance_km=float(distance(cells[i],port)),hub_port_height_difference_m=int(raw[cells[i]])-int(raw[port]))
   affected.append(row)
  res[label]['changed_coast_hint']=sum(x['coast_hint'] for x in affected);res[label]['changed_port_candidates']=sum(x['port_candidate'] for x in affected);res[label]['selected_sea_terminals_changed']=sum(x['selected_sea_terminal'] for x in affected);res[label]['affected_hubs']=affected
(r/'w120-root/independent-hubs.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps({k:{q:v for q,v in n.items() if q!='affected_hubs'} for k,n in res.items()},indent=2))
