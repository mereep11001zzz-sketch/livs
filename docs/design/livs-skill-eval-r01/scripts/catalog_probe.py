"""Only Codex local RPC calls. Does not submit prompts or start inference."""
import hashlib
import json
import os
from pathlib import Path as P
import subprocess as sp

cwd=P.cwd()
assert str(cwd)=='/case'
assert not any(P(p).exists() for p in ('/workspace','/home','/judge','/case/judge'))
assert sorted(i.name for i in P('/sys/class/net').glob('*'))==[]
assert not P('/proc/net/route').read_text().splitlines()[1:]
assert sp.check_output(['git','remote'])==b''
assert sp.check_output(['git','rev-list','--count','--all']).strip()==b'1'
assert not P('.git/objects/info/alternates').exists()
assert os.statvfs('/case').f_flag&os.ST_RDONLY
P('/tmp/home').mkdir()
P('/tmp/codex').mkdir()
details={'head':sp.check_output(['git','rev-parse','HEAD']).decode().strip(),
         'agent':sp.check_output(['codex','--version'],stderr=sp.DEVNULL).decode().strip(),
         'root_entries':sorted(p.name for p in cwd.iterdir()),
         'read_only':True,'route_count':0,'history_commits':1,'host_workspace_visible':False,
         'remotes':[],'system_tools':[], 'repo_skills':[]}
def request(proc,method,params,ident=None):
    q={'jsonrpc':'2.0','method':method,'params':params}
    if ident is not None:
        q['id']=ident
    proc.stdin.write(json.dumps(q)+'\n')
    proc.stdin.flush()
    if ident is None:
        return
    while True:
        msg=proc.stdout.readline()
        if not msg:
            raise RuntimeError('app-server stopped at '+method)
        response=json.loads(msg)
        if response.get('id')==ident:
            if 'error' in response:
                raise ValueError(response['error'])
            return response['result']

with sp.Popen(['codex','app-server','--listen','stdio://'],stdin=sp.PIPE,
              stdout=sp.PIPE,text=True,stderr=sp.DEVNULL) as proc:
    try:
        request(proc,'initialize',{'clientInfo':{'name':'livs-catalog','title':'LIVS catalog','version':'1'}},1)
        request(proc,'initialized',{})
        result=request(proc,'skills/list',{'cwds':[str(cwd)],'forceReload':True},2)
        for data in result['data']:
            assert not data.get('errors'),data['errors']
            for s in data['skills']:
                if s['scope']!='repo':
                    details['system_tools'].append(s['name'])
                    continue
                path=P(s['path'])
                assert path.is_relative_to(cwd) and not path.is_symlink()
                item={k:s.get(k) for k in ('name','scope','enabled')}
                item['path']=str(path.relative_to(cwd))
                item['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
                details['repo_skills'].append(item)
        models=request(proc,'model/list',{'limit':100,'includeHidden':True},3)
        details['listed_efforts']={m['model']:[e['reasoningEffort'] for e in m['supportedReasoningEfforts']] for m in models['data']}
        t=request(proc,'thread/start',{'cwd':str(cwd),'sandbox':'read-only','approvalPolicy':'never',
                         'ephemeral':True,'model':'gpt-6.3-astra',
                         'config':{'model_reasoning_effort':'persistent'}},4)
        details['thread_start']={k:t.get(k) for k in ('model','reasoningEffort','sandbox','approvalPolicy','instructionSources')}
        details['turn_started']=False
        details['native_activation']='unverified'
    finally:
        proc.stdin.close()
        proc.terminate()
print(json.dumps(details,ensure_ascii=False,indent=2))
