"""Independent process C ABI tests and synthetic reference fixture.
Native W142 movement/result evidence belongs to D; do not mislabel this fixture.
"""
from __future__ import annotations
import argparse,ctypes as c, hashlib,json,pathlib, subprocess,tempfile,time,sys
HERE=pathlib.Path(__file__).resolve().parent
U64=c.c_uint64;I=c.c_int;P=c.c_void_p;CHARP=c.c_char_p;SZ=c.c_size_t
def jwrite(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def sha(b):return hashlib.sha256(b).hexdigest()
class API:
 def __init__(self,lib):
  x=c.CDLL(str(lib));self.lib=x
  for n,args,rest in [
   ('livs_ai_create',[],P),('livs_ai_create_mode',[I],P),('livs_ai_destroy',[P],None),
   ('livs_ai_decide',[P,U64,I,I,I,I,I,c.POINTER(I)],I),
   ('livs_ai_feedback',[P,U64,I,I,I,I],I),('livs_ai_save',[P,P,SZ],SZ),('livs_ai_load',[P,P,SZ],I),
   ('livs_ai_identity',[P,CHARP,CHARP,CHARP,CHARP],I)]:
   f=getattr(x,n);f.argtypes=args;f.restype=rest;setattr(self,n[8:],f)
 def state(self,mode=1):return State(self,mode)
class State:
 def __init__(self,a,m):self.a=a;self.p=a.create_mode(m)
 def close(self):
  if self.p:self.a.destroy(self.p);self.p=None
 def __del__(self):self.close()
 def decide(self,t,x,z,tx,tz,mask=0):
  pair=(I*2)(77,77);rc=self.a.decide(self.p,t,x,z,tx,tz,mask,pair)
  return rc,tuple(pair)
 def feedback(self,t,d,commit,progress):return self.a.feedback(self.p,t,*d,commit,progress)
 def save(self):
  n=self.a.save(self.p,None,0);b=c.create_string_buffer(n);assert self.a.save(self.p,b,n)==n
  return b.raw
 def load(self,b):return self.a.load(self.p,c.create_string_buffer(b),len(b))
 def identity(self,actor=b'liv:w131-aya',world=b'r10-A-alt78',branch=b'candidate',lease=b'lease-r10-aya'):
  return self.a.identity(self.p,actor,world,branch,lease)

def synthetic(a,m,split=None):
 """One synthetic floor, cell obstruction hidden by limited observation mask.
 Next accepted step actually changes this fixture's coordinate; it is NOT W142.
 """
 s=a.state(m);x,z=0,0;tx,tz=150,0;rows=[];before=s.save()
 obstacles={(50,0)}
 for t in range(12):
  if split is not None and t==split:
   data=s.save();q=a.state(m);assert q.load(data)==0;s.close();s=q
  if (x,z)==(tx,tz):break
  rc,d=s.decide(t,x,z,tx,tz,0);assert rc==0
  nxt=x+d[0]*50,z+d[1]*50
  committed=int(nxt not in obstacles and d!=(0,0))
  prev=(x,z);before_dist=abs(tx-x)+abs(tz-z)
  if committed:x,z=nxt
  progress=before_dist-(abs(tx-x)+abs(tz-z))
  assert s.feedback(t,d,committed,progress)==0
  rows.append({'tick':t,'proposal':list(d),'before':prev,'after':[x,z],'committed':committed,'progress_mm':progress,'checkpoint_sha256':sha(s.save())})
 data=s.save();s.close()
 return {'mode':m,'start_sha256':sha(before),'end_sha256':sha(data),'target':[tx,tz],'final':[x,z],'reached':(x,z)==(tx,tz),'rows':rows}

def tests(a):
 ts=[]
 def check(n,ok,detail=None):ts.append({'test':n,'pass':bool(ok),'detail':detail})
 s=a.state();q=a.state()
 check('固定fixture identity',s.identity()==0)
 check('誤actor拒否',s.identity(actor=b'other')!=0)
 check('誤world拒否',s.identity(world=b'other')!=0)
 check('誤branch拒否',s.identity(branch=b'other')!=0)
 check('誤lease拒否',s.identity(lease=b'old')!=0)
 initial=s.save()
 rc,d=s.decide(0,0,0,150,0,16);check('不正観察mask無変更',rc!=0 and s.save()==initial)
 rc,d=s.decide(0,0,0,150,0);check('初回物理候補+X',rc==0 and d==(1,0))
 pending=s.save()
 rc2,d2=s.decide(0,0,0,150,0);check('同一候補再送無変更',rc2==0 and d2==d and s.save()==pending)
 check('候補tick違い拒否',s.decide(1,0,0,150,0)[0]!=0 and s.save()==pending)
 check('同tick異観察拒否',s.decide(0,1,0,150,0)[0]!=0 and s.save()==pending)
 check('未確定候補save/load',q.load(pending)==0 and q.save()==pending and q.decide(0,0,0,150,0)==(0,d))
 check('異方向feedback拒否',s.feedback(0,(0,1),0,0)!=0 and s.save()==pending)
 check('異tickfeedback拒否',s.feedback(1,d,0,0)!=0 and s.save()==pending)
 check('不正commit値拒否',s.feedback(0,d,2,0)!=0 and s.save()==pending)
 check('未移動+正進捗拒否',s.feedback(0,d,0,50)!=0 and s.save()==pending)
 check('歩幅以上進捗拒否',s.feedback(0,d,1,51)!=0 and s.save()==pending)
 check('実結果feedback受付',s.feedback(0,d,0,0)==0)
 after=s.save();check('結果学習保存変化',after!=pending)
 check('再送同一feedback無変更',s.feedback(0,d,0,0)==0 and s.save()==after)
 check('矛盾feedback無変更拒否',s.feedback(0,d,1,50)!=0 and s.save()==after)
 check('完了tick再提案拒否',s.decide(0,0,0,150,0)[0]!=0 and s.save()==after)
 check('pending復帰して同結果',q.feedback(0,d,0,0)==0 and q.save()==after)
 rc,d=s.decide(1,0,0,150,0);check('失敗結果で別候補選択',rc==0 and d!=(1,0),list(d))
 check('過去の同一結果再送で現候補を破壊しない',s.feedback(0,(1,0),0,0)==0 and s.decide(1,0,0,150,0)==(0,d))
 check('現候補の正結果更新',s.feedback(1,d,1,-50)==0)
 p=s.save();q2=a.state()
 check('確定後の状態load同一',q2.load(p)==0 and q2.save()==p)
 bad=bytearray(p);bad[-20]^=1
 check('状態改変拒否+既存状態保持',q2.load(bytes(bad))!=0 and q2.save()==p)
 check('短い保存拒否+既存状態保持',q2.load(p[:-1])!=0 and q2.save()==p)
 check('過去tick拒否',q2.decide(0,0,0,150,0)[0]!=0)
 for mask in [1,2,4,8,3,12,15]:
  s=a.state();rc,d=s.decide(0,0,0,150,120,mask)
  dirs=[(1,0),(-1,0),(0,1),(0,-1)]
  check('観察mask '+str(mask),rc==0 and (d==(0,0) if mask==15 else (d in dirs and not (mask&(1<<dirs.index(d))))))
 s=a.state();rc,d=s.decide(0,100,100,100,100)
 check('目標到着WAIT',rc==0 and d==(0,0) and s.feedback(0,d,1,0)==0)
 f=synthetic(a,0);l=synthetic(a,1)
 check('同一合成衝突床で凍結方策停止・学習候補別経路',not f['reached'] and l['reached'],{'frozen_ticks':len(f['rows']),'learn_ticks':len(l['rows'])})
 check('合成床の分割再開・行動履歴一致',synthetic(a,1,split=3)==l)
 return ts,f,l

def main():
 ap=argparse.ArgumentParser();ap.add_argument("--lib",type=pathlib.Path,default=HERE/'liblivs_ai.so');ap.add_argument('--out',type=pathlib.Path,default=HERE);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 api=API(a.lib);ts,f,l=tests(api)
 r={'scope':'native compiled C ABI plus synthetic reference floor only, W142 evidence tracked separately','pass':sum(t['pass'] for t in ts),'fail':sum(not t['pass'] for t in ts),'tests':ts}
 jwrite(a.out/'TEST-RESULTS.json',r);jwrite(a.out/'SYNTHETIC-COMPARISON.json',{'frozen':f,'learned':l})
 print(json.dumps({'pass':r['pass'],'fail':r['fail'],'failed':[t for t in ts if not t['pass']]},ensure_ascii=False))
 return int(r['fail']>0)
if __name__=='__main__':raise SystemExit(main())
