# Distinct rigid unilateral time stepping: end-gap complementarity solved in force/impulse space.
import pathlib,json
D=pathlib.Path(__file__).resolve().parent
src=(D/'run.py').read_text().split('\nresults11=[]\n')[0]
src=src.replace('min(max(0.,(-k*h*gap-(k*h*h+c*h)*un)/den),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.','max(0.,-yf/(W[n,n]*h))')
src=src.replace('min(max(0.,(-k*h*gap-(k*h*h+c*h)*without)/(1+W[n,n]*(k*h*h+c*h))),max(0.,-yf/(W[n,n]*h))) if yf<0 else 0.','max(0.,-yf/(W[n,n]*h))')
assert 'imp[n]=max(0.,-yf/(W[n,n]*h))' in src
exec(compile(src,str(D/'run.py'),'exec'))
results=[]
for shift in [False,True]:
 for n in [120,240]:
  r=trial(n,shift);results.append(r);print(shift,n,r['completed'],r['phases'][-1]['first_fail'],r['events'],flush=True)
(D/'R11-RIGID.json').write_text(json.dumps(dict(scope='rigid normal complementarity in impulse space, tangential friction projection; both feet free',controls=controls11,results=results),indent=2,default=lambda x:x.item())+'\n')
