"""Cross-index actual P1 design work to existing skill registry; never grant certification."""
import csv,json,pathlib,hashlib,collections
P=pathlib.Path(__file__).parent
R=P/'roadmap-sources'
def read(n):return list(csv.DictReader(open(R/n)))
a,b,c=read('catalog-status.csv'),read('catalog-all.csv'),read('skill-map.csv')
assert len(a)==len(b)==125 and {r['id'] for r in a}=={r['id'] for r in b}
assert len(c)==22 and len({r['skill_name'] for r in c})==22
by={r['id']:r for r in a}
assert all(r['broad_status']=='candidate' for r in a)
assert {r['id'] for r in a if r['limited_qualification']}=={'M25','E05','P03'}
route={
'PK02-contract':['E15','E16','SW01','SW02','SW03','SW04','SW05','SW07','SW43','P02','P03','P04'],
'PK08-climate':['E05','SW10','SW13','SW14','SW15','SW44','SW50','SW51','P02','P03','P04','P06'],
'PK08-supply':['SW25','SW26','SW33','SW34','SW37','SW38','SW44','SW45','P02','P03','P04'],
'PK04/06-representative':['V02','M18','M19','M20','M25','E06','SW19','SW20','SW21','SW23','SW25','P02','P03','P04'],
'PK03/07/09-next-inputs':['V03','V06','V08','M02','M03','M05','M06','M07','E04','E07','E08','E12','E13','E14','SW29','SW32','SW40','SW56','SW57']
}
out=[]
for track,ids in route.items():
 for id in ids:
  r=by[id];out.append({'track':track,'skill_id':id,'name':r['name'],'fixed_acceptance':r['acceptance'],'previous_broad_status':r['broad_status'],'previous_limited_qualification':r['limited_qualification'],'current_status':'unchanged_candidate; no new certification','stage':'design_only'})
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
summary={'source_commit':'7c2d902be565b7992a6c62fa9ff64110903787d0','source_files':{n:sha(R/n) for n in ['catalog-status.csv','catalog-all.csv','skill-map.csv','skill-eval-cases.csv']},'existing_project_skill_names':len(c),'candidate_catalog_count':len(a),'limited_prior_recognitions':[{'id':r['id'],'scope':r['limited_qualification']} for r in a if r['limited_qualification']],'current_new_recognitions':0,'route_links':len(out),'distinct_skill_ids':len({r['skill_id'] for r in out})}
(P/'SKILL-ROUTING.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
(P/'SKILL-ROUTING-SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(summary)
