"""LIVS E1: CPU-only, deterministic *candidate* for routine behavior.
No remote services; discrete one-world-hour experiment, not game-time implementation.
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib
import numpy as np

ACTIONS = ("rest","meal","work","reading","craft","garden","walking")
REST, MEAL, WORK, READ, CRAFT, GARDEN, WALK = range(7)
LEISURE=np.array([READ,CRAFT,GARDEN,WALK], dtype=np.int64)
N_ACTIONS=len(ACTIONS)
UINT=np.uint64
SCHEMA="livs-cpu-ai-probe-r08-v1"
WORLD="R08-SYNTHETIC"
BRANCH="main-probe"
CLOCK_MINUTES=185
# Stable per actor/tick/channel, never a mutable shared RNG. Integer arithmetic.
def hash_rng(a,t,k,seed):
    a=np.asarray(a,dtype=UINT)
    with np.errstate(over='ignore'):
        z=(a+UINT(0x9e3779b97f4a7c15)*UINT(t+1)+UINT(seed)+UINT(k)*UINT(0xd1b54a32d192ed03))
        z=(z^(z>>UINT(30)))*UINT(0xbf58476d1ce4e5b9)
        z=(z^(z>>UINT(27)))*UINT(0x94d049bb133111eb)
        return z^(z>>UINT(31))
def rng100(a,t,k,seed): return (hash_rng(a,t,k,seed)%UINT(100)).astype(np.int16)
def digest_json(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def jwrite(path,x): pathlib.Path(path).write_text(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+"\n")
STATE_ARRAYS=('ids','employed','taste','knowledge','q','skill','hunger','fatigue','lease','controller','rights','income','experience','attempts','denied','digest','count','utility','observations','last')
class Simulation:
    def __init__(self,n,seed=20270102,learn=True):
        if n<1 or n>10_000_000: raise ValueError("N exceeds prototype bound")
        if seed<0 or seed>2**32-1: raise ValueError("seed")
        self.n=n; self.seed=seed; self.learn=bool(learn); self.tick=0; self.trace=[]; self.pending={}
        self.ids=np.arange(1,n+1,dtype=UINT)
        self.employed=(rng100(self.ids,0,1,seed)<65)
        self.taste=np.zeros((n,N_ACTIONS),dtype=np.int16)
        # Latent preferences exist in simulated actor physiology; not policy input.
        for a in LEISURE:
            self.taste[:,a]=20+rng100(self.ids,0,10+int(a),seed)*3//4
        self.q=np.full((n,N_ACTIONS),50,dtype=np.int16)
        self.skill=np.zeros((n,N_ACTIONS),dtype=np.int16)
        for a in LEISURE:
            self.skill[:,a]=rng100(self.ids,0,20+int(a),seed)//5
        self.knowledge=np.ones((n,N_ACTIONS),dtype=np.bool_);self.knowledge[:,[READ,GARDEN]]=False
        self.hunger=rng100(self.ids,0,30,seed)//2; self.fatigue=rng100(self.ids,0,31,seed)//2
        self.lease=np.ones(n,dtype=np.int32); self.controller=np.zeros(n,dtype=np.int8)
        self.rights=np.ones((n,N_ACTIONS),dtype=np.bool_);self.rights[:,GARDEN]=(rng100(self.ids,0,32,seed)<70);self.rights[:,WORK]=self.employed
        self.income=np.zeros(n,dtype=np.int32)
        self.experience=np.zeros((n,N_ACTIONS),dtype=np.int32)
        self.attempts=np.zeros((n,N_ACTIONS),dtype=np.int32)
        self.denied=np.zeros(n,dtype=np.int32)
        self.digest=np.zeros(n,dtype=UINT)
        self.count=np.zeros((n,N_ACTIONS),dtype=np.int32)
        self.utility=np.zeros(n,dtype=np.int32); self.observations=np.zeros(n,dtype=np.int32)
        self.last=np.full(n,-1,dtype=np.int8)
    def visible(self):
        # Explicit receipt only; a notice grants knowledge, never actual access or skill.
        day,h=divmod(self.tick,24)
        if h==8:
            visible=(rng100(self.ids,day,40,self.seed)<30)
            read_new=visible & ~self.knowledge[:,READ]
            self.knowledge[read_new,READ]=True; self.observations+=read_new
        if h==17:
            visible=(rng100(self.ids,day,41,self.seed)<23)&self.rights[:,GARDEN]
            garden_new=visible & ~self.knowledge[:,GARDEN]
            self.knowledge[garden_new,GARDEN]=True;self.observations+=garden_new
        # Actual entitlement changes, unknown until next attempt. Separate from policy.
        if day==8 and h==12:
            self.rights[:,GARDEN] &= ~(rng100(self.ids,day,42,self.seed)<40)
    def scores(self):
        # Policy has access to q (or flat prior), skill, needs, schedule and perceived options only.
        day,h=divmod(self.tick,24); work_due=self.employed & (day%7<5) & (9<=h<17)
        scores=np.full((self.n,N_ACTIONS),-10_000,dtype=np.int16)
        q=self.q[:,LEISURE] if self.learn else 50
        scores[:,LEISURE]=q + self.skill[:,LEISURE]//10
        scores[:,LEISURE]+=np.column_stack([rng100(self.ids,self.tick,100+int(a),self.seed)//4 for a in LEISURE])
        scores[:,LEISURE]=np.where(self.knowledge[:,LEISURE],scores[:,LEISURE],-10000)
        scores[:,REST]=np.where(self.fatigue>=64,170+self.fatigue,self.fatigue)
        scores[:,MEAL]=np.where(self.hunger>=65,170+self.hunger,self.hunger)
        # Work is a commitment, not a mandatory player action. Emergency needs override.
        scores[work_due,WORK]=400
        scores[:,MEAL]+=np.where(self.hunger>=82,600,0).astype(np.int16)
        scores[:,REST]+=np.where(self.fatigue>=88,600,0).astype(np.int16)
        if h<=5 or h>=23: scores[:,REST]+=500
        return scores
    def plan(self):
        scores=self.scores()
        idx=np.argmax(scores,axis=1).astype(np.int8)
        # Same exploration schedule in both policies, choose only from admitted knowledge.
        active=(idx>=READ)&(rng100(self.ids,self.tick,140,self.seed)<16)
        explore_scores=np.column_stack([rng100(self.ids,self.tick,150+int(a),self.seed) for a in LEISURE])
        explore_scores=np.where(self.knowledge[:,LEISURE],explore_scores,-1)
        idx[active]=LEISURE[np.argmax(explore_scores,axis=1)][active]
        # Handed-to-player actors do not choose autonomously.
        idx[self.controller==1]=-1
        for i,q in self.pending.items():
            idx[i]=q["action"]
        return idx
    def handoff(self,actor:int,controller:int,epoch:int):
        i=actor-1
        if i<0 or i>=self.n or controller not in (0,1) or epoch!=int(self.lease[i]) or i in self.pending:
            return False
        if controller == int(self.controller[i]): return False
        self.controller[i]=controller;self.lease[i]+=1
        return True
    def request(self,actor,action,epoch,world=WORLD,branch=BRANCH,controller=1,command_id=None):
        i=actor-1
        if not 0<=i<self.n or not 0<=action<N_ACTIONS: return "REJECT_RANGE"
        if world!=WORLD or branch!=BRANCH: return "REJECT_WORLD_BRANCH"
        if epoch!=int(self.lease[i]) or controller!=1 or self.controller[i]!=1: return "REJECT_LEASE"
        canonical=f"{WORLD}/{BRANCH}/{self.tick}/{actor}/{epoch}"
        if command_id is not None and command_id!=canonical: return "REJECT_COMMAND_ID"
        q={"command_id":canonical,"actor":actor,"epoch":epoch,"action":action,"controller":controller,"tick":self.tick}
        if i in self.pending:
            return "DUPLICATE_NO_EFFECT" if q==self.pending[i] else "REJECT_CONFLICT"
        if not self.knowledge[i,action]: return "REJECT_UNKNOWN"
        self.pending[i]=q
        return "PROPOSED"
    def step(self,trace_ids=(1,2,3)):
        self.visible()
        p=self.plan();r=np.arange(self.n)
        active=p>=0;safe=np.maximum(p,0)
        # Authority evaluates independently of scored proposal and currently observed options.
        day,h=divmod(self.tick,24)
        available=(p!=WORK)|((day%7<5)&(9<=h<17))
        admitted=active & self.rights[r,safe] & self.knowledge[r,safe] & available
        denied=active&~admitted
        self.denied += denied
        right_denied=denied & ~self.rights[r,safe]
        self.knowledge[r[right_denied],safe[right_denied]]=False # actual denial receipt is evidence
        self.attempts[r[active],safe[active]]+=1
        self.count[r[admitted],safe[admitted]]+=1
        leisure=admitted&(p>=READ)
        success=leisure & (rng100(self.ids,self.tick,200,self.seed)<(40+self.skill[r,safe]*3//5))
        # A real task attempt has a measured (synthetic) result. A failed attempt may still be enjoyed.
        rewards=np.clip(self.taste[r,safe]+success.astype(np.int16)*8+(rng100(self.ids,self.tick,201,self.seed)%11-5),0,100).astype(np.int16)
        q_before=self.q[r,safe].copy(); skill_before=self.skill[r,safe].copy()
        self.utility+=np.where(leisure,rewards,0)
        self.experience[r[leisure],safe[leisure]]+=1
        if self.learn:
            # integer EWMA, minimum signed step if reward differs, no read of latent taste by selector.
            delta=rewards-q_before
            update=np.sign(delta)*((np.abs(delta)+3)//4)
            self.q[r[leisure],safe[leisure]] = q_before[leisure]+update[leisure]
        # Skill grows from physical success only; identical update for matched baseline policy.
        self.skill[r[success],safe[success]]=np.minimum(100,skill_before[success]+2)
        rest=admitted&(p==REST);meal=admitted&(p==MEAL);work=admitted&(p==WORK)
        self.hunger=np.clip(self.hunger+7-meal*65,0,100).astype(np.int16)
        self.fatigue=np.clip(self.fatigue+np.where(work,9,np.where(leisure,5,3))-rest*42,0,100).astype(np.int16)
        self.income+=work*100
        self.last=np.where(admitted,p,-1).astype(np.int8)
        # Full aggregate event chain, per actor, retaining no false detailed history.
        # Full receipts saved here for explicitly sampled actors only.
        outcome_code=(safe.astype(UINT)+1)+admitted.astype(UINT)*8+denied.astype(UINT)*16+success.astype(UINT)*32+active.astype(UINT)*64
        self.digest=hash_rng(self.digest ^ self.ids ^ (outcome_code*UINT(811)),self.tick,211,self.seed)
        for actor in trace_ids:
            if not 1<=actor<=self.n: continue
            i=actor-1; a=int(p[i]); action=ACTIONS[a] if a>=0 else None; cmd=self.pending.get(i)
            if cmd is None and active[i]:
                cmd={"command_id":f"{WORLD}/{BRANCH}/{self.tick}/{actor}/{int(self.lease[i])}","actor":actor,"epoch":int(self.lease[i]),"action":a,"controller":0,"tick":self.tick}
            outcome=dict(actor=actor,tick=self.tick,action=action,world=WORLD,branch=BRANCH,
                         epistemic_known=[ACTIONS[j] for j in np.flatnonzero(self.knowledge[i])], controller=int(self.controller[i]), epoch=int(self.lease[i]),
                         state="completed" if admitted[i] else ("cancelled" if denied[i] else "idle"),
                         actual_start=self.tick if admitted[i] else None,actual_end=self.tick+1 if admitted[i] else None,
                         success=bool(success[i]) if leisure[i] else None, reward=int(rewards[i]) if leisure[i] else None,
                         preference_before=int(q_before[i]) if leisure[i] else None,preference_after=int(self.q[i,safe[i]]) if leisure[i] else None,
                         skill_before=int(skill_before[i]) if leisure[i] else None,skill_after=int(self.skill[i,safe[i]]) if leisure[i] else None)
            outcome["command"]=cmd;outcome["receipt"]=None if not admitted[i] else {"command_id":cmd["command_id"],"command_payload_sha256":digest_json(cmd),"event_sequence":self.tick*self.n+actor,"outcome":"completed"}
            self.trace.append(outcome)
        self.pending.clear();self.tick+=1
    def run(self,hours,trace_ids=(1,2,3)):
        if hours<0: raise ValueError("hours")
        for _ in range(hours): self.step(trace_ids)
    def fingerprint(self):
        h=hashlib.sha256()
        h.update(json.dumps([SCHEMA,WORLD,BRANCH,self.n,self.seed,self.tick,self.learn,self.pending],sort_keys=True).encode())
        for a in STATE_ARRAYS:
            v=getattr(self,a)
            h.update(a.encode());h.update(str(v.dtype).encode());h.update(v.tobytes())
        return h.hexdigest()
    def save(self,path):
        # Snapshot integrity protects against corruption, not an untrusted author's authenticity.
        meta=dict(schema=SCHEMA,world=WORLD,branch=BRANCH,n=self.n,seed=self.seed,tick=self.tick,learn=self.learn,pending=self.pending,trace=self.trace,fingerprint=self.fingerprint(),trace_sha256=digest_json(self.trace))
        with open(path,'wb') as f:
            np.savez_compressed(f,meta=np.asarray(json.dumps(meta,sort_keys=True)),**{a:getattr(self,a) for a in STATE_ARRAYS})
    @classmethod
    def load(cls,path):
        with np.load(path,allow_pickle=False) as f:
            meta=json.loads(str(f["meta"]))
            if (meta["schema"],meta["world"],meta["branch"])!=(SCHEMA,WORLD,BRANCH):raise ValueError("snapshot schema/world/branch")
            obj=cls(meta["n"],meta["seed"],meta["learn"]);obj.tick=meta["tick"];obj.pending={int(k):v for k,v in meta["pending"].items()};obj.trace=meta["trace"]
            for a in STATE_ARRAYS:
                v=f[a];expected=getattr(obj,a)
                if v.shape!=expected.shape or v.dtype!=expected.dtype: raise ValueError("snapshot array shape/dtype")
                setattr(obj,a,v.copy())
            if obj.fingerprint()!=meta["fingerprint"] or digest_json(obj.trace)!=meta["trace_sha256"]:raise ValueError("snapshot content hash")
            if len(np.unique(obj.ids))!=obj.n or not np.array_equal(obj.ids,np.arange(1,obj.n+1,dtype=UINT)):raise ValueError("duplicate/invalid actor")
            if any(x not in range(obj.n) or q["actor"]!=x+1 for x,q in obj.pending.items()):raise ValueError("pending actor")
        return obj
    def summary(self):
        leisure_count=int(self.count[:,LEISURE].sum())
        best=np.max(np.where(self.knowledge[:,LEISURE],self.taste[:,LEISURE],-10000),axis=1)
        return {"n":self.n,"tick":self.tick,"seed":self.seed,"learn":self.learn,"fingerprint":self.fingerprint(),
           "attempts":int(self.attempts.sum()),"completed":int(self.count.sum()),"denied":int(self.denied.sum()),
           "activity_counts":{a:int(self.count[:,i].sum()) for i,a in enumerate(ACTIONS)},
           "leisure_count":leisure_count,"leisure_mean_reward":float(self.utility.sum()/max(1,leisure_count)),
           "mean_skill":float(self.skill[:,LEISURE].mean()),"skill_max":int(self.skill[:,LEISURE].max()),
           "known_reading":int(self.knowledge[:,READ].sum()),"known_garden":int(self.knowledge[:,GARDEN].sum()),
           "mean_potential_best_known_reward_excluding_noise_skill":float(best.mean()),
           "income":int(self.income.sum()),"obs_count":int(self.observations.sum()),
           "persistent_array_bytes":sum(getattr(self,a).nbytes for a in STATE_ARRAYS),
           "trace_count":len(self.trace)}
def main():
    a=argparse.ArgumentParser();a.add_argument("--n",type=int,default=256);a.add_argument("--hours",type=int,default=24*28)
    a.add_argument("--seed",type=int,default=20270102);a.add_argument("--baseline",action="store_true")
    a.add_argument("--load");a.add_argument("--save");a.add_argument("--out",required=True);a.add_argument("--trace")
    p=a.parse_args();obj=Simulation.load(p.load) if p.load else Simulation(p.n,p.seed,not p.baseline)
    obj.run(p.hours);jwrite(p.out,obj.summary())
    if p.trace:jwrite(p.trace,obj.trace)
    if p.save:obj.save(p.save)
if __name__=="__main__": main()
