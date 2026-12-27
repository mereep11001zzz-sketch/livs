import importlib.util,sys,hashlib,base64,json,random,copy,io
from pathlib import Path
from fractions import Fraction
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
cl=module("clock141_reuse",ROOT/"w141-hydro/clock-contract.py")
co=module("coast141_reuse",ROOT/"w141-hydro/coupled.py")
Clock=cl.Clock
P=ROOT/"w141-root"
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(c,s):
    b=co.state_bytes(s)
    return json.dumps({"clock":c.save(),"model":base64.b64encode(b).decode(),"model_sha256":sha(b)},separators=(",",":"))
def load(txt,mode,dt):
    d=json.loads(txt);c=Clock.load(d["clock"],mode,dt);b=base64.b64decode(d["model"],validate=True)
    if sha(b)!=d["model_sha256"]:raise ValueError("model pin")
    s=co.load_bytes(b)
    if s["steps"]!=c.physical_steps or s["time"]!=c.physical_steps*dt:raise ValueError("clock-model mismatch")
    return c,s
def advance_steps(c,s,count):
    for _ in range(count):
        q={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in s.items()}
        co.step(q,c.step_seconds,c.physical_year_days*86400,5,-3)
        c.commit(1);s=q
    return s
R=[]
for mode in (56,365):
 for dt in (1800,3600):
    total=176543;c=Clock(0,0,mode,dt);a=co.initialise();a=advance_steps(c,a,c.advance(total))
    target=Fraction(total*mode,56);assert c.physical_steps==target//dt
    b=Clock(0,0,mode,dt);s=co.initialise();r=random.Random(141+mode+dt);left=total;backlogs=checkpoints=0
    while left:
        k=min(left,r.randrange(1,8000));n=b.advance(k);left-=k
        s=advance_steps(b,s,r.randrange(n+1));backlogs+=b.pending()>0
        snap=dump(b,s);b,s=load(snap,mode,dt);checkpoints+=1
        t=Fraction(b.calendar_seconds*mode,56)
        assert b.pending()==t//dt-b.physical_steps
        assert Fraction(b.state()["fractional_remainder_numerator"],56)==t%dt
    s=advance_steps(b,s,b.pending())
    assert b.state()==c.state() and all(np.array_equal(s[k],a[k]) for k in a)
    # Reversible failure injected AFTER actual model step, before committing either state.
    b.advance(3600);before=dump(b,s)
    temp={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in s.items()}
    co.step(temp,dt,mode*86400,5,-3)
    # Deliberately reject candidate, leave original unchanged.
    assert dump(b,s)==before and temp["steps"]==s["steps"]+1
    invalid=[]; x=json.loads(before)
    for label,mut in [("bad_model_hash",lambda q:q.update(model_sha256="0"*64)),("clock_model_count",lambda q:q.update(clock=Clock(b.calendar_seconds,b.physical_steps-1,mode,dt).save()))]:
        q=copy.deepcopy(x);mut(q)
        try:load(json.dumps(q),mode,dt)
        except ValueError:invalid.append(label)
        else:raise AssertionError(label)
    try:load(before,56 if mode==365 else 365,dt)
    except ValueError:invalid.append("mode_mismatch")
    else:raise AssertionError("mode_mismatch")
    R.append({"mode":mode,"step_seconds":dt,"expected_physical_steps":int(target//dt),"actual_physics_steps":int(a["steps"]),"checkpoint_count":checkpoints,"backlog_occurrences":backlogs,"all_model_fields_bit_equal":True,"phase_fractional_remainder_seconds":str(target%dt),"artificial_failed_attempt_clock_model_unchanged":True,"negatives":invalid,"state_sha256":sha(co.state_bytes(a))})
(P/"clock-coast-reuse-results.json").write_text(json.dumps({"clock_sha256":sha((ROOT/"w141-hydro/clock-contract.py").read_bytes()),"coast_sha256":sha((ROOT/"w141-hydro/coupled.py").read_bytes()),"rows":R,"scope":"actual short numerical coast rerun; not scientific or engine proof"},indent=2)+"\n")
print([(r["mode"],r["step_seconds"],r["actual_physics_steps"],r["checkpoint_count"]) for r in R])
