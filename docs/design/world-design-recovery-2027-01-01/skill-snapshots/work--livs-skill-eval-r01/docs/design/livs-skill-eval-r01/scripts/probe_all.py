"""Audit the native inventory in independent disposable Linux namespaces, with no turn."""
import json
import time
import datetime as dt
import subprocess as sp
import sys
from pathlib import Path as P
from packs import manifest, BASE
def run(parent,output):
    output.mkdir(parents=True,exist_ok=False)
    for case in ('catalog','g1','form'):
        index=parent/(case+'.json')
        if not index.exists():
            continue
        frozen=json.loads(index.read_text())
        (output/index.name).write_bytes(index.read_bytes())
        for code,entry in frozen.items():
            folder=parent/code
            before=manifest(folder)
            assert before==entry['files']
            started=dt.datetime.now(dt.timezone.utc)
            t=time.monotonic()
            log=json.loads(sp.check_output(['bash',BASE/'scripts/catalog.sh',folder]))
            log['started_utc']=started.isoformat()
            log['elapsed_s']=round(time.monotonic()-t,3)
            assert entry['head']==log['head'] and manifest(folder)==before
            listed={s['name']:s for s in log['repo_skills']}
            assert sorted(listed)==entry['skills']
            for name,data in listed.items():
                assert before[data['path']]==data['sha256'] and data['enabled']
            thread=log['thread_start']
            assert (thread['model'],thread['reasoningEffort'])==('gpt-6.3-astra','persistent')
            assert not thread['sandbox']['networkAccess'] and thread['sandbox']['type']=='readOnly'
            assert thread['instructionSources']==([] if case=='catalog' else ['/case/AGENTS.md'])
            assert not log['turn_started']
            (output/f'{code}.probe.json').write_text(json.dumps(log,indent=2,ensure_ascii=False)+'\n')
            print('OK',case,code,len(listed),'enabled repo skills,',log['elapsed_s'],'s, no turn',flush=True)

if __name__=='__main__':
    run(P(sys.argv[1]).resolve(),P(sys.argv[2]).resolve())
