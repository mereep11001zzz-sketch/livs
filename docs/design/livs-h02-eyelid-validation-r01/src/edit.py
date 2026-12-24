"""D03–10 fixture: relative bilateral edits, rejected composites, transient states, replay."""
from pathlib import Path
import sys,json,hashlib,time,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *
from motion import *
from finish import attr_skin,optical

def token(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest()

def generation(person,cfg,n=FINE):
    v,ids,eyes=pair(person,cfg,n)
    out={'mesh':digest(v),'skin':digest(attr_skin(v,ids,eyes)),'outer':digest(far_fields(v,ids))}
    for ix,(side,e) in zip(ids,eyes.items()):
        g=v[ix]
        out[side]=digest(g)
        out[side+'-support']=token({key:digest(obj[0]) for key,obj in layers(e,g).items()})
        out[side+'-lash']=digest(lashes(e,g)[0])
        out[side+'-iris']=digest(optical(e)[-1])
    return out

class Session:
    def __init__(self,person):
        self.person=person
        self.generation=token([person,STUDY,SCULPT,FINE,QUICK])
        self.real=expand('base')
        self.shown=generation(person,self.real)
        self.history=[]
        self.redo=[]
        self.sequence=0
        self.stage=None
        self.cache={}
    def ticket(self,cfg,n):
        self.sequence+=1
        key=token((self.generation,self.real,cfg,n))
        if key not in self.cache:
            self.cache[key]=generation(self.person,cfg,n)
        return (self.sequence,cfg,key,n,self.cache[key])
    def accept(self,ticket):
        rev,cfg,key,n,out=ticket
        if rev!=self.sequence or token((self.generation,self.real,cfg,n))!=key:
            return False
        self.stage=ticket
        self.shown=out
        return True
    def cancel(self):
        self.sequence+=1
        self.stage=None
        self.shown=generation(self.person,self.real)
    def apply(self):
        if self.stage is None or self.stage[3]!=FINE:
            raise ValueError('high-resolution preview required for this test')
        cfg=self.stage[1]
        regenerated=generation(self.person,cfg)
        assert regenerated==self.shown
        self.history.append(self.real)
        self.real=cfg
        self.redo=[]
        self.cancel()
    def swap(self,reverse=False):
        old,new=(self.redo,self.history) if reverse else (self.history,self.redo)
        new.append(self.real)
        self.real=old.pop()
        self.cancel()
    def save(self,path):
        val=dict(person=self.person,version=self.generation,current=self.real,history=self.history,redo=self.redo,
                 basis=STUDY[self.person],local_frame={'R':[-1,0,0],'L':[1,0,0],'front':[0,-1,0],'up':[0,0,1]})
        tmp=path.with_suffix('.tmp')
        writejson(tmp,dict(payload=val,hash=token(val)))
        os.replace(tmp,path)
    @classmethod
    def load(cls,path):
        obj=json.loads(path.read_text())
        val=obj['payload']
        if token(val)!=obj['hash']:
            raise ValueError('snapshot mismatch')
        s=cls(val['person'])
        if s.generation!=val['version']:
            raise ValueError('wrong generation')
        s.history,s.real,s.redo=val['history'],val['current'],val['redo']
        s.cancel()
        return s

def run(folder):
    folder.mkdir(parents=True,exist_ok=True)
    proof=[]
    timings=[]
    records={}
    def record(item,test,ok,note=''):
        proof.append(dict(subject=item,test=test,ok=int(bool(ok)),observed=note))
        if not ok:
            raise AssertionError(test)
    for p in SUBJECTS:
        s=Session(p)
        base=s.shown.copy()
        final=expand('mix')
        expected=generation(p,final)
        record(p,'mix differs but keeps outer scalp crop',base['mesh']!=expected['mesh'] and base['outer']==expected['outer'])
        direct=STUDY['recipes']['mix']
        for label,order in [('direct',list(direct)),('reverse',list(reversed(direct)))]:
            cfg={}
            for axis in order:
                cfg[axis]=direct[axis]
                preview=s.ticket(expand(cfg),QUICK)
                assert s.accept(preview)
            assert s.accept(s.ticket(expand(cfg),FINE))
            record(p,label+' matches',s.shown==expected and s.real==expand('base'),s.shown['mesh'])
            s.cancel()
        preset=expand('fan')
        s.accept(s.ticket(preset,FINE))
        for side in SIDES:
            for k in list(preset[side]):
                if k not in final[side]:
                    del preset[side][k]
            preset[side].update(final[side])
        delayed=s.ticket(preset,QUICK)
        newest=s.ticket(final,FINE)
        assert s.accept(newest)
        record(p,'preset then edit, stale result discarded',not s.accept(delayed) and s.shown==expected)
        s.cancel()
        record(p,'cancel and reject stale ticket',s.shown==base and not s.accept(newest))
        one=generation(p,expand('one'))
        record(p,'only anatomical L changes',all(one[k]==base[k] for k in ('R','R-support','R-lash','R-iris','outer')) and one['L']!=base['L'] and one['L-support']!=base['L-support'])
        s.accept(s.ticket(final,FINE))
        s.apply()
        record(p,'confirmed vs provisional',s.shown==expected)
        s.swap()
        record(p,'undo',s.shown==base)
        s.swap(True)
        record(p,'redo',s.shown==expected)
        path0=folder/(p+'-state.json')
        s.save(path0)
        loaded=Session.load(path0)
        record(p,'atomic file reload',loaded.real==s.real and loaded.shown==expected and loaded.history==s.history)
        test=pair(p,'mix',blink=.625)[0]
        record(p,'temporary blink has no effect on persisted state',digest(test)!=expected['mesh'] and Session.load(path0).shown==expected)
        s.accept(s.ticket(expand('narrow'),FINE))
        for axis,(label,lo,hi) in STUDY['controls'].items():
            for v in [lo-.01,hi+.01]:
                last=s.shown.copy()
                try:
                    s.ticket(expand({axis:v}),QUICK)
                except ValueError as err:
                    record(p,axis+(' below' if v<lo else ' above'),s.shown==last and s.real==final,str(err))
                else:
                    raise AssertionError(axis)
        # Probe an authored-layer migration to a non-corresponding chart, fail closed.
        original=SCULPT['chart']
        try:
            SCULPT['chart']='other.chart'
            generation(p,final)
        except ValueError as er:
            record(p,'no accidental control-point transfer',str(er)=='sculpt chart mismatch',str(er))
        else:
            raise AssertionError('accepted incompatible layer')
        finally:
            SCULPT['chart']=original
        # Test the relative offsets against per-side rest values in actual sections.
        out=[]
        for recipe in ('base',{'E15':.8}):
            vv,ii,ee=pair(p,recipe)
            out.append([float(vv[g[FOLD,FINE//4],2]-vv[g[0,FINE//4],2]) for g in ii])
        offset=np.diff(out,axis=1).ravel()
        record(p,'same relative increment retains pre-existing asymmetry',
               abs(offset[0])>.01 and abs(offset[1]-offset[0])<1e-5,json.dumps(out))
        for j in range(17):
            cfg=expand({'E15':-1.1+(1.35+1.1)*j/16,'E18':.23*j/16})
            elapsed=[]
            shapes=[]
            for n in (QUICK,FINE):
                t=time.perf_counter()
                points,ids,_=pair(p,cfg,n=n)
                elapsed.append(dec((time.perf_counter()-t)*1000))
                shapes.append(points[ids])
            quick,high=shapes
            step=dec(norm(quick-high[:,:,::2]).max())
            mid=dec(norm(high[:,0,1::2]-(quick[:,0]+np.roll(quick[:,0],-1,1))*.5).max())
            timings.append(dict(subject=p,tick=j,preview_ms=elapsed[0],high_ms=elapsed[1],shared_mm=step,outline_mm=mid))
        record(p,'17-step resolution path',max(r['outline_mm'] for r in timings)<=.4 and max(r['shared_mm'] for r in timings)<=.001)
        records[p]=dict(base=base,mix=expected,one=one)
    record('both','independent IDs remain distinct after same edit',
           all(records['M01'][key]['mesh']!=records['F01'][key]['mesh'] for key in records['M01']))
    # Existing legal single edits combine into an impossible right corner in F01 only.
    s=Session('F01')
    s.accept(s.ticket(expand('wide'),FINE))
    old=(s.shown,s.real)
    impossible={'E05':-.95,'E06':1.05}
    for cfg in ({'E05':-.95},{'E06':1.05},{'L':impossible}):
        generation('F01',expand(cfg))
    try:
        s.ticket(expand(impossible),FINE)
    except ValueError as exc:
        record('F01','reject whole bilateral edit, no clamping or unilateral commit',
            (s.shown,s.real)==old and str(exc).startswith('R '),str(exc))
    else:
        raise AssertionError('impossible suit accepted')
    alternate=expand({'E05':-.95,'E06':.20})
    generation('F01',alternate)
    record('F01','smaller edit computed, not applied',(s.shown,s.real)==old,json.dumps(alternate))
    writejson(folder/'signatures.json',records)
    writecsv(folder/'edits.csv',proof)
    writecsv(folder/'drag.csv',timings)
    print('EDIT',len(proof),'checks',sum(int(r['ok']) for r in proof),'met')

if __name__=='__main__':
    run(Path(sys.argv[sys.argv.index('--')+1]))
