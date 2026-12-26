import json,collections,gzip
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'digital-input.json').read_text()); z=i['zones']; c={v['id']:v for v in i['countries']}
assert len(c)==172 and len(z)==len({v['id'] for v in z})==528
assert collections.Counter(v['kind'] for v in z)=={'urban':356,'rural':172}
assert sum(v['pop'] for v in z if v['kind']=='urban')==350000000
assert sum(v['pop'] for v in z if v['kind']=='rural')==150000000
assert sum(v['households'] for v in z)==236058650
assert sum(v['connection_envelope'] for v in z)==135000000
assert len({b['id'] for b in i['brands']})==224
# Exclusive simultaneous session demand: local services 25%, remote 75%; counts not people/traffic volume.
scenarios=['normal','backhaul_outage','power_outage','local_backup','restored']
def calc(v,scenario):
    n=v['connection_envelope']; local=n//4; remote=n-local
    device=n*85//100; access=n*(80 if v['kind']=='urban' else 65)//100
    local_server=n*30//100; trunk=n*(85 if v['kind']=='urban' else 60)//100
    if scenario=='backhaul_outage':trunk=0
    if scenario=='power_outage':access=local_server=trunk=0
    if scenario=='local_backup':access=n*40//100;local_server=n*20//100;trunk=0
    # local/remote share the same access and device pool; proportional when constrained.
    pool=min(n,device,access)
    a=min(local,local_server,pool*local//n) if n else 0
    b=min(remote,trunk,pool-a) if n else 0
    # unused device/access remains available to local demand (not double count).
    a=min(local,local_server,pool-b)
    assert 0<=a<=local and 0<=b<=remote and a+b<=pool
    return {'local_demand':local,'remote_demand':remote,'device_limit_test':device,'access_limit_test':access,'local_server_limit_test':local_server,'backhaul_limit_test':trunk,'local_connected':a,'remote_connected':b,'unserved':n-a-b}
for v in z:
    assert v['architecture'] in ('regional_and_local','urban_hub_and_local','local_and_backup')
    v['scenarios']={k:calc(v,k) for k in scenarios}
    v['actual_subscribers']=None;v['actual_network_capacity']=None;v['actual_bandwidth']=None;v['actual_device_owners']=None;v['actual_media_reach']=None;v['actual_path_verified']=False
    v['placement_context']='regional backbone and multiple local access surveys' if v['architecture']=='regional_and_local' else ('urban hub and local access survey' if v['architecture']=='urban_hub_and_local' else 'local access, power resilience and backhaul survey')
def agg(rows):
    return {'zones':len(rows),'pop':sum(v['pop'] for v in rows),'connection_envelope':sum(v['connection_envelope'] for v in rows),'scenario':{k:{f:sum(v['scenarios'][k][f] for v in rows) for f in ('local_demand','remote_demand','local_connected','remote_connected','unserved')} for k in scenarios}}
r={'source_commit':i['source_commit'],'country_count':172,'brand_count':224,'world':agg(z),'urban':agg([v for v in z if v['kind']=='urban']),'rural':agg([v for v in z if v['kind']=='rural']),'minashiro':agg([v for v in z if v['country']=='N08']),'architecture_counts':collections.Counter(v['architecture'] for v in z),'actual_capacity_verified':False}
def save(f,o):(D/f).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
save('digital-review.json',r)
save('country-digital-surveys.json',[{'id':k,'name':v['name'],'wage_index':v['wage_index'],'communication_price_index':v['communication_price_index'],'network_prior':v['network_prior'],'tech_ids':v['tech_ids'],'brand_ids':v['brand_ids'],'result':agg([x for x in z if x['country']==k]),'actual_access_verified':False} for k,v in c.items()])
(D/'zone-digital-surveys.json.gz').write_bytes(gzip.compress(json.dumps(z,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
print(json.dumps(r['world']))
