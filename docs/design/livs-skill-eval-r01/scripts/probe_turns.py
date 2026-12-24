"""Discovery checks only. Run one private namespace per request. No shared model state."""
from pathlib import Path as P
import sys
import json
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from packs import BASE, CODES, TARGET, SKILLS

def trial(job):
    parent,case,kind,out=job
    target=TARGET[case]
    folder=parent/CODES[case][1]
    report=json.loads(sp.check_output(['bash',BASE/'scripts/discovery.sh',folder,target,kind]))
    assert report['target_sha256']==SKILLS[target]['sha256']
    assert report['prior_turns']==0 and report['skill_item_sent']==(kind=='explicit')
    assert not report['assistant_message']
    file=out/f'{case}-{kind}.json'
    file.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(case,kind,report['turn_result'],len(report['matched_body_records']),
          report['candidate_file_events_after_turn_request'],report['notice_categories'],flush=True)
if __name__=='__main__':
    parent,out=map(P,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=False)
    jobs=[(parent,k,m,out) for k in ('g1','form') for m in ('explicit','implicit','negative')]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(trial,jobs))
