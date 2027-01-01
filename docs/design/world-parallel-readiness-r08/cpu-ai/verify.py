"""Matched behavior and persistence tests. No external resources, synthetic agents only."""
import argparse,json,pathlib,tempfile,subprocess,sys,time,resource,os
import numpy as np
from ai_cpu import *
HERE=pathlib.Path(__file__).resolve().parent
def scalar(s,i):
    h=s.tick%24;d=s.tick//24
    def rr(k):return int(rng100(s.ids[i],s.tick,k,s.seed))
    f=int(s.fatigue[i]);b=int(s.hunger[i])
    v=[f+170 if f>=64 else f,b+170 if b>=65 else b,-10000,-10000,-10000,-10000,-10000]
    if f>=88:v[0]+=600
    if b>=82:v[1]+=600
    if h<=5 or h>=23:v[0]+=500
    if s.employed[i] and d%7<5 and 9<=h<17:v[2]=400
    for k in range(3,7):
        if s.knowledge[i,k]:v[k]=(int(s.q[i,k]) if s.learn else 50)+int(s.skill[i,k])//10+rr(100+k)//4
    best=max(range(7),key=v.__getitem__)
    if best>=READ and rr(140)<16:
        best=max(range(3,7),key=lambda k:rr(150+k) if s.knowledge[i,k] else -1)
    if s.controller[i]==1:best=-1
    if i in s.pending:best=s.pending[i]["action"]
    return best
