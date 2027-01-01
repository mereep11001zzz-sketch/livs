"""Emit one W142 bridge proposal from actual trained R09 profile.
No external service, no claim the synthetic profile is Aya's authentic historical life.
The observation fixture is explicit and adapter-local. Physical admissibility stays in W142.
"""
import argparse,hashlib,json,pathlib
import numpy as np
from ai_multi import MultiSimulation,practice_bonus
from r08_ai_cpu import ACTIONS,LEISURE,READ,CRAFT,GARDEN,WALK
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def jwrite(path, obj):path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def emit(out):
    out.mkdir(parents=True,exist_ok=True)
    sim=MultiSimulation(512,20270102,"multi");sim.run(672,())
    i=0
    # The fixture has an initial player pose in W142. The four candidate route semantics
    # are supplied by this adapter, NOT discovered world geography or a physics certificate.
    obs={"schema":"livs-route-observation-v1","world":"r09-A-alt78","branch":"candidate",
         "actor":"liv:w131-aya","authoritative_tick":0,"lease":"lease-r09-aya",
         "player_local_mm":[-1000,1100],"source":"W142 initial fixture position + explicit synthetic adapter affordances",
         "candidates":[dict(action=ACTIONS[a],activity_index=int(a),dx=dx,dz=dz,
                           known_from_profile=bool(sim.knowledge[i,a]))
                       for a,dx,dz in [(READ,0,1),(CRAFT,1,0),(GARDEN,0,-1),(WALK,-1,0)]],
         "limits":"one candidate MOVE step; physical clearance and permission must be evaluated by receiver"}
    obs_path=out/'W142-A-observation.json';jwrite(obs_path,obs)
    # Primary policy's actual learned ranking (including declared goal and current known options).
    # Bridge invocation is a route-choice request, not a replay of a 672-h synthetic schedule tick.
    # Use learned score and practice priority, no external route/random labels.
    vals=sim.leisure_priority()[i].tolist()
    candidates=[{**c,"priority":int(vals[list(LEISURE).index(c["activity_index"])] )} for c in obs["candidates"] if c["known_from_profile"]]
    selected=max(candidates,key=lambda c:(c["priority"],-c["activity_index"]))
    model={"schema":"livs-policy-evidence-v1","world":"R08-SYNTHETIC","world_hours_trained":672,"seed":sim.seed,
           "profile_id":int(sim.ids[i]),"profile_adapter_actor":"liv:w131-aya","profile_is_synthetic_surrogate":True,
           "policy":sim.policy,"state_fingerprint":sim.fingerprint(),"goal_kind":int(sim.goal_kind[i]),
           "target":sim.target[i].tolist(),"learned_q":sim.q[i].tolist(),"skills":sim.skill[i].tolist(),
           "knowledge":sim.knowledge[i].tolist(),"priority_candidates":candidates,"selected":selected,
           "source_r09_sha256":sha(HERE/'ai_multi.py'),"source_r08_sha256":sha(HERE/'r08_ai_cpu.py'),
           "numpy_version":np.__version__,"policy_scope":"route-choice rank only, no physical clearance or W142 history claim"}
    model_path=out/'W142-A-model.json';jwrite(model_path,model)
    model_hash=sha(model_path);obs_hash=sha(obs_path)
    rid="ai-r09-aya-"+hashlib.sha256((model_hash+obs_hash).encode()).hexdigest()[:24]
    fields=["LIVS_AI_DECISION_V1",rid,"liv:w131-aya","r09-A-alt78","candidate","0","lease-r09-aya","MOVE",str(selected["dx"]),str(selected["dz"]),model_hash,obs_hash]
    p=out/'W142-A-decision.tsv';p.write_text("\t".join(fields)+"\n",encoding="utf-8")
    (out/'W142-A-decision.tsv.sha256').write_text(sha(p)+"  "+p.name+"\n")
    return fields
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,default=HERE);a=p.parse_args();print("\t".join(emit(a.out)))
