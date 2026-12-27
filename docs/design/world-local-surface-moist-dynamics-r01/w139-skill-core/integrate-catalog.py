import csv,json
from pathlib import Path
P=Path('w139-skill-core');W=Path('w139-skill-world')
a=list(csv.DictReader((P/'catalog-core.csv').open()));b=list(csv.DictReader((W/'catalog-world.csv').open()));cov=list(csv.DictReader((W/'decision-coverage.csv').open()))
rows=[]
aliases={'engine-storage':['E15','E16']}
for r in a:rows.append({'id':r['id'],'name':r['capability_candidate'],'scope':{'V':'visual','M':'modeling','E':'engine','P':'pipeline'}[r['id'][0]],'dependencies':[x for x in r['dependencies'].split() if x!='-'],'acceptance':r['mandatory_test'],'source':'catalog-core.csv','status':'candidate'})
for r in b:
 deps=[]
 for d in r['dependencies'].split():deps.extend(aliases.get(d,[d]))
 rows.append({'id':r['candidate_id'],'name':r['candidate_name'],'scope':r['domain'],'dependencies':deps,'acceptance':r['positive_acceptance'],'source':'../w139-skill-world/catalog-world.csv','status':'candidate'})
D={r['id']:r for r in rows};assert len(D)==len(rows)==125
assert all(d in D for r in rows for d in r['dependencies'])
assert all(r['status']=='mapped' and all(x in D for x in r['candidate_ids'].split()) for r in cov)
# Tarjan SCC: dependence loops become co-development interface groups, not a false sequential order.
idx={};low={};stack=[];on=set();parts=[]
def visit(i):
 idx[i]=low[i]=len(idx);stack.append(i);on.add(i)
 for j in D[i]['dependencies']:
  if j not in idx:visit(j);low[i]=min(low[i],low[j])
  elif j in on:low[i]=min(low[i],idx[j])
 if low[i]==idx[i]:
  g=[]
  while True:
   j=stack.pop();on.remove(j);g.append(j)
   if j==i:break
  parts.append(sorted(g))
for i in D:
 if i not in idx:visit(i)
groups={i:n for n,g in enumerate(parts) for i in g}
levels={}
def lev(n):
 if n not in levels:
  deps={groups[d] for i in parts[n] for d in D[i]['dependencies'] if groups[d]!=n}
  levels[n]=1+max((lev(m) for m in deps),default=-1)
 return levels[n]
for n in range(len(parts)):lev(n)
for r in rows:r['group']=groups[r['id']];r['dependency_level']=levels[groups[r['id']]]
with (P/'catalog-all.csv').open('w',newline='') as f:
 fields=['id','name','scope','dependencies','acceptance','source','status','group','dependency_level'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for r in rows:w.writerow({**r,'dependencies':' '.join(r['dependencies'])})
out={'capabilities':len(rows),'core':len(a),'world':len(b),'mapped_decisions':len(cov),'official_skills':0,'dependency_aliases':aliases,'cycles':[g for g in parts if len(g)>1],'levels':{str(k):[g for n,g in enumerate(parts) if levels[n]==k] for k in sorted(set(levels.values()))},'note':'Dependencies are conceptual interfaces, not an instruction to wait for final completion of all prerequisites. Freeze mock interfaces and develop independent lanes in parallel. Cyclic groups require joint contract and integration testing.'}
(P/'catalog-validation.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
print({k:v for k,v in out.items() if k!='levels'})
