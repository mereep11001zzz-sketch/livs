"""Independent task lifecycle from observed grid, actual movement, and explicit configuration.
Separate from C++ serialization. No hidden geometry input.
"""
from verify_frontier_r14 import idx,bfs,plus,DIR
class TaskOracle:
 def __init__(self,config):
  ident,px,pz,fx,fz,allow,deadline,explore,wait=config
  self.id=ident;self.primary=(px,pz);self.fallback=(fx,fz);self.allow=bool(allow);self.deadline=deadline;self.max_e=explore;self.max_w=wait
  self.mode=1;self.reason=0;self.e=0;self.w=0;self.resumes=0;self.fstarted=False;self.farrived=False;self.completed=False
  self.rev=0;self.pause_tick=0;self.pause_mem=2;self.pause_reason=0;self.fe=0;self.fw=0
 def status(self):return [self.id,self.mode,self.reason,self.e,self.w,self.resumes,int(self.fstarted),int(self.farrived),int(self.completed),self.rev,self.deadline,self.pause_tick]
 def permission(self,revision,allow):
  assert revision>self.rev;self.rev=revision;self.allow=bool(allow)
 def pause(self,tick,mem,reason):
  self.mode=2;self.reason=reason;self.pause_reason=reason;self.pause_tick=tick;self.pause_mem=mem
 def complete(self):
  self.mode=4;self.reason=1;self.completed=True
 def finish_fallback(self):
  self.mode=2;self.reason=8;self.farrived=True
 def select(self,tick,pos,raw,mem,cell,w,d):
  p=idx(w,d,cell(self.primary))
  if self.mode==4:return self.primary
  if self.deadline and tick>=self.deadline:
   self.mode=5;self.reason=7;return self.primary
  if self.mode==5:return self.primary
  if self.mode==1 and pos==self.primary:self.complete()
  if self.mode==3 and pos==self.fallback:self.finish_fallback()
  if self.mode in (2,3) and self.resumes==0 and tick>self.pause_tick and self.pause_mem!=0 and raw[p]==0:
   self.mode=1;self.reason=0;self.resumes+=1;self.e=0;self.w=0
   if pos==self.primary:self.complete()
  if self.mode==3 and not self.allow:self.mode=2;self.reason=9
  if self.mode==2 and self.allow and not self.fstarted and self.fallback!=self.primary:
   self.mode=3;self.fstarted=True;self.fe=0;self.fw=0;self.reason=self.pause_reason
   if pos==self.fallback:self.finish_fallback()
  return self.fallback if self.mode==3 else self.primary
 @staticmethod
 def kind(w,d,mem,pos,goal,failed):
  if pos==goal:return 'arrived'
  if mem[idx(w,d,goal)]==1:return 'blocked'
  v=bfs(w,d,mem,pos,failed)
  if goal in v:return 'known'
  # At least one reachable known frontier with an unobserved neighboring cell.
  for p in v:
   for dr in DIR:
    z=plus(p,dr);i=idx(w,d,z)
    if i>=0 and mem[i]==2 and (p,z) not in failed:return 'frontier'
  return 'no_route'
 @staticmethod
 def blocked_reason(raw,mem,goal):
  if raw[goal]==1:return 2
  if raw[goal]==2 and mem[goal]==1:return 3
  return 4
 def before(self,tick,pos,raw,mem,failed,cell,w,d):
  goal=self.select(tick,pos,raw,mem,cell,w,d)
  kind='paused'
  if self.mode in (1,3):
   kind=self.kind(w,d,mem,cell(pos),cell(goal),failed)
   if kind=='frontier' and ((self.mode==1 and self.e>=self.max_e) or (self.mode==3 and self.fe>=self.max_e)):
    if self.mode==1:
     self.pause(tick,mem[idx(w,d,cell(self.primary))],5)
     goal=self.select(tick,pos,raw,mem,cell,w,d)
     kind=self.kind(w,d,mem,cell(pos),cell(goal),failed) if self.mode==3 else 'paused'
    else:
     self.mode=2;self.reason=10;goal=self.primary;kind='paused'
  return goal,kind
 def proposal(self,dir,goal,pos,raw,mem,cell,w,d):
  if self.mode==1:self.reason=self.blocked_reason(raw,mem,idx(w,d,cell(goal))) if dir==(0,0) and pos!=goal else 0
 def feedback(self,tick,pos,new,dir,commit,progress,goal,kind,raw,mem,cell,w,d):
  if self.mode not in (1,3):return
  primary=self.mode==1
  if dir!=(0,0) and commit:
   if primary:self.w=0;self.e+=int(kind=='frontier')
   else:self.fw=0;self.fe+=int(kind=='frontier')
   if new==goal and progress==50:
    if primary:self.complete()
    else:self.finish_fallback()
  elif pos!=goal:
   if primary:
    self.w+=1
    if self.w>=self.max_w:
     g=idx(w,d,cell(goal));r=self.blocked_reason(raw,mem,g)
     self.pause(tick,mem[g],6 if r==4 else r)
   else:
    self.fw+=1
    if self.fw>=self.max_w:self.mode=2;self.reason=10
