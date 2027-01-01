"""R09 CPU-only multiobjective policy atop exact R08 fixture.
Long-term goals are declared synthetic inputs, separate from inferred preference.
No external compute. The legacy update rule remains unchanged for comparison.
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib
import numpy as np
from r08_ai_cpu import (
    Simulation, ACTIONS, LEISURE, READ, CRAFT, GARDEN, WALK, WORK, REST, MEAL,
    N_ACTIONS, STATE_ARRAYS, UINT, rng100, digest_json, jwrite
)
SCHEMA="livs-cpu-ai-multi-r09-v1"
WORLD="R08-SYNTHETIC" # preserve same compare fixture; W142 bridge is its own world
BRANCH="main-probe"
POLICIES=("fixed","preference","multi")
G_KINDS=("enjoyment","generalist","specialist")
GOAL_ARRAYS=("goal_kind","target")
# Predeclared weights from single separate calibration seed, see calibration record.
BROAD_WEIGHT=400
SPEC_WEIGHT=180
GOAL_CAP=165 # retained metadata; R09 priority ranking never overrides need/schedule

def goals(ids,seed):
    """Explicit benchmark charter: 3 classes overlapping identical preference distributions."""
    kind=(rng100(ids,0,301,seed)%3).astype(np.int8)
    target=np.zeros((len(ids),N_ACTIONS),dtype=np.int16)
    target[np.ix_(kind==1,LEISURE)]=60
    spec=np.where(rng100(ids,0,302,seed)<50,CRAFT,WALK)
    rows=np.flatnonzero(kind==2)
    target[rows,spec[rows]]=90
    return kind,target

def practice_bonus(kind,target,skill):
    deficit=np.maximum(0,target-skill)
    w=np.where(kind==1,BROAD_WEIGHT,np.where(kind==2,SPEC_WEIGHT,0)).astype(np.int16)
    return (deficit.astype(np.int32)*w[:,None].astype(np.int32)//100).astype(np.int16)

class MultiSimulation(Simulation):
    def __init__(self,n,seed=20270102,policy="multi"):
        if policy not in POLICIES: raise ValueError("policy")
        super().__init__(n,seed,policy!="fixed")
        self.policy=policy
        self.goal_kind,self.target=goals(self.ids,seed)
    def set_goal(self,actor,kind,target):
        """A synthetic charter update at the authoritative caller; not a product authority API."""
        i=actor-1;v=np.asarray(target,dtype=np.int64)
        if i<0 or i>=self.n or kind not in range(3) or v.shape!=(N_ACTIONS,) or np.any(v<0) or np.any(v>100) or np.any(v[:READ]):
            raise ValueError("goal")
        if (kind==0 and np.any(v)) or (kind==2 and np.count_nonzero(v)!=1) or (kind==1 and np.count_nonzero(v)<2):raise ValueError("goal structure")
        self.goal_kind[i]=kind;self.target[i]=v.astype(np.int16)
    def leisure_priority(self,base=None):
        s=super().scores() if base is None else base
        pri=s[:,LEISURE].copy()
        if self.policy=="multi":
            bonus=practice_bonus(self.goal_kind,self.target,self.skill)[:,LEISURE]
            pri=np.where(self.knowledge[:,LEISURE],pri+bonus,-10000)
        return pri
    def plan(self):
        base=super().scores()
        idx=np.argmax(base,axis=1).astype(np.int8)
        leisure=(idx>=READ)
        # Long-term ranking never raises leisure above needs or schedule.
        idx[leisure]=LEISURE[np.argmax(self.leisure_priority(base),axis=1)][leisure]
        active=(idx>=READ)&(rng100(self.ids,self.tick,140,self.seed)<16)
        explore_scores=np.column_stack([rng100(self.ids,self.tick,150+int(a),self.seed) for a in LEISURE])
        explore_scores=np.where(self.knowledge[:,LEISURE],explore_scores,-1)
        idx[active]=LEISURE[np.argmax(explore_scores,axis=1)][active]
        idx[self.controller==1]=-1
        for i,q in self.pending.items(): idx[i]=q["action"]
        return idx
    def fingerprint(self):
        base=super().fingerprint()
        h=hashlib.sha256()
        h.update(str([SCHEMA,base,self.policy,BROAD_WEIGHT,SPEC_WEIGHT,"priority_within_leisure_only"]).encode())
        for a in GOAL_ARRAYS:
            v=getattr(self,a);h.update(a.encode());h.update(v.tobytes())
        return h.hexdigest()
    def save(self,path):
        meta=dict(schema=SCHEMA,world=WORLD,branch=BRANCH,n=self.n,seed=self.seed,tick=self.tick,policy=self.policy,
                  pending=self.pending,trace=self.trace,trace_sha256=digest_json(self.trace),fingerprint=self.fingerprint())
        with open(path,'wb') as f:
            np.savez_compressed(f,meta=np.asarray(json.dumps(meta,sort_keys=True)),
                **{a:getattr(self,a) for a in STATE_ARRAYS+GOAL_ARRAYS})
    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as f:
            meta=json.loads(str(f["meta"]))
            if (meta["schema"],meta["world"],meta["branch"])!=(SCHEMA,WORLD,BRANCH):raise ValueError("snapshot schema/world/branch")
            obj=cls(meta["n"],meta["seed"],meta["policy"]);obj.tick=meta["tick"];obj.pending={int(k):v for k,v in meta["pending"].items()};obj.trace=meta["trace"]
            for a in STATE_ARRAYS+GOAL_ARRAYS:
                v=f[a];e=getattr(obj,a)
                if v.shape!=e.shape or v.dtype!=e.dtype:raise ValueError("snapshot array shape/dtype")
                setattr(obj,a,v.copy())
            if obj.fingerprint()!=meta["fingerprint"] or digest_json(obj.trace)!=meta["trace_sha256"]:raise ValueError("snapshot content hash")
            if not np.array_equal(obj.ids,np.arange(1,obj.n+1,dtype=UINT)):raise ValueError("duplicate/invalid actor")
            if any(x not in range(obj.n) or q["actor"]!=x+1 for x,q in obj.pending.items()):raise ValueError("pending actor")
            if np.any((obj.goal_kind<0)|(obj.goal_kind>2)) or np.any((obj.target<0)|(obj.target>100)) or np.any(obj.target[:,:READ]):raise ValueError("invalid goal")
            return obj
    def summary(self):
        d=super().summary();d["policy"]=self.policy
        d["persistent_array_bytes"]+=sum(getattr(self,a).nbytes for a in GOAL_ARRAYS)
        # Goal eligibility uses deterministic fixture rights, not player's perception. Evaluation only;
        # all arms receive same denominator. No forbidden/unknown action becomes available due to a goal.
        eligible=(self.target>0)&self.rights
        reached=(self.skill>=self.target)&eligible
        target_count=eligible.sum(axis=1); reached_count=reached.sum(axis=1)
        partial=np.minimum(self.skill,self.target)*eligible
        result={}
        for k,kind in enumerate(G_KINDS):
            m=self.goal_kind==k;lc=int(self.count[m][:,LEISURE].sum())
            total=int(target_count[m].sum())
            result[kind]={"actors":int(m.sum()),"mean_reward":float(self.utility[m].sum()/max(1,lc)),
              "mean_skill":float(self.skill[m][:,LEISURE].mean()) if np.any(m) else None,
              "target_slots":total,"reached_slots":int(reached_count[m].sum()),
              "target_slot_rate":float(reached_count[m].sum()/total) if total else None,
              "all_target_actors":int(((target_count>0)&(target_count==reached_count)&m).sum()),
              "target_progress_ratio":float(partial[m].sum()/max(1,(self.target[m]*eligible[m]).sum())) if total else None,
              "leisure_count":lc,"work_count":int(self.count[m,WORK].sum()),"mean_fatigue":float(self.fatigue[m].mean()) if np.any(m) else None,
              "mean_hunger":float(self.hunger[m].mean()) if np.any(m) else None}
        d["goals"]=result
        return d

def main():
    a=argparse.ArgumentParser();a.add_argument("--n",type=int,default=512);a.add_argument("--hours",type=int,default=672)
    a.add_argument("--seed",type=int,default=20270102);a.add_argument("--policy",choices=POLICIES,default="multi")
    a.add_argument("--load");a.add_argument("--save");a.add_argument("--out",required=True);a.add_argument("--trace")
    p=a.parse_args();s=MultiSimulation.load(p.load) if p.load else MultiSimulation(p.n,p.seed,p.policy)
    s.run(p.hours);jwrite(p.out,s.summary())
    if p.trace:jwrite(p.trace,s.trace)
    if p.save:s.save(p.save)
if __name__=="__main__":main()
