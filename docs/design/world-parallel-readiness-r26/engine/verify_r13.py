import csv,json,pathlib,hashlib,subprocess,shutil,sys,statistics,math
P=pathlib.Path(__file__).resolve().parent;I=P/'input';E=P/'evidence';T=E/'r13-audit';T.mkdir(exist_ok=True);B=P/'build/livs_w142_r13';A='A-alt78';Z='B-full-test-room'
checks=[]
def ck(n,x,d=None):checks.append({'name':n,'pass':bool(x),'detail':d})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tr(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def led(p):return list(csv.DictReader((p/'render-ledger.tsv').open(),delimiter='\t'))
def run(n,cmd,layout=A,state='-',validate=0,cadence=1,detail=1,camera=0,renderer=1,expected=0):
 out=T/n
 if out.exists():shutil.rmtree(out)
 c=T/(n+'.cmd');c.write_text(cmd)
 r=subprocess.run([str(B),'--r13',str(P/'w142-r13/FX01-original.glb'),str(I/(layout+'.glb')),str(I/(layout+'-fixture.tsv')),str(c),str(state),str(out),str(validate),str(cadence),str(detail),str(camera),str(renderer)],capture_output=True,text=True)
 (T/(n+'.log')).write_text(r.stdout+r.stderr)
 ck(n+' exit',r.returncode==expected,r.stderr.strip());return out
def oracle(p,field=None,value=None):return {(int(x['tick']),int(x['body'])):[float(x[c]) for c in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')] for x in csv.DictReader(p.open()) if x['phase']=='continuous' and (field is None and x.get('mode')=='0' or field is not None and x[field]==value)}
old=oracle(I/'R10-E3-pose.csv');refs={k:oracle(I/'R13-E3-native-pose.csv','duration',str(k)) for k in (120,260,270)}
raw=(I/(A+'-r13.txt')).read_text()
base=E/A;r=tr(base);l=led(base);end=r[-1]
cases={'A-alt78':270,'A-stationary':120,'hidden-moving':270,'hidden-stationary':120,'initial-260-no-scan':260}
for name in [*cases,'unknown-block',Z]:
 p=E/name;rows=tr(p);ll=led(p);f=rows[-1];new=refs.get(cases.get(name))
 ck(name+' one committed tick sequence',[x['tick'] for x in rows if x['action'] not in ('route-request','proxy-request')]==list(range(1,f['tick']+1)))
 ck(name+' old bodies direct Jolt pose exact',all(x['bodies'][i]['pose']==old[x['tick'],i] for x in rows for i in (0,1)))
 if new:
  ck(name+' dynamic bodies direct Jolt exact reference',all(x['bodies'][i]['pose']==new[x['tick'],i-2] for x in rows for i in (2,3)))
  ck(name+' ledger all actual body poses exact',all([float(x[f'body{i}_'+k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]==(old if i<2 else new)[int(x['tick']),i%2] for x in ll for i in range(4)))
 else:ck(name+' no-input diagnostic body stationary x/z',all(abs(x['bodies'][i]['pose'][2]-rows[0]['bodies'][i]['pose'][2])<.1 for x in rows for i in (2,3)))
 if name in (A,'A-stationary',Z,'initial-260-no-scan'):
  d=json.loads((p/'render-stats.json').read_text());ck(name+' actual live full/native RGB/depth exact',d['validation'] and not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 if name!=Z:
  los=json.loads((E/f'los-{name}.json').read_text());ck(name+' independent actual LOS no hidden leak',los['PASS']==len([x for x in rows if x['route']]) and los['FAIL']==0 and los['unknown_truth_leak_cells']==0)
  ck(name+' raw observation SHA exact',all(sha(p/'grids'/(x['route']['grid_hash']+'.bin'))==x['route']['grid_hash'] for x in rows if x['route']))
 route=[x for x in rows if x['route']]
 if route:ck(name+' route model chain exact',all(x['route']['model_after']==y['route']['model_before'] for x,y in zip(route,route[1:])) and route[-1]['route']['model_after']==sha(p/'route.bin'))
ck('actual proxy authority/velocity/stale no extra tick',[x['result'] for x in r[:4]]==['denied_authority','denied_velocity','accepted_control','denied_stale_tick'] and [x['tick'] for x in r[:4]]==[0,0,1,1])
ck('actual held input expiry270',[x['held_control'] for x in r if x['tick']>=1]==[([0,1000,270-x['tick']] if x['tick']<270 else [0,0,0]) for x in r if x['tick']>=1])
ck('wrong route authority/stale no tick',[x['result'] for x in r[7:9]]==['denied_authority','denied_stale_tick'] and r[7]['tick']==r[8]['tick']==4)
ck('one destination only',len([x for x in r if x['route']])==500 and {tuple(x['route']['target']) for x in r if x['route']}=={(7150,1400)})
ck('corrected actual dynamic arrival',end['arrival_tick']==288 and end['moved']==249 and end['blocked']==0 and end['waited']==251 and end['player_world_mm']==[27950,700,114850])
ck('autonomous no-route head scans',sum(x['result']=='waited_scan' for x in r)==35)
ck('failed first actual candidate retained',tr(E/'initial-260-no-scan')[-1]['arrival_tick']==-1 and tr(E/'initial-260-no-scan')[-1]['player']==[7750,950])
station=tr(E/'A-stationary')[-1];ck('stationary physical target obstruction no arrival',station['arrival_tick']==-1 and station['player']!=[7150,1400] and abs(station['bodies'][3]['pose'][2]-1400)<400)
# Independent physical goal occupancy truth only for audit, not provided to planner.
def goal_block(row):
 def local(p,h):
  x,y,z=[p[k]-h[k] for k in range(3)];qx,qy,qz,w=[-h[3],-h[4],-h[5],h[6]]
  t=[2*(qy*z-qz*y),2*(qz*x-qx*z),2*(qx*y-qy*x)]
  return (x+w*t[0]+qy*t[2]-qz*t[1],y+w*t[1]+qz*t[0]-qx*t[2],z+w*t[2]+qx*t[1]-qy*t[0])
 cap=local((7150,700,1400),row['bodies'][2]['pose']);box=local((7150,700,1400),row['bodies'][3]['pose'])
 return cap[0]**2+max(0,abs(cap[1])-550)**2+cap[2]**2<=(175.1+150)**2 or sum(max(0,abs(v)-h)**2 for v,h in zip(box,(250,400,250)))<=175.1**2
trans=[];last=None
for x in r:
 truth=goal_block(x)
 if truth!=last:trans.append([x['tick'],truth]);last=truth
ck('actual physical obstruction traversed target then left',trans[0][1]==False and any(x[1] for x in trans) and trans[-1][1]==False,trans)
meta=json.load(open(base/'grids/meta.json'));idx=(1400-meta['origin_z'])//50*meta['width']+(7150-meta['origin_x'])//50
obs=[];last=None
for x in r:
 if x['route']:
  v=(base/'grids'/(x['route']['grid_hash']+'.bin')).read_bytes()[idx]
  if v!=last:obs.append([x['tick'],v]);last=v
ck('actual goal raw memory evidence unknown→blocked→clear',[5,2] in obs and [231,1] in obs and [266,0] in obs and end['arrival_tick']>266,obs)
a,b=tr(E/'hidden-moving'),tr(E/'hidden-stationary')
ck('hidden matched physical divergence actually exists',a[-1]['bodies'][3]['pose']!=b[-1]['bodies'][3]['pose'])
ck('hidden matched all raw observations/model feedback exact',[x['route'] for x in a if x['route']]==[x['route'] for x in b if x['route']] and sha(E/'hidden-moving'/'route.bin')==sha(E/'hidden-stationary'/'route.bin'))
x=tr(E/'unknown-block');blocked=[y for y in x if y['route'] and not y['route']['committed']]
ck('honest unknown edge actual physical block',len(blocked)==1 and blocked[0]['player']==[500,200] and blocked[0]['hits']==['object:w141-fx01-A'] and blocked[0]['route']['progress_mm']==0)
m=json.load(open(E/'unknown-block/grids/meta.json'));ix=(150-m['origin_z'])//50*m['width']+(500-m['origin_x'])//50
ck('blocked edge was actually unknown before physical execution',len(blocked)==1 and (E/'unknown-block/grids'/(blocked[0]['route']['grid_hash']+'.bin')).read_bytes()[ix]==2)
ck('actual failure feedback prevents repeated physical contact',x[-1]['blocked']==1 and x[-1]['moved']==0 and x[-1]['waited']==11 and json.load(open(E/'unknown-block/route-stats.json'))['temporal'][5]==1)
profiles=['perf-auto-fixed','perf-full-fixed','perf-auto-switch','perf-full-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous','validate-continuous-two','validate-style','validate-low-switch']
metrics={}
for name in profiles:
 p=E/name
 for fn in ('state.txt','physics10.bin','physics13.bin','route.bin','trace.jsonl','render-ledger.tsv','registry.tsv'):
  # R13 preserves historical output basename physics12.bin; content is R13 API checkpoint.
  if fn=='physics13.bin':fn='physics12.bin'
  ck(name+' same canonical '+fn,sha(p/fn)==sha(base/fn))
 d=json.loads((p/'render-stats.json').read_text());rr=list(csv.DictReader((p/'timing.csv').open()))
 ck(name+' timing actual committed tick rows',[int(x['tick']) for x in rr]==list(range(1,515)))
 ck(name+' frame cadence',d['frames']==1+514*d['cadence'])
 if d['validation']:ck(name+' same-style independent RGB/depth exact',not any(d[k] for k in ('color_diff','depth_diff','native_diff')))
 wall=[float(x['total_wall_ms']) for x in rr];render=[float(x['render_wall_ms']) for x in rr]
 metrics[name]={'wall_mean_ms':statistics.mean(wall),'wall_p95_ms':sorted(wall)[int(.95*(len(wall)-1))],'render_mean_ms':statistics.mean(render),'miss_8_33ms':sum(x>8.333 for x in wall),'router':{k:d[k] for k in ('router_candidate','router_full','router_transitions','key_changes','recoveries')}}
for cam in ('fixed','switch','continuous'):
 ck(cam+' candidate/full exact endpoints',sha(E/f'perf-auto-{cam}'/'render-first.ppm')==sha(E/f'perf-full-{cam}'/'render-first.ppm') and sha(E/f'perf-auto-{cam}'/'render-last.ppm')==sha(E/f'perf-full-{cam}'/'render-last.ppm'))
(E/'timing-summary.json').write_text(json.dumps(metrics,indent=2)+'\n')
# Reopen while physical control active; during actual observed blocked goal; near goal arrival.
lines=raw.splitlines()
for cut in (11,240,288):
 count=cut-4;left='\n'.join(lines[:9]+[lines[9].replace(' 4 500 ',' 4 '+str(count)+' ')])+'\n';right='\n'.join([lines[9].replace(' 4 500 ',' '+str(cut)+' '+str(500-count)+' ')]+lines[10:])+'\n'
 p=run('cut'+str(cut)+'-first',left);q=run('cut'+str(cut)+'-resume',right,state=p/'state.txt')
 ck('cut'+str(cut)+' exact trace',tr(p)+tr(q)==r)
 ck('cut'+str(cut)+' exact ledger',led(p)+led(q)[1:]==l)
 for fn in ('state.txt','physics10.bin','physics12.bin','route.bin','render-last.ppm','geometry.json','registry.tsv'):
  ck('cut'+str(cut)+' exact '+fn,sha(q/fn)==sha(base/fn))
 ck('cut'+str(cut)+' image continuity',sha(p/'render-last.ppm')==sha(q/'render-first.ppm'))
run('cross-layout','wait 1\n',layout=Z,state=base/'state.txt',expected=1)
for fn in ('route.bin','physics12.bin','physics10.bin'):
 p=T/('tamper-'+fn);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 b=bytearray((p/fn).read_bytes());b[-1]^=1;(p/fn).write_bytes(b)
 state=(base/'state.txt').read_text().replace(sha(base/fn),sha(p/fn));(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-'+fn,'wait 1\n',state=p/'state.txt',expected=1)
for cmd,new in [('P 0 1000 270','P 0 1000 269'),('ROUTE 7150 1400','ROUTE 7100 1400')]:
 p=T/('tamper-history-'+cmd[0]);p.mkdir(exist_ok=True)
 for x in ('route.bin','physics12.bin','physics10.bin'):shutil.copyfile(base/x,p/x)
 state=(base/'state.txt').read_text().replace(cmd,new,1);(p/'state.txt').write_text(state);(p/'state.txt.sha256').write_text(sha(p/'state.txt')+'\n')
 run('reject-history-'+cmd[0],'wait 1\n',state=p/'state.txt',expected=1)
res={'scope':'R13 dynamic actual target obstacle, F07 memory and real blocked feedback, actual native CPU modes','PASS':sum(x['pass'] for x in checks),'FAIL':sum(not x['pass'] for x in checks),'checks':checks}
(E/'r13-results.json').write_text(json.dumps(res,indent=2)+'\n');print(res['PASS'],res['FAIL'])
for x in checks:
 if not x['pass']:print('FAIL',x)
sys.exit(bool(res['FAIL']))
