from pathlib import Path
import json,struct,csv,subprocess,hashlib,math
P=Path(__file__).parent
vr=json.loads((P/'validator-result.json').read_text())
rows=[];details={}
for path in sorted((P/'fixtures').glob('*.glb')):
 b=path.read_bytes();size,typ=struct.unpack_from('<I4s',b,12);assert typ==b'JSON';d=json.loads(b[20:20+size])
 raw=subprocess.check_output([str(P/'loader-probe'),str(path)],text=True).strip().split('\t')
 status=raw[0];rd={'file':path.name,'loader':status,'reason':raw[1] if status=='REJECT' else '',
 'triangles':int(raw[1]) if status=='ACCEPT' else '', 'joints':int(raw[2]) if status=='ACCEPT' else '',
 'skin_vertices':int(raw[3]) if status=='ACCEPT' else '', 'motion_joints':int(raw[4]) if status=='ACCEPT' else '',
 'max_motion_m':float(raw[5]) if status=='ACCEPT' else '', 'color_sum':int(raw[6]) if status=='ACCEPT' else '',
 'validator_errors':vr['files'][path.name]['errors'],'validator_warnings':vr['files'][path.name]['warnings'],
 'textures':len(d.get('textures',[])),'skins':len(d.get('skins',[])),'animations':len(d.get('animations',[])),
 'sparse_accessors':sum('sparse'in a for a in d['accessors']),
 'morph_targets':sum(len(p.get('targets',[])) for m in d.get('meshes',[]) for p in m['primitives']),
 'alpha':','.join(sorted({m.get('alphaMode','OPAQUE') for m in d.get('materials',[])})),
 'file_sha256':hashlib.sha256(b).hexdigest()}
 rows.append(rd);details[path.stem]={'row':rd,'nodes':d.get('nodes',[]),'materials':d.get('materials',[])}
key={r['file'].removesuffix('.glb'):r for r in rows}
checks=[]
def ck(name,cond):
 assert cond,name;checks.append({'id':name,'pass':True})
ck('T01 12 exported fixtures',len(rows)==12)
ck('T02 validator no errors',all(x['validator_errors']==0 for x in rows))
ck('T03 current loader six accepts six rejects',sum(x['loader']=='ACCEPT' for x in rows)==6)
ck('T04 plain works',key['plain']['loader']=='ACCEPT')
ck('T05 root skin accepted with no warnings',key['skin-root']['loader']=='ACCEPT' and key['skin-root']['validator_warnings']==0)
ck('T06 parented skin warns but accepted',key['skin']['loader']=='ACCEPT' and key['skin']['validator_warnings']==1)
ck('T07 skin actual procedural motion',key['skin-root']['joints']==2 and key['skin-root']['max_motion_m']>0)
ck('T08 sparse morph valid but rejected',key['morph']['loader']=='REJECT' and key['morph']['sparse_accessors']>0 and key['morph']['morph_targets']>0)
ck('T09 dense morph valid but rejected',key['morph-dense']['loader']=='REJECT' and key['morph-dense']['sparse_accessors']==0 and key['morph-dense']['morph_targets']>0)
ck('T10 actual texture rejected',key['texture']['loader']=='REJECT' and key['texture']['textures']>0)
ck('T11 actual clip rejected',key['clip']['loader']=='REJECT' and key['clip']['animations']>0)
ck('T12 alpha blend rejected',key['alpha']['alpha']=='BLEND' and key['alpha']['loader']=='REJECT')
ck('T13 combined valid but rejected',key['combined']['loader']=='REJECT' and all(key['combined'][k]>0 for k in ('textures','skins','animations','morph_targets')))
ck('T14 pbr factor-only material accepted but color sum unchanged',key['plain']['color_sum']==key['pbr-factors']['color_sum'] and details['plain']['materials']!=details['pbr-factors']['materials'])
axis={}
for name in ['axis-default','axis-canonical']:
 axis[name]={n['name']:n.get('translation',[0,0,0]) for n in details[name]['nodes']}
def axis_match(name,expected):return all(all(abs(a-b)<1e-6 for a,b in zip(axis[name][k],v)) for k,v in expected.items())
ck('T15 Blender default axis maps Y to minus Z',axis_match('axis-default',{'Axis_Right':[.2,0,0],'Axis_Forward':[0,0,-.3],'Axis_Up':[0,.4,0]}))
ck('T16 rotated fixture matches declared canonical glTF front',axis_match('axis-canonical',{'Axis_Right':[-.2,0,0],'Axis_Forward':[0,0,.3],'Axis_Up':[0,.4,0]}))
r=json.loads((P/'reopen-result.json').read_text())
ck('T17 Blender source reopen plus combined GLB reimport',r['source']['rigged_mesh'] and r['import']['rigged_mesh'] and r['import']['bones']==r['source']['bones'] and r['import']['shape_keys']==r['source']['shape_keys'] and r['import']['mesh_count']==r['source']['mesh_count']==1 and r['glb_sha256']==key['combined']['file_sha256'])
(P/'probe-result.json').write_text(json.dumps({'scope':'isolated read-only compilation of current loader; no game run','checks':checks,'pass':len(checks),'total':len(checks),'axis_translation_m':axis,'rows':rows},indent=2)+'\n')
with (P/'feature-matrix.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(len(checks),'/',len(checks),'tests; validators',sum(x['validator_errors']==0 for x in rows),'/',len(rows),'no errors; loader',sum(x['loader']=='ACCEPT' for x in rows),'accepted')
