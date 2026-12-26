import re,csv,collections,json,pathlib,subprocess,hashlib
root=pathlib.Path(__file__).resolve().parent
repo=root.parent/'livs-geo-cache'
sha='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
src='docs/design/unresolved-register-r01.md'
data=subprocess.check_output(['git','-C',str(repo),'show',sha+':'+src])
source_sha=subprocess.check_output(['git','-C',str(repo),'rev-parse',sha+':'+src],text=True).strip()
assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==source_sha
# Primary routing assigns responsibility without implying completed provision.
lanes={'E':'chapters','W':'contract','L':'human','N':'chapters','O':'chapters','A':'chapters','S':'chapters','T':'contract','U':'chapters'}
override={'GAP-L01':'chapters','GAP-L02':'contract','GAP-L13':'chapters','GAP-L14':'chapters','GAP-L15':'chapters','GAP-W09':'assets','GAP-W10':'chapters','GAP-L05':'assets','GAP-N01':'country','GAP-N02':'country','GAP-N08':'assets','GAP-O10':'assets','GAP-S01':'country','GAP-S02':'assets','GAP-S06':'assets','GAP-A02':'urban','GAP-O08':'urban','GAP-A07':'assets','GAP-U05':'assets','GAP-U06':'contract','GAP-U07':'human','GAP-U08':'assets','GAP-U09':'root','GAP-U10':'root','GAP-U11':'root','GAP-U12':'root','GAP-U13':'root','GAP-E07':'root','GAP-T01':'contract'}
stage={'P0':'共通/局所先行試験','P1':'検証街区の設計・統合','P2':'広域拡張・専門種/制度','P3':'公開運用'}
rows=[]
for l in data.decode().splitlines():
 if not l.startswith('|GAP-'): continue
 fields=l.strip('|').split('|')
 assert len(fields)==5,fields
 i,t,p,name,req=fields
 lane=override.get(i,lanes[i.split('-')[1][0]])
 # Do not call any closed merely because an acceptance row exists.
 disposition={'D':'判断の既決照合・未決のみ確認','C':'具体入力候補・未確定','S':'仕様・検査案、実物未検証','R':'参照の収録/不足、正式採用未確認','T':'候補の比較実証必要','V':'実ゲーム証跡待ち'}[t]
 rows.append([i,t,p,name,req,lane,stage[p],disposition,'open_or_partial',sha,src])
assert len(rows)==99 and len({r[0] for r in rows})==99
with (root/'gap-routing.csv').open('w') as f:
 w=csv.writer(f); w.writerow(['gap_id','type','priority','title','original_required_input','primary_lane','phase','review_rule','status','source_commit','source_path']);w.writerows(rows)
counts={k:dict(collections.Counter(r[j] for r in rows)) for k,j in [('type',1),('priority',2),('lane',5)]}
assert counts['type']=={'D':11,'C':9,'S':65,'R':5,'T':3,'V':6}
(root/'gap-audit.json').write_text(json.dumps({'source_blob':source_sha,'rows':len(rows),'counts':counts,'game_pass_inferred':0,'closed_inferred':0},ensure_ascii=False,indent=2)+'\n')
print(counts)
