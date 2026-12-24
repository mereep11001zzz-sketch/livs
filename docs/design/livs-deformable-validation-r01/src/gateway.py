"""Private, task-local stdio MCP. No paths or program text in a tool request."""
import json, subprocess, os, sys, time, hashlib, shutil
from pathlib import Path as P

HERE=P(__file__).resolve().parent
CASES=('pin','layers','hair','disk_soft','disk_firm','warp','weft','pin_off','layers_off','hair_calm','hair_free')
TOOLS={f'livs_r01_{x}':x for x in ('build','reopen','repeat','extract')}
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def tools():
    return [dict(name=k,description=f'{v} a fixed LIVS validation sample',inputSchema={
        'type':'object','required':['case'],'additionalProperties':False,
        'properties':{'case':{'type':'string','enum':list(CASES)}}}) for k,v in TOOLS.items()]
def invoke(op,args,base,allowed):
    if op not in allowed or not isinstance(args,dict) or set(args)!={'case'} or args['case'] not in CASES:
        raise ValueError('Only a fixed operation and specimen are allowed')
    case=args['case']
    stage=TOOLS[op]
    log=base/'logs'/f'{case}.{stage}.log'
    if log.exists():raise FileExistsError('New output folder required')
    (base/'logs').mkdir(exist_ok=True)
    start=time.monotonic()
    command=['blender','-b','--factory-startup','--disable-autoexec','-t','1',
             '--python-exit-code','1','-P',str(HERE/'author.py'),'--',stage,case,str(base)]
    with log.open('x') as f:
        result=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=300)
    if result.returncode!=0:
        raise RuntimeError(f'Blender exit {result.returncode}: {log.name}')
    q=json.loads((base/'raw'/f'{case}.{stage}.json').read_text())
    return dict(case=case,operation=stage,seconds=round(time.monotonic()-start,3),exit=0,
                frames=q['frames'],sha256=q['sha256'],baked=q['is_baked'],
                max_abs_m=q.get('max_abs_m'),match=q.get('byte_equal'))
def serve():
    folder=P(os.environ['LAB_OUTPUT']).resolve(strict=True)
    allowed=set(TOOLS)-{'livs_r01_extract'} if os.environ['LAB_MODE']=='fresh' else {'livs_r01_extract'}
    initialized=False
    for line in sys.stdin.buffer:
        req={}
        try:
            if len(line)>4096:raise ValueError()
            req=json.loads(line)
            if not isinstance(req,dict) or req.get('jsonrpc')!='2.0':raise ValueError()
            if 'id' not in req:continue
            method=req['method']
            if method=='initialize':
                res={'protocolVersion':'2025-06-18','capabilities':{'tools':{}},'serverInfo':{'name':'livs-r01-private','version':'1'}}
                initialized=True
            elif not initialized:raise ValueError()
            elif method=='tools/list':res={'tools':[tool for tool in tools() if tool['name'] in allowed]}
            elif method=='tools/call':
                try:
                    args=req['params']
                    v=invoke(args['name'],args['arguments'],folder,allowed)
                    res={'content':[{'type':'text','text':json.dumps(v)}],'isError':False}
                except (ValueError,RuntimeError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as error:
                    res={'content':[{'type':'text','text':str(error)}],'isError':True}
            else:raise ValueError()
            payload={'result':res}
        except (ValueError,KeyError,TypeError):
            payload={'error':{'code':-32600,'message':'Unsupported request'}}
        print(json.dumps({'jsonrpc':'2.0','id':req.get('id') if isinstance(req,dict) else None,**payload}),flush=True)

def batch(mode,folder,selected=CASES):
    if not selected or not set(selected)<=set(CASES):raise ValueError('Unknown case')
    if mode not in ('fresh','saved'):raise ValueError('Use fresh or saved')
    if folder.exists():raise FileExistsError('Choose a new empty path')
    folder.mkdir(parents=True)
    for sub in ('logs','evidence','raw','config','tmp','extensions','cache'):
        (folder/sub).mkdir()
    if mode=='saved':
        for kind in ('assets','contract'):
            (folder/kind).mkdir()
        for case in selected:
            for sub,ext in [('assets','blend'),('contract','json')]:
                p=HERE.parent/sub/(case+'.'+ext)
                shutil.copyfile(p,folder/sub/p.name)
    env=dict(os.environ,LAB_OUTPUT=str(folder),LAB_MODE=mode,TMPDIR=str(folder/'tmp'),
             BLENDER_USER_CONFIG=str(folder/'config'),BLENDER_USER_EXTENSIONS=str(folder/'extensions'),
             XDG_CACHE_HOME=str(folder/'cache'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    record=folder/'evidence'/('mcp.jsonl' if mode=='fresh' else 'restore.jsonl')
    with record.open('x') as log, subprocess.Popen([sys.executable,'-B',str(HERE/'gateway.py'),'stdio'],
        text=True,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as server:
        def write(record):
            print(json.dumps(record,sort_keys=True),file=log,flush=True)
            print(record,flush=True)
        def rpc(msg,params):
            msg={'jsonrpc':'2.0','method':msg,'params':params}
            if msg['method']!='notifications/initialized':msg['id']=1
            print(json.dumps(msg),file=server.stdin,flush=True)
            if 'id' in msg:return json.loads(server.stdout.readline())['result']
        try:
            h=rpc('initialize',{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'lab','version':'1'}})
            rpc('notifications/initialized',{})
            names=[t['name'] for t in rpc('tools/list',{})['tools']]
            write(dict(mcp=h['serverInfo'],protocol=h['protocolVersion'],tools=names,recipes={s:digest(HERE/s) for s in ('gateway.py','author.py','groom.py')}))
            for q in ({'case':'../x'},{'case':'pin','code':'disabled'},{'case':'pin','path':'disabled'}):
                if not rpc('tools/call',{'name':names[0],'arguments':q})['isError']:raise RuntimeError('Invalid input accepted')
            write(dict(negative_probes_rejected=3))
            for case in selected:
                for name in names:
                    r=rpc('tools/call',{'name':name,'arguments':{'case':case}})
                    if r['isError']:raise RuntimeError(r['content'][0]['text'])
                    write(json.loads(r['content'][0]['text']))
        finally:server.stdin.close()
    if server.returncode:raise SystemExit(server.returncode)
if __name__=='__main__':
    if sys.argv[1:] == ['stdio']:serve()
    elif len(sys.argv)>=3:batch(sys.argv[1],P(sys.argv[2]).resolve(),sys.argv[3:] or CASES)
    else:raise SystemExit('gateway.py fresh|saved NEW_DIRECTORY')
