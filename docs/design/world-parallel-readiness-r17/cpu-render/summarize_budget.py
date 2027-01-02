#!/usr/bin/env python3
"""Summarize disjoint actual native tick timing; never infer product FPS."""
import argparse,csv,hashlib,json,math,statistics
from pathlib import Path
STAGES=('occupancy','route','authority','physics','feedback','render','commit')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quantile(xs,q):
 xs=sorted(xs);p=(len(xs)-1)*q;a=int(p);b=min(a+1,len(xs)-1);return xs[a]+(p-a)*(xs[b]-xs[a])
def summary(xs):
 return {'mean':statistics.mean(xs),'p50':quantile(xs,.5),'p95':quantile(xs,.95),'p99':quantile(xs,.99),'max':max(xs),'sum':sum(xs)}
def profile(d):
 meta=json.loads((d/'render-stats.json').read_text());rows=list(csv.DictReader((d/'timing.csv').open()))
 if not rows:raise ValueError('empty timing: '+str(d))
 ticks=[int(r['tick']) for r in rows];frames=[int(r['render_frames']) for r in rows]
 if any(b!=a+1 for a,b in zip(ticks,ticks[1:])):raise ValueError('tick not contiguous: '+str(d))
 q={'metadata':meta,'number_of_commits':len(rows),'first_tick':ticks[0],'last_tick':ticks[-1],
  'timed_frames':sum(frames),'total_render_frames_including_boundary':meta['frames'],
  'timing_sha256':sha(d/'timing.csv'),'render_stats_sha256':sha(d/'render-stats.json'),
  'state_hashes':{p:sha(d/p) for p in ('state.txt','state.txt.sha256','physics10.bin','physics12.bin','physics13.bin','route.bin','trace.jsonl','render-ledger.tsv') if (d/p).is_file()}}
 for unit in ('cpu','wall'):
  total=[float(r[f'total_{unit}_ms']) for r in rows]
  stage={s:[float(r[f'{s}_{unit}_ms']) for r in rows] for s in STAGES}
  if not all(math.isfinite(x) and x>=0 for x in total+sum(stage.values(),[])):raise ValueError('bad timer')
  resid=[v-sum(stage[s][i] for s in STAGES) for i,v in enumerate(total)]
  q[unit]={'total_ms':summary(total),'stages_ms':{s:summary(xs) for s,xs in stage.items()},
    'residual_ms':summary(resid),'max_phase_sum_minus_total_ms':max(-x for x in resid),
    'ticks_over_8_333ms':sum(v>1000/120 for v in total),'ticks_over_16_667ms':sum(v>1000/60 for v in total),
    'render_mean_ms_per_timed_frame':sum(stage['render'])/sum(frames) if sum(frames) else None,
    'stage_share_by_total':{s:sum(xs)/sum(total) for s,xs in stage.items()}}
 return q
def main():
 p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--profile',action='append',required=True)
 a=p.parse_args();res={n:profile(a.evidence/n) for n in a.profile}
 # Group exact state by layout-independent authoritative files: profile changes must not mutate state.
 groups={}
 for n,x in res.items():
  groups.setdefault(x['state_hashes'].get('state.txt'),[]).append(n)
 out={'unit':'ms per actual committed native tick, no FPS claim','profiles':res,'exact_end_state_groups':list(groups.values()),
      'validation_profiles_are_diagnostic_not_perf':True,'timing_variability_expected':True}
 a.out.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
