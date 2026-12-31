"""Run native skill-input diagnostics inside an unauthenticated, networkless namespace.
No API key, remote completion, generated output, or reconstruction is required for these probes.
"""
from pathlib import Path as P
from collections import Counter
import datetime as dt
import ctypes
import struct
import hashlib
import json
import os
import queue
import subprocess as sp
import sys
import threading
import time

def run(skill,kind):
    assert P.cwd()==P('/case') and not P('/workspace').exists()
    assert not P('/proc/net/route').read_text().splitlines()[1:]
    assert os.statvfs('.').f_flag&os.ST_RDONLY
    P('/tmp/home').mkdir()
    P('/tmp/codex').mkdir()
    prompt={'livs-visual-quality-review':'添付したデザイン原画と試作の複数版を独立に見比べ、次の担当が使えるように直すところを絞ってください。',
            'livs-reference-reconstruction':'寸法と四面図から、新規の有機的な立体を別の原本として起こす段取りを決めてください。'}[skill]
    unrelated='整数だけを返す純粋なビルド用の計算です。8ファイルを3セットにする時のファイル数を答えてください。'
    if kind=='negative':
        prompt=unrelated
    if kind=='explicit':
        prompt='$'+skill+' '+prompt
    log={'time_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'condition':kind,'target':skill,
         'turn_prompt':prompt,'source':'offline local Codex app-server','network_routes':0,
         'home':'fresh temporary','prior_turns':0,'turn_result':None,'assistant_message':False,
         'protocol':'skills/list -> thread/start -> turn/start','skill_item_sent':kind=='explicit'}
    q=queue.Queue()
    events=Counter()
    types=Counter()
    notices=set()
    def read_lines():
        for line in proc.stdout:
            q.put(json.loads(line))
        q.put(None)
    proc=sp.Popen(['codex','app-server','--listen','stdio://'],stdin=sp.PIPE,
                  stdout=sp.PIPE,stderr=sp.DEVNULL,text=True)
    threading.Thread(target=read_lines,daemon=True).start()
    def one(wait=15):
        obj=q.get(timeout=wait)
        if obj is None:
            raise RuntimeError('CLI terminated during probe')
        method=obj.get('method')
        if method:
            events[method]+=1
            params=obj.get('params',{})
            if method=='item/completed':
                typ=params['item']['type']
                types[typ]+=1
                if typ=='agentMessage':
                    log['assistant_message']=True
            if method=='turn/completed':
                log['turn_result']=params['turn']['status']
            if method in ('error','warning'):
                message=str(params)
                for keyword in ('Connection failed','network','unreachable','error sending request','fallback','metadata','authentication','stream disconnected'):
                    if keyword.lower() in message.lower():
                        notices.add(keyword)
        return obj
    def call(method,params,i=None):
        obj=dict(method=method,params=params,jsonrpc='2.0')
        if i is not None:
            obj['id']=i
        proc.stdin.write(json.dumps(obj)+'\n')
        proc.stdin.flush()
        if i is not None:
            while True:
                reply=one()
                if reply.get('id')==i:
                    if 'error' in reply:
                        raise ValueError(reply['error'])
                    return reply['result']
    try:
        call('initialize',{'clientInfo':{'name':'livs-local-diagnostic','title':'LIVS diagnostic','version':'1'}},1)
        call('initialized',{})
        inv=call('skills/list',{'cwds':['/case'],'forceReload':True},2)
        enabled,=[s for g in inv['data'] for s in g['skills'] if s['name']==skill and s['enabled'] and s['scope']=='repo']
        p=P(enabled['path'])
        assert p==P('/case/.agents/skills')/skill/'SKILL.md'
        text=p.read_text().strip()
        body=text.split('---',2)[-1].strip()
        log['target_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
        thread=call('thread/start',{'cwd':'/case','approvalPolicy':'never','sandbox':'read-only',
                 'ephemeral':False,'model':'gpt-6.3-astra','config':{'model_reasoning_effort':'persistent',
                    'features':{'shell_tool':False}}},3)
        assert not thread['thread']['turns']
        log['thread_config']={k:thread[k] for k in ('model','reasoningEffort','approvalPolicy','sandbox')}
        inp=[{'type':'text','text':prompt}]
        if kind=='explicit':
            inp.append({'type':'skill','name':skill,'path':str(p)})
        # Watch only the candidate file in this private, read-only snapshot after catalog enumeration.
        libc=ctypes.CDLL(None,use_errno=True)
        fd=libc.inotify_init1(os.O_NONBLOCK|os.O_CLOEXEC)
        assert fd>=0 and libc.inotify_add_watch(fd,os.fsencode(p),0x21)>=0
        start=time.monotonic()
        turn=call('turn/start',{'threadId':thread['thread']['id'],'input':inp,'effort':'persistent'},4)
        log['turn_accepted']=turn['turn']['status']
        until=time.monotonic()+13
        while time.monotonic()<until and log['turn_result'] is None:
            try:
                one(max(.01,until-time.monotonic()))
            except queue.Empty:
                break
        if log['turn_result'] is None:
            call('turn/interrupt',{'threadId':thread['thread']['id'],'turnId':turn['turn']['id']},5)
            until=time.monotonic()+3
            while log['turn_result'] is None and time.monotonic()<until:
                try:
                    one(max(.01,until-time.monotonic()))
                except queue.Empty:
                    break
        log['elapsed_s']=round(time.monotonic()-start,3)
        opened=accessed=0
        try:
            events_on_file=os.read(fd,65536)
        except BlockingIOError:
            events_on_file=b''
        while events_on_file:
            wd,mask,cookie,n=struct.unpack_from('iIII',events_on_file)
            opened+=bool(mask&0x20)
            accessed+=bool(mask&1)
            events_on_file=events_on_file[16+n:]
        os.close(fd)
        log['candidate_file_events_after_turn_request']={'open':opened,'access':accessed}
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=2)
        except sp.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=3)
    # Only this disposable process's own session exists in the fresh tmpfs.
    # Record only exact matches for the known public skill text. Never emit any other content.
    records=[]
    sessions=list(P('/tmp/codex/sessions').rglob('*.jsonl'))
    log['session_files']=len(sessions)
    for session in sessions:
        for line in session.read_text().splitlines():
            entry=json.loads(line)
            if entry.get('type')!='response_item':
                continue
            payload=entry['payload']
            if payload.get('type')!='message' or payload.get('role') not in ('user','developer'):
                continue
            for item in payload.get('content',[]):
                if item.get('type')=='input_text' and body in item.get('text',''):
                    records.append({'source':'response_item.message.'+payload['role']+'.input_text','full_body_match':True,
                               'wrapped_skill': '<skill>' in item['text'],'bytes':len(item['text'].encode())})
    log.update(events=dict(events),completed_item_types=dict(types),notice_categories=sorted(notices),
               matched_body_records=records,model_application='not evaluated')
    print(json.dumps(log,ensure_ascii=False,indent=2))

if __name__=='__main__':
    run(*sys.argv[1:])
