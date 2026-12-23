import subprocess,pathlib,csv,json
base=pathlib.Path('outputs')
r=[]
for i in range(10):
 p=pathlib.Path('repeat')/str(i)
 subprocess.run(['python','fixture.py',str(p)],check=True,capture_output=True)
 same=(p/'balances.csv').read_bytes()==(base/'balances.csv').read_bytes()
 m=json.loads((p/'meta.json').read_text())
 race=[x['id'] for x in csv.DictReader(open(p/'events.csv')) if x['id'].startswith('race')]
 r.append({'run':i+1,'checks':m['passed'],'total':m['test_count'],'balance_csv_equal':same,'race_winner':race[0]})
assert all(x['checks']==40 and x['balance_csv_equal'] for x in r)
with open('repeat-results.csv','w',newline='') as f:w=csv.DictWriter(f,r[0]);w.writeheader();w.writerows(r)
print(r)
