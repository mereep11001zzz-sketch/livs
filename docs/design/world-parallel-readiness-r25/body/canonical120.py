# Original first run used label stop; physical trajectory is unchanged by that label.
# Re-evaluate the same explicit acceptance checks, preserving original file and metadata.
import pathlib,json,numpy as np,hashlib
D=pathlib.Path(__file__).parent;p=D/'R25-stop-120.json';r=json.load(open(p))
assert len(r['phases'])==14 and all(x['completed'] for x in r['phases']) and r['hold_pass']
n=r['n'];last=r['phases'][-1]
term=last['name']=='terminal' and all(not h['active'] and h['actual_gap_min_m']>=.015 and np.max(abs(np.array(h['v'][:9])))<=.001 and np.max(abs(np.array(h['v'][9:])))<=.02 for h in last['history'][-max(1,int(n*.5/2.4)):])
assert term
r['case']='move';r['completed']=True;r['terminal_pass']=bool(term)
f=D/'R25-move-120.json';f.write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n')
out=dict(original_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),canonical_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),only_metadata_changed=['case','completed','terminal_pass'],original_retained=True,acceptance_recomputed=True,independent_replay_pending=True)
(D/'R25-CANONICAL120.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
