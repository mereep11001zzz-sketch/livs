"""Independent current-state authority replay and conservative physical energy/force audit."""
import argparse,pathlib,sys,math,json,hashlib,collections
H=pathlib.Path(__file__).resolve().parent
OLD=H.parent.parent/'parallel-r24/cpu-ai'
sys.path.insert(0,str(OLD))
from plan_oracle import independently_choose,route_observed,rnd,ray_float
# module name shadowing is avoided by explicit file load
import importlib.util
sp=importlib.util.spec_from_file_location('audit_r24',OLD/'audit_native.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
from verify_safety import Safety
def sha(b):return hashlib.sha256(b).hexdigest()
def expand(path):
 out=[]
 for l in path.read_text().splitlines():
  a=l.split()
  if not a or a[0][0]=='#':continue
  if a[0]=='approach':out.extend([['L'] for _ in range(int(a[1]))])
  elif a[0] in ('support','carry','protect'):out.extend([[{'support':'F','carry':'M','protect':'H'}[a[0]],a[1]] for _ in range(int(a[2]))])
  else:out.append(a)
 return out
def audit(d,command,stage="final"):
 legacy=stage=="initial";second=stage=="second"
 cfg,start,points,rect_mm=old.fixture(d/'fixture.txt');length,halfwidth,com,weight,ml,mr,el,er,kl,kr=cfg;mass=[ml/1000,mr/1000];extra=[el/1000,er/1000];rects=[[v/1000 for v in r] for r in rect_mm]
 api=Safety(H/('liblivs_safety_r25_initial.so' if legacy else 'liblivs_safety_r25_pre_protect_fail.so' if second else 'liblivs_safety_r25.so'));s=api.state()
 rows=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines()];commands=expand(command);assert len(rows)==len(commands)
 checks=0;failed=[];sessions={};last=None;t=0;mode_count=collections.Counter();maxres=0.;maxdown=0.;maximpact=0.;maxwork=0.;maxbrake=0.;maxbeam=0.;maxground=0.;maxvert=0.;maxpitch=0.;routechecks=0;gridcells=0;protection_work=0.;stops=[];outcomes=[];releases=[];unsafe_idle=[]
 p=[0.]*108;p[1]=.72;p[15]=weight/1000*.72;p[34]=com/1000;p[35]=.72;p[36:38]=[0.,length/1000];p[40:43]=[length/1000,halfwidth/1000,weight/1000];p[63]=1
 for a,j in [(0,16),(1,25)]:
  x,z=[v/1000 for v in start[2*a:2*a+2]];p[j:j+5]=[x,z,x,.85,z];p[j+7]=math.hypot(x-(length/1000 if a else 0),z);p[j+8]=.2;k=53 if a else 43;p[k+2]=mass[a]*9.81;p[k+9]=z
 def ck(n,v,detail=None):
  nonlocal checks
  checks+=1
  if not v:failed.append({'tick':t,'check':n,'detail':detail})
 def actor(a):return (a,id*10+a,id)
 for r,raw in zip(rows,commands):
  n=raw[0];rp=r['actual_state'];h=sessions[last] if last else None
  if n=='auth':
   if r['action']=='request':ck('external authority rejected without tick',not r['advanced'] and r['tick']==t)
   else:n=raw[5];raw=raw[5:]
  if n!='auth':ck('command alignment',n==r['action'])
  if n=='S':
   id,b,c1,c2,deadline,gx,gz=map(int,raw[1:]);last=id
   assert s.call('configure',203,id,b,*actor(1),*actor(2),120,60000,150000)==0
   h={'b':b,'caps':[c1,c2],'goal':[gx,gz],'rev':0,'route':2,'target':[0,0],'consent':[0,0],'plan':None,'lowered':False,'mode':0,'stoprev':0,'moves':0,'brakes':0,'lowers':0,'settles':0,'fails':0,'resumes':0,'last_obs':0,'retired':False,'count':0,'moving':0,'fresh':0,'streak':0,'max':0,'x':rnd(p[64]*1000),'z':rnd(p[65]*1000),'last_carry':0}
   for v in sessions.values():v['retired']=True
   sessions[id]=h
  elif h:
   id=last;b=h['b']
   if n=='K' and r['rc']==0:
    a,yes=map(int,raw[1:]);h['consent'][a-1]=yes
   if n=='G':
    plan=independently_choose(com,weight,length,halfwidth,points,h['caps'],rect_mm,p);native=json.loads((d/f'plan-{id}.json').read_text());ck('independent local LOS and observed BFS equilibrium',plan==native);h['plan']=plan;gridcells+=plan['grid']['width']*plan['grid']['depth']*2
   if n=='P':
    rev,tx,tz=map(int,raw[1:]);ob=route_observed(length,halfwidth,rect_mm,p,tx,tz);routechecks+=1;ck('actual bounded current route observation',ob==r['observed_route'])
    if r['rc']==0:
     h.update(rev=rev,route=ob,target=[tx,tz],fresh=0,streak=0)
     if ob==0:h['lowered']=False
   if n=='R' and r['rc']==0:releases.append([t,id,r['actor']]);h['consent'][r['actor']-1]=0
   if n=='D' and r['rc']==0:ck('actual contribution requires fresh movement & settle',h['fresh']>0 and h['streak']>=30)
   if n=='C' and r['rc']==0:outcomes.append([t,id,r['receipt'],rp[64:66]]);ck('actual outcome requires fresh movement & settle',h['fresh']>0 and h['streak']>=30)
  if r['advanced']:
   ck('exact one physical tick',r['tick']==t+1 and rp[0]==t+1 and r['clock'][2]==5832819600+24*(t+1));cmd=r['cmd'];mode=r['mode'];mode_count[mode]+=1
   ck('requested/physical mode consistent',cmd[16]==mode==rp[92]);ck('physical state dimensions and finite',len(rp)==108 and all(math.isfinite(x) for x in rp))
   if h and h['plan'] and h['plan']['rc']==0:
    # Current observation independently measured, no use of post-step state.
    pr=h['plan'];contacts=[int(old.contact(p,points[pr['choice'][a]],a,rects)) for a in (0,1)]
    gr=[int(p[k+2]>0 and p[k+3]<.01 and p[k]>-.06 and abs(p[k+5])<.12) for k in (43,53)]
    tr=[int(p[5+a]>0 and abs(p[k+4]-p[5+a])<1e-8) for a,k in enumerate((43,53))]
    pred=int(all(pr['reaction_mN'][a]<=h['caps'][a] and pr['reaction_mN'][a]<=[el,er][a] for a in (0,1)))
    sup=int(abs(sum(p[5:9])-p[42])<1 and ((p[5]>0 and p[6]>0 and ((legacy) or (p[7]+p[8]<.1 and p[1]>.80))) or n=='H' or h['lowered']))
    if not legacy and not second:
     total=sum(p[5:9]);sup=int(.8*p[42]<=total<=1.2*p[42] and abs(p[3])<=.12 and all(gr)) if n=='H' or h['lowered'] else int(abs(total-p[42])<1 and p[5]>0 and p[6]>0 and p[7]+p[8]<.1 and p[1]>.80)
    if legacy:
     # Initial failed source predicate is explicit in archived header; this is compared against actual.
     sup=int(abs(sum(p[5:9])-p[42])<1 and ((p[5]>0 and p[6]>0) or n=='H' or h['lowered']))
    st=int(p[101]==1)
    if h['rev'] and h['route']==0:
     ob=route_observed(length,halfwidth,rect_mm,p,*h['target']);routechecks+=1
     if ob!=0:
      ck('observed route invalidation increments revision',r['requested_revision']==h['rev']+1 and r['observed_route']==ob)
      if r['requested_revision']:h.update(rev=h['rev']+1,route=ob,fresh=0,streak=0)
    ck('independent predictive and actual pre-load evidence',pred==r['predicted_feasible'] and sup==r['supported'],{'pred':pred,'support':sup,'actual':r['supported']})
    ob=s.call('observe',t,203,id,b,h['rev'],h['route'],*h['consent'],*contacts,*gr,*tr,pred,sup,st)
    ck('actual observation ABI replay',ob==r['safety_observe'],[ob,r['safety_observe']])
    ready=all(h['consent']) and all(contacts) and all(gr) and all(tr) and pred==sup==1
    if not ob:
     md=h['mode'];orev=h['rev'];route=h['route']
     if md==0:
      if legacy and ready and route==0 and orev:md=1
      elif sup and (route!=0 or not ready):md=2;h['stoprev']=orev
     elif md==1 and (route!=0 or not ready):md=2;h['stoprev']=max(h['stoprev'],orev)
     elif md in (2,3):
      if route!=0:h['stoprev']=max(h['stoprev'],orev)
      if md==3 and h['lowers'] and st and (legacy or second or h.get('last_safety_mode')==3):md=4;h['settles']+=1
     elif legacy and md==4 and orev>h['stoprev'] and route==0 and ready:md=1;h['resumes']+=1
     h['mode']=md;h['last_obs']=t
    camove=h['mode'] in ((1,) if legacy else (0,1)) or (not legacy and h['mode']==4 and h['rev']>h['stoprev'])
    camove=camove and h['route']==0 and h['rev']>0 and ready
    calift=all(h['consent']) and all(contacts) and all(gr) and pred==1 and (h['mode'] in (0,1) or h['mode']==4 and h['route']==0 and h['rev']>h['stoprev'])
    caprot=h['mode'] in (2,3) and all(h['consent']) and all(contacts) and all(gr) and all(tr) and sup==1
    canlower=h['mode'] in (2,3) and all(h['consent']) and all(contacts) and all(gr) and sup==1 and (all(tr) or not (legacy or second))
    if n in ('F','M','H'):
     ck('actual current hand evidence',r['pre_contact']==contacts)
     for a in (1,2):
      mv=s.call('can_move',t,203,id,b,h['rev'],*actor(a));lf=s.call('can_lift',t,203,id,b,*actor(a))
      ck('both independently gated lift/transport + native C call',mv==r['safety_rc'][a-1] and lf==r['lift_rc'][a-1] and (mv==0)==camove and (lf==0)==calift)
      if r['protect_rc'][a-1]!=-1:
       requested=2 if math.hypot(*p[66:68])>.002 else 3
       prc=s.call('can_protect',t,203,id,b,*actor(a),requested,40000 if a==2 else 20000,100 if requested==3 else 0)
       ck('separate exact actor protective authorization',prc==r['protect_rc'][a-1] and (prc==0)==(caprot if requested==2 else canlower))
    if mode==1:ck('active current authority before actual step',camove and n=='M' and all(x==0 for x in r['grasp_rc']+r['sync_rc']+r['move_rc']+r['safety_rc']) and p[106]==1 and p[93]>=0)
    if mode in (2,3):ck('protective distinct current authority',(caprot if mode==2 else canlower) and n=='H' and r['protect_rc']==[0,0] and r['sync_rc']==r['grasp_rc']==[0,0] and cmd[5]>0 and cmd[11]>0)
    work=rnd((rp[96]+rp[97])*1e6);brake=rnd(max(math.hypot(*rp[68:70]),math.hypot(*rp[70:72]))*1000);down=rnd(rp[102]*1000);impact=rnd(.5*(rp[42]/9.81)*rp[102]**2*1e6) if rp[7]+rp[8]>0 else 0
    sweep=int(rp[86]==0 and rp[21]==0 and rp[30]==0);lower=int(rp[101]==1)
    ck('actual work-force-descent-impact-proxy independent units',[work,brake,down,impact,sweep,lower]==[r['work_uJ'],r['brake_mN'],r['down_mm_s'],r['impact_proxy_uJ'],int(r['swept_clear']),int(r['lowered'])])
    if ob==0:
     if mode==0 and h['mode'] in (2,3) and (down>120 or impact>150000 or sweep!=1):
      unsafe_idle.append({'tick':t+1,'down_mm_s':down,'impact_proxy_uJ':impact,'sweep':sweep,'prior_mode':h['mode']})
     scr=s.call('sample',t,203,id,b,h['rev'],mode,work,brake,down,impact,sweep,lower)
     ck('same-tick measured safety sample ABI replay',scr==r['safety_sample'],[scr,r['safety_sample']])
     h['last_safety_mode']=mode
     if scr==-5:h['fails']+=1;h['mode']=2 if mode==1 else 5
     if scr==0 and mode==1:
      h['moves']+=1
      if h['mode']==4:h['resumes']+=1
      h['mode']=1
     if scr==0 and mode==2:h['brakes']+=1
     if scr==0 and mode==3:
      h['lowers']+=1;h['mode']=4 if lower else 3;h['settles']+=lower
     if n=='H' and lower and ((mode==3 and not scr) or h['mode']==4):h['lowered']=True
     if n=='H' and mode in (2,3):
      ck('actual protective actor work nonpositive and constrained',rp[96]<=1e-8 and rp[97]<=1e-8 and rp[93]==0 and (mode==3 or rp[104]>0) and work<=0 and brake<=60000 and down<=120 and impact<=150000)
      maxdown=max(maxdown,rp[102]);maximpact=max(maximpact,impact);maxwork=max(maxwork,rp[96]+rp[97]);maxbrake=max(maxbrake,brake);protection_work+=rp[96]+rp[97]
    # R24 integer carry ledger independently updated from actual qualification, excluding all protective credit.
    if n in ('F','M','H') and r['sample_rc']==0:
     qx,qz=rnd(rp[64]*1000),rnd(rp[65]*1000);moved=(qx,qz)!=(h['x'],h['z']);force=[rnd(rp[5+a]*1000) for a in (0,1)]
     geo=r['geometry_ok'];stable=r['stable'];ground=r['grounded'];transfer=r['transfer'];eligible=(mode==1 and (rp[93]>0 if second else rp[93]==1)) if not legacy else (mode==1 or (n!='H' and mode==0))
     qual=h['route']==0 and eligible and pred and r['safety_sample']==0 and rp[13]==rp[14]==1 and all(0<force[a]<=h['caps'][a] for a in (0,1)) and weight-100<=sum(force)<=weight+100 and rnd(rp[7]*1000+rp[8]*1000)==0 and geo and stable and all(ground) and all(transfer) and sweep
     if qual:h['count']+=1;h['moving']+=moved;h['fresh']+=moved
     elif moved:h['fresh']=0
     if h['last_carry'] and t+1!=h['last_carry']+1:h['streak']=0
     gx,gz=h['goal'];stx,stz=r['sessions'][-1]['pose'][:2];at=(qx-gx)**2+(qz-gz)**2<=400 and (qx-stx)**2+(qz-stz)**2>400
     h['streak']=h['streak']+1 if qual and r['settled'] and at and h['fresh'] else 0;h['max']=max(h['max'],h['streak']);h['x']=qx;h['z']=qz;h['last_carry']=t+1
    elif n in ('F','M','H') and r['sample_rc']<0:h['streak']=0
    st54=r['sessions'][-1]['group'];ck('independent active-only actual carry ledger',st54[10:14]==[h['count'],h['moving'],h['streak'],h['max']],[st54[10:14],[h['count'],h['moving'],h['streak'],h['max']]])
    if n=='H':ck('no protective carry credit',mode!=1 and rp[93]==0)
   # Physically independent impulse / energy balance from actual states, not expected force.
   if t>0:
    m=weight/1000/9.81;err=max(abs(m*(rp[66+j]-p[66+j])-(rp[68+j]+rp[70+j]+rp[76+j])/60) for j in (0,1));maxbeam=max(maxbeam,err);ck('beam horizontal force impulse ledger',err<1e-8,err)
    ev=abs(m*(rp[3]-p[3])-(sum(rp[5:9])-weight/1000)/60);maxvert=max(maxvert,ev);ck('beam vertical force impulse ledger',ev<1e-8,ev)
    ke=.5*m*sum(x*x for x in rp[66:68]);ke0=.5*m*sum(x*x for x in p[66:68]);res=abs(ke-ke0-sum(rp[96:99]));maxres=max(maxres,res);ck('actual horizontal kinetic energy/work ledger',res<1e-8 and abs(rp[107]-(rp[99]-rp[105]))<1e-10 and abs(rp[87]-ke)<1e-9, res)
    for a,k in enumerate((43,53)):
     mg=mass[a]*9.81;iv=abs(mass[a]*(rp[k+1]-p[k+1])-(rp[k+2]+rp[k+3]-mg-rp[k+4])/60);ip=abs(mass[a]*.20*(rp[k+6]-p[k+6])-(rp[k+7]+rp[k+8])/60);maxvert=max(maxvert,iv);maxpitch=max(maxpitch,ip)
     gh=max(abs(mass[a]*(rp[78+2*a+j]-p[78+2*a+j])-(rp[72+2*a+j]-rp[68+2*a+j])/60) for j in (0,1));maxground=max(maxground,gh)
     ck('actual body impulse and horizontal reaction',max(iv,ip,gh)<1e-8,[iv,ip,gh]);ck('actual body reaction equal opposite and capacity',abs(rp[k+4]-rp[5+a])<1e-8 and 0<=rp[k+2]<=mg+extra[a]+1e-7)
     ck('actual hand horizontal bound',math.hypot(*rp[68+2*a:70+2*a])<=min(cmd[14+a],.6*rp[5+a])+1e-7)
     j=16+9*a;ck('actual hand and feet swept obstacle clearance',not any(ray_float((p[j],p[j+1]),(rp[j],rp[j+1]),rr,.15) or ray_float((p[j+2],p[j+4]),(rp[j+2],rp[j+4]),rr,.035) for rr in rects))
   if mode==0:ck('no horizontal work or propulsive force in idle',not any(abs(rp[i])>1e-10 for i in (68,69,70,71,96,97)) and rp[93]==rp[104]==0)
   if mode in (2,3):ck('no positive motion permission in protective',rp[93]==0)
   p=rp;t+=1
  else:ck('nonphysical command does not advance',r['tick']==t)
  for sess in r['sessions']:
   sid=sess['session'];hh=sessions[sid];status=s.status(203,sid);ck('entire safety snapshot status exact native',status==sess['safety'])
   ck('independent mode counters current tick',status[5:12]==[hh['mode'],hh['stoprev'],hh['moves'],hh['brakes'],hh['lowers'],hh['settles'],hh['fails']] and status[13]==hh['resumes'],[status[5:14],hh['mode']])
 snap=s.save();raw=(d/'safety.bin').read_bytes();ck('entire safety checkpoint byte exact',snap==raw);ss=api.state();ck('safety reopen byte exact',ss.load(raw)==0 and ss.save()==raw)
 return {'checks':checks,'failures':failed,'ticks':t,'mode_ticks':dict(mode_count),'route_checks':routechecks,'observed_grid_cells':gridcells,'max_horizontal_energy_residual_J':maxres,'max_beam_horizontal_impulse_Ns':maxbeam,'max_ground_horizontal_impulse_Ns':maxground,'max_vertical_impulse_Ns':maxvert,'max_body_pitch_impulse_Nms':maxpitch,'max_protective_actual_down_m_s':maxdown,'max_protective_impact_proxy_uJ':maximpact,'max_protective_work_J':maxwork,'max_protective_force_mN':maxbrake,'total_protective_actor_work_J':protection_work,'outcomes':outcomes,'unsafe_protective_idle':unsafe_idle,'final_pose':[p[64],p[65],p[1]],'final_sessions':rows[-1]['sessions'],'safety_sha256':sha(raw),'trace_sha256':sha((d/'trace.jsonl').read_bytes())}
def main():
 a=argparse.ArgumentParser();a.add_argument('--directory',type=pathlib.Path,required=True);a.add_argument('--command',type=pathlib.Path,required=True);a.add_argument('--out',type=pathlib.Path,required=True);a.add_argument('--stage',choices=['initial','second','final'],default='final');o=a.parse_args();x=audit(o.directory,o.command,o.stage);o.out.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n');print(o.directory.name,x['checks'],len(x['failures']),x['failures'][:3]);return bool(x['failures'])
if __name__=='__main__':raise SystemExit(main())
