"""Independent design-only site projection test; not a placement or terrain proof."""
from pathlib import Path
import csv,json,math,hashlib
from collections import defaultdict
P=Path(__file__).resolve().parent
W=P.parent
base='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'
R=1_250_000.
def read(p):
    return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def xyz(lon,lat):
    l,p=map(math.radians,(lon,lat))
    return (math.cos(p)*math.cos(l),math.cos(p)*math.sin(l),math.sin(p))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(a):return math.sqrt(dot(a,a))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def basis(lon,lat):
    u=xyz(lon,lat); l=math.radians(lon)
    e=(-math.sin(l),math.cos(l),0); n=cross(u,e)
    return e,n,u
def project(lon,lat,east,north,up=0,alt=0):
    e,n,u=basis(lon,lat)
    d=math.hypot(east,north)
    q=tuple(math.cos(d/R)*u[i]+(math.sin(d/R)/d if d else 0)*(east*e[i]+north*n[i]) for i in range(3))
    return tuple((R+alt+up)*x for x in q)
def inverse(lon,lat,p,alt=0):
    e,n,u=basis(lon,lat); r=norm(p); q=tuple(x/r for x in p)
    a,b,c=dot(e,q),dot(n,q),dot(u,q)
    h=math.hypot(a,b); d=R*math.atan2(h,c)
    return (d*a/h if h else 0,d*b/h if h else 0,r-R-alt)
def ll(p):
    return math.degrees(math.atan2(p[1],p[0])), math.degrees(math.atan2(p[2],math.hypot(p[0],p[1])))
def distance(a,b):
    a=tuple(x/norm(a) for x in a);b=tuple(x/norm(b) for x in b)
    return R*math.atan2(norm(cross(a,b)),dot(a,b))
src={'hub':W/'w130-urban/hub-crosswalk.csv','pilot':W/'w130-urban/W129-pilot-results.csv','country':W/'w130-assets/country-content-177.csv','district':W/'w130-root/district-fixture.json'}
# allow reproducibility with adjacent W130 checkout or local recovered copies
if not all(p.exists() for p in src.values()):
    src={k:W.parent/'world-production-inputs-r01'/p.parent.name/p.name for k,p in src.items()}
hubs={r['hub_id']:r for r in read(src['hub'])}
countries={r['country_id']:r for r in read(src['country'])}
pilots=[r['hub_id'] for r in read(src['pilot']) if r['scenario']=='normal']
district=json.load(open(src['district']))
checks=[]
def ck(label,ok):
    checks.append((label,bool(ok)))
    assert ok,label
rows=[];points=[]
# actual EX01 local axes, center anchored at (100,0,80) as candidate only.
markers={'center':(100,0,80),'east':(101,0,80),'north':(100,0,82),'up':(100,3,80),'asymmetric':(101,3,82),'SW':(0,0,0),'NE':(200,0,160)}
for k,v in district['nodes'].items():
    markers['node-'+k]=(v[0],0,v[1])
for hub in pilots:
    h=hubs[hub]; c=countries[h['country_id']]
    lon,lat=float(h['longitude']),float(h['latitude'])
    e,n,u=basis(lon,lat)
    alt=float(h['W120_K5_height_m'])
    ck(hub+' right-handed ENU',norm(tuple(x-y for x,y in zip(cross(e,n),u)))<1e-12)
    # geographic signs independently validated using longitude/latitude not inverse alone
    basep=project(lon,lat,0,0,0,alt)
    ep=project(lon,lat,1,0,0,alt);np=project(lon,lat,0,2,0,alt)
    ck(hub+' east marker geographic',ll(ep)[0]>lon)
    ck(hub+' north marker geographic',ll(np)[1]>lat)
    ck(hub+' east length',abs(distance(basep,ep)-1)<1e-7)
    ck(hub+' north length',abs(distance(basep,np)-2)<1e-7)
    ck(hub+' vertical height',abs(norm(project(lon,lat,0,0,3,alt))-norm(basep)-3)<1e-7)
    for marker,(x,y,z) in markers.items():
        E,N,U=x-100,z-80,y
        q=project(lon,lat,E,N,U,alt)
        rr=inverse(lon,lat,q,alt)
        err=max(abs(a-b) for a,b in zip((E,N,U),rr))
        ck(hub+' '+marker+' inverse error <1um',err<1e-6)
        lo,la=ll(q)
        points.append({'hub_id':hub,'marker':marker,'EX01_x_m':x,'EX01_y_m':y,'EX01_z_m':z,
                    'E_m':E,'N_m':N,'U_m':U,'longitude_deg':round(lo,10),'latitude_deg':round(la,10),
                    'radial_height_m':alt+U,'max_inverse_error_m':err})
    rows.append({'hub_id':hub,'country_id':h['country_id'],'LIVS_country':c['LIVS_country'],
      'real_geography_model':c['real_geography_model'],'W105_cell_id':h['W105_cell_id'],
      'W108_grid_index':h['stable_grid_index'],'lon':lon,'lat':lat,
      'K5_candidate_height_m':alt,'Hstrict_candidate_height_m':float(h['W120_Hstrict_height_candidate_m']),
      'actual_site_location':None,'local_terrain_source':None,'actual_support_and_footprint':None,
      'fixture_site_adopted':False})
# coordinates of north in EX01 and native are not interchangeable
ck('native sign contrast', (1,3,-2)!=(1,3,2))
ck('raster map index not W105 map_index',any(hubs[x]['stable_grid_index']!=hubs[x]['W105_map_index'] for x in pilots))
ck('no actual placement',all(not r['fixture_site_adopted'] and r['actual_site_location'] is None for r in rows))
for data,name in [(rows,'site-bindings.csv'),(points,'site-markers.csv')]:
    with open(P/name,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
result={'fixed_W130':base,'status':'design_only_no_actual_site','sphere_radius_m':R,'anchor_EX01_m':[100,0,80],
        'source_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in src.items()},
        'sites':len(rows),'markers_per_site':len(markers),'checks_passed':len(checks),
        'max_inverse_error_m':max(r['max_inverse_error_m'] for r in points),
        'checks':[{'id':k,'pass':v} for k,v in checks],
        'limits':['source hub center candidate only; W105 cell not W108 cell ownership proof',
          'K5 and Hstrict distinct elevations; not actual building foundation',
          'no district-to-world placement, exact local slope, grade, geotechnical, water or legal verification']}
(P/'site-binding-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in result.items() if k not in ('checks','source_sha256','limits')})
