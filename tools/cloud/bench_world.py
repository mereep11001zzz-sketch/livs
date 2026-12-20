#!/usr/bin/env python3
"""Measure Reunion's existing two-actor correctness trace and an isolated scheduler fixture."""
import argparse
import hashlib
import heapq
import json
import math
import platform
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

REPO=Path(__file__).resolve().parents[2]
VERIFY=REPO/"game/reunion/tests/world/verify.py"

def stats(values):
    vals=sorted(values)
    return {"samples":len(vals),"p50":round(statistics.median(vals),3),
            "p95":round(vals[math.ceil(.95*len(vals))-1],3),
            "p99":round(vals[math.ceil(.99*len(vals))-1],3),"max":round(max(vals),3)}

def schedule(count,ticks,queued):
    # Synthetic: one repeating deadline stream per ID. No physics, navigation or real actors.
    rng=random.Random(201)
    due=[rng.randint(1,127) for _ in range(count)]
    cadence=[41+(i*17)%193 for i in range(count)]
    events=[]; probes=0
    start=time.perf_counter_ns()
    if queued:
        pending=[(t,i) for i,t in enumerate(due)]
        heapq.heapify(pending)
        while pending and pending[0][0]<=ticks:
            tick,i=heapq.heappop(pending)
            events.append((tick,i))
            heapq.heappush(pending,(tick+cadence[i],i))
            probes+=1
    else:
        for tick in range(1,ticks+1):
            for i,t in enumerate(due):
                if t==tick:
                    events.append((tick,i))
                    due[i]+=cadence[i]
        probes=ticks*count
    elapsed=(time.perf_counter_ns()-start)/1e6
    return events,elapsed,probes

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--repeats",type=int,default=5,choices=range(3,11))
    a=p.parse_args()
    a.out=a.out.resolve()
    if a.out.is_relative_to(REPO):
        p.error("record results outside the checkout")
    a.out.mkdir(exist_ok=False)
    engine=subprocess.check_output([a.godot,"--version"],text=True,timeout=20).strip()
    actual=[]; digests=None; checks=None
    for i in range(a.repeats+1):
        file=a.out/f"world-{i:02}.json"
        t=time.perf_counter_ns()
        proc=subprocess.run([sys.executable,str(VERIFY),"--godot",a.godot,"--soak","--out",str(file)],
                            text=True,capture_output=True,timeout=240)
        wall=(time.perf_counter_ns()-t)/1e6
        (a.out/f"world-{i:02}.log").write_text(proc.stdout+proc.stderr,encoding="utf8")
        if proc.returncode:
            raise SystemExit(f"Functional baseline failed: world-{i:02}.log")
        report=json.loads(file.read_text())["summary"]
        fingerprint={key:val["final_sha256"] for key,val in sorted(report["soak"].items())}
        if not report["pass"] or (digests is not None and fingerprint!=digests):
            raise SystemExit("Same-input repeated run diverged")
        digests=fingerprint; checks=report["checks"]
        if i:
            actual.append((wall,report["headless_tape_us"]))
    load={}
    for count in (2,16,64,128,512):
        durations={"scan":[],"due_queue":[]}
        for i in range(a.repeats+1):
            # Alternate ordering to reduce systematic warm-cache effects.
            order=("scan","due_queue") if i%2==0 else ("due_queue","scan")
            results={mode:schedule(count,3600,mode=="due_queue") for mode in order}
            scan,queue=results["scan"],results["due_queue"]
            if scan[0]!=queue[0]:
                raise SystemExit("Synthetic scheduler changed chronological event order")
            if i:
                for mode,(_,elapsed,_) in results.items(): durations[mode].append(elapsed)
        load[str(count)]={"events":len(scan[0]),"order_sha256":hashlib.sha256(json.dumps(scan[0]).encode()).hexdigest(),
                          "scan_probes":scan[2],"queue_dispatches":queue[2],
                          "scan_ms":stats(durations["scan"]),"due_queue_ms":stats(durations["due_queue"])}
    evidence={"environment":{"engine":engine,"os":platform.system(),"arch":platform.machine(),
                             "python":platform.python_version()},
              "runtime_two_actors":{"checks_per_trial":checks,"warmups":1,"samples":a.repeats,
                 "soak_state_sha256":digests,"suite_wall_ms":stats([x[0] for x in actual]),
                 "scenario_total_us":{key:stats([x[1][key] for x in actual]) for key in digests}},
              "synthetic_due_queue":{"ticks":3600,"seed":201,"schedule_only":True,"results":load},
              "not_measured":["frame rate","GPU render","many real Livs","native Windows","peak RSS"]}
    (a.out/"perf.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf8")
    print("PASS Reunion repeated correctness and synthetic scheduler order; see perf.json")

if __name__=="__main__":
    main()