def compare_reward():
    rows=[]
    for seed in (20270102,20270103,20270104,20270105,20270106):
        s=Simulation(512,seed,True);b=Simulation(512,seed,False)
        for j in range(4):
            for obj in (s,b):obj.run(168,())
            sr=s.summary();br=b.summary()
            rows.append({"seed":seed,"week":j+1,"learn":sr,"baseline":br,
                         "reward_delta":sr["leisure_mean_reward"]-br["leisure_mean_reward"],
                         "work_delta_fraction":(sr["activity_counts"]["work"]-br["activity_counts"]["work"])/br["activity_counts"]["work"]})
    return rows
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=pathlib.Path,default=HERE);a.add_argument("--skip-benchmark",action="store_true");a=a.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
    tests=[]
    def check(name,ok,detail=None):
        tests.append({"test":name,"pass":bool(ok),"detail":detail})
    s=Simulation(73)
    mismatches=0;checks=0
    for _ in range(80):
        s.visible()
        v=s.plan()
        for i in range(s.n):
            mismatches+=int(v[i]!=scalar(s,i));checks+=1
        # visible() idempotent within tick for notice/rights.
        s.step(())
    check("独立スカラー方策同値",mismatches==0,{"comparisons":checks,"mismatches":mismatches})
    check("有限選好/技能/身体値範囲",np.all((s.q>=0)&(s.q<=100)) and np.all((s.skill>=0)&(s.skill<=100)) and np.all((s.hunger>=0)&(s.hunger<=100)) and np.all((s.fatigue>=0)&(s.fatigue<=100)))
    check("実行/拒否の精算",int(s.attempts.sum())==int(s.count.sum()+s.denied.sum()))
    check("ID一意",np.unique(s.ids).size==s.n)
    x=Simulation(100);x.tick=27
    before=x.plan().copy();x.taste[:]=100-x.taste;x.rights[:,GARDEN]=~x.rights[:,GARDEN]
    check("隠された選好/権利を方策に直読みさせない",np.array_equal(before,x.plan()))
    x=Simulation(100);x.tick=12
    check("未受領知識の行動不選択",not np.any(np.isin(x.plan(),[READ,GARDEN])))
    x=Simulation(10);x.tick=17;x.rights[:,GARDEN]=True;x.knowledge[:,GARDEN]=False;k=x.skill.copy();q=x.q.copy();x.visible()
    check("観察だけで技能/選好増加なし",np.array_equal(k,x.skill) and np.array_equal(q,x.q) and x.observations.sum()>0)
    x=Simulation(2);x.tick=42;x.knowledge[0,GARDEN]=True;x.rights[0,GARDEN]=True
    check("プレイヤー借受",x.handoff(1,1,1))
    check("旧epoch引き継ぎ拒否",not x.handoff(1,0,1))
    check("自律制御中断",x.plan()[0]==-1)
    check("異世界命令拒否",x.request(1,GARDEN,2,world="other")=="REJECT_WORLD_BRANCH")
    check("異枝命令拒否",x.request(1,GARDEN,2,branch="other")=="REJECT_WORLD_BRANCH")
    check("旧lease命令拒否",x.request(1,GARDEN,1)=="REJECT_LEASE")
    check("未知行動命令拒否",x.request(1,READ,2)=="REJECT_UNKNOWN")
    check("権威ある命令候補受領",x.request(1,GARDEN,2)=="PROPOSED")
    check("同じID再送は新規実行なし",x.request(1,GARDEN,2)=="DUPLICATE_NO_EFFECT")
    check("同一時刻衝突命令拒否",x.request(1,MEAL,2)=="REJECT_CONFLICT")
    check("未完候補ある移管拒否",not x.handoff(1,0,2))
    x.rights[0,GARDEN]=False;k=x.skill.copy();q=x.q.copy();attempt=x.attempts[0,GARDEN]
    x.step((1,))
    row=x.trace[-1]
    check("現行権限で実行拒否・実開始/受領票なし",row["state"]=="cancelled" and row["receipt"] is None and row["actual_start"] is None and row["actual_end"] is None and x.attempts[0,GARDEN]==attempt+1 and x.count[0,GARDEN]==0 and not x.knowledge[0,GARDEN])
    check("拒否で経験/技能/選好増加なし",np.array_equal(k[0],x.skill[0]) and np.array_equal(q[0],x.q[0]) and x.experience[0,GARDEN]==0)
    check("以前のcommand_id再送拒否",x.request(1,MEAL,2,command_id=f"{WORLD}/{BRANCH}/42/1/2")=="REJECT_COMMAND_ID")
    check("次の有効命令",x.request(1,MEAL,2)=="PROPOSED");x.step((1,))
    row=x.trace[-1]
    check("受領票と命令payload対応",row["state"]=="completed" and row["receipt"]["command_id"]==row["command"]["command_id"] and row["receipt"]["command_payload_sha256"]==digest_json(row["command"]) and row["actual_end"]==row["actual_start"]+1)
    check("一時間一命令のみ",int(x.count[0,MEAL])==1)
    check("戻した時に自律再開",x.handoff(1,0,2) and x.plan()[0]>=0 and x.lease[0]==3)
    jwrite(out/"handoff-trace.json",x.trace)
    x=Simulation(2);x.tick=2
    x.handoff(1,1,1);x.rights[0,WORK]=True;x.employed[0]=True
    check("勤務時間外の提案は実行せず",x.request(1,WORK,2)=="PROPOSED")
    x.step((1,));check("時間外勤務は賃金を生まない",x.count[0,WORK]==0 and x.income[0]==0 and x.trace[-1]["state"]=="cancelled" and x.knowledge[0,WORK])
    x.tick=10;x.rights[0,WORK]=False;x.employed[0]=False
    check("未雇用の提案は給与権限ではない",x.request(1,WORK,2)=="PROPOSED")
    x.step((1,));check("未雇用の勤務拒否・賃金なし",x.count[0,WORK]==0 and x.income[0]==0 and x.trace[-1]["state"]=="cancelled")
    x=Simulation(128);x.run(333);x.save(out/"checkpoint.npz");z=Simulation.load(out/"checkpoint.npz")
    check("保存・復帰の状態/履歴",x.fingerprint()==z.fingerprint() and x.trace==z.trace)
    x.run(339);z.run(339)
    check("保存分割と継続の同一性",x.fingerprint()==z.fingerprint() and x.trace==z.trace)
    independent=Simulation(128);independent.run(672)
    check("新規独立再実行と一致",x.fingerprint()==independent.fingerprint() and x.trace==independent.trace, x.fingerprint())
    with tempfile.TemporaryDirectory() as td:
        with np.load(out/"checkpoint.npz",allow_pickle=False) as f:
            arr={k:f[k].copy() for k in f.files};arr["q"][0,0]+=1
            np.savez_compressed(pathlib.Path(td)/"corrupt.npz",**arr)
        try:Simulation.load(pathlib.Path(td)/"corrupt.npz")
        except ValueError:bad=True
        else:bad=False
        check("改変snapshot拒否",bad)
        with np.load(out/"checkpoint.npz",allow_pickle=False) as f:
            arr={k:f[k].copy() for k in f.files};meta=json.loads(str(arr['meta']));meta['trace'][0]['actor']=999
            arr['meta']=np.asarray(json.dumps(meta));np.savez_compressed(pathlib.Path(td)/'trace.npz',**arr)
        try:Simulation.load(pathlib.Path(td)/"trace.npz")
        except ValueError:bad=True
        else:bad=False
        check("改変追跡履歴拒否",bad)
    # Replay actual CLI with a split on disk, not only direct calls.
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);cmd=[sys.executable,str(HERE/'ai_cpu.py')]
        subprocess.run(cmd+['--n','128','--hours','333','--out',str(t/'first.json'),'--save',str(t/'state.npz')],check=True)
        subprocess.run(cmd+['--load',str(t/'state.npz'),'--hours','339','--out',str(t/'split.json'),'--trace',str(t/'split-trace.json')],check=True)
        subprocess.run(cmd+['--n','128','--hours','672','--out',str(t/'full.json'),'--trace',str(t/'full-trace.json')],check=True)
        check("独立CLI再起動のsummary/trace完全一致",(t/'full.json').read_bytes()==(t/'split.json').read_bytes() and (t/'full-trace.json').read_bytes()==(t/'split-trace.json').read_bytes())
    rows=compare_reward();finals=[r for r in rows if r['week']==4]
    jwrite(out/"matched-comparison.json",rows)
    check("学習vs固定選好の28日報酬+10点以上(全5種)",all(r["reward_delta"]>=10 for r in finals),[r["reward_delta"] for r in finals])
    check("仕事消化率の差1%未満(全5種)",all(abs(r["work_delta_fraction"])<.01 for r in finals),[r["work_delta_fraction"] for r in finals])
    check("余暇機会差2%未満(全5種)",all(abs(r["learn"]["leisure_count"]/r["baseline"]["leisure_count"]-1)<.02 for r in finals))
    check("個体技能の実経験成長あり",all(r["learn"]["mean_skill"]>9 for r in finals))
    check("同一初期条件と政策別結果",all(r["learn"]["fingerprint"]!=r["baseline"]["fingerprint"] and r["learn"]["seed"]==r["baseline"]["seed"] for r in finals))
    result={"scope":"synthetic CPU candidate; not full AI or product acceptance","pass":sum(t["pass"] for t in tests),"fail":sum(not t["pass"] for t in tests),"tests":tests}
    jwrite(out/"TEST-RESULTS.json",result)
    if not a.skip_benchmark:
        benches=[]
        for n,h in [(1000,24),(10000,24),(100000,24),(250000,8)]:
            t0=time.perf_counter();obj=Simulation(n);init=time.perf_counter()-t0
            t0=time.perf_counter();obj.run(h,());dt=time.perf_counter()-t0
            row={"n":n,"hours":h,"actor_hours":n*h,"init_wall_s":init,"run_wall_s":dt,
                 "actor_hours_per_wall_s":n*h/dt,"array_bytes":obj.summary()["persistent_array_bytes"],
                 "ru_maxrss_kib_process_highwater_not_incremental":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 "fingerprint":obj.fingerprint()}
            benches.append(row);del obj
        jwrite(out/"BENCHMARK.json",{"scope":"shared CPU container; arrays only; no display/net/physics/full history; one world-hour per scheduling tick", "cpu_count_reported":os.cpu_count(),"numpy":np.__version__,"python":sys.version,"results":benches})
    print(json.dumps({"pass":result["pass"],"fail":result["fail"],"failed":[x for x in tests if not x["pass"]]},ensure_ascii=False))
    return int(result["fail"]>0)
if __name__=="__main__":raise SystemExit(main())
