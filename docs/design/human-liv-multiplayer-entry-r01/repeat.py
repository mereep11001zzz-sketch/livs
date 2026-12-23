import subprocess,pathlib,csv,json
base=pathlib.Path("outputs");master=json.loads((base/"world-snapshot.json").read_text())
rows=[]
for n in range(5):
 p=pathlib.Path("repeat")/str(n)
 subprocess.run(["python","fixture.py",str(p)],check=True,capture_output=True)
 q=json.loads((p/"world-snapshot.json").read_text())
 same=all((base/f).read_bytes()==(p/f).read_bytes() for f in ["checks.csv","network-trace.csv","group-matches.csv"])
 sameW=master["W"]==q["W"];owners=q["X"]["owners"]
 assert same and sameW and len(owners)==1
 rows.append(dict(run=n+1,checks_trace_groups_equal=same,W_state_equal=sameW,X_race_winner=owners["a"]))
with open("repeat-results.csv","w",newline="") as f:w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
print(rows)
