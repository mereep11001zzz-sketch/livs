import json
from pathlib import Path
p=Path(__file__).resolve().parent
a=json.load(open(p/'world-refs.json'))['records'];b=json.load(open(p/'east-refs.json'))['places'];m=json.load(open(p/'pilot-manifest.json'))
names={'N08-U01':'千凪','N15-U01':'マルザーン','N18-U04':'クヤンバ','N21-U05':'ノースフィールド','N25-U02':'テリナ'}
out=[]
for h in m['pilots']:
 i=h['hub_id']
 rr=[x for x in a if x.get('target_key')==i or x.get('related_target')==i]
 ee=[x for x in b if x.get('id')==i]
 out.append({'hub_id':i,'country_name_ja':h['country_name_ja'],'country_ground_reference':h['country_reference_names_ja'],'prior_city_prototype_name':names.get(i),'name_status':'W103 mention, not adopted or historic fact' if i in names else 'unresolved','source_records_from_W103':rr+ee,'meaning':'Secondary reference for design; not a 1:1 real-city identity or current dimensions, existing test does not copy city layout'})
(p/'pilot-reference-register.json').write_text(json.dumps({'source_commit':'4361a195de1f7fde36faf3b623763e7bdadf8503','source_paths':['docs/design/world-model-reference-r01/world-refs/references.json','docs/design/world-model-reference-r01/east-refs/references.json'],'records':out},ensure_ascii=False,indent=2)+'\n')
