from __future__ import annotations
import argparse, json, pathlib, subprocess, sys, tempfile, hashlib
import numpy as np
import ai_multi as mod
from ai_multi import MultiSimulation,practice_bonus
from r08_ai_cpu import Simulation,LEISURE,READ,CRAFT,GARDEN,WALK,WORK,MEAL,REST,N_ACTIONS,STATE_ARRAYS,rng100,digest_json,jwrite
HERE=pathlib.Path(__file__).resolve().parent
def scalar_priority(s,i):
    base=Simulation.scores(s)[i]
    priority=base[LEISURE].copy()
    if s.policy=="multi":
        weight={"enjoyment":0,"generalist":mod.BROAD_WEIGHT,"specialist":mod.SPEC_WEIGHT}[mod.G_KINDS[s.goal_kind[i]]]
        for j,a in enumerate(LEISURE):
            if s.knowledge[i,a]:priority[j]+=max(0,int(s.target[i,a])-int(s.skill[i,a]))*weight//100
    return priority

def calibration():
    orig=(mod.BROAD_WEIGHT,mod.SPEC_WEIGHT);rows=[]
    for b,s in [(120,125),(160,150),(200,150),(240,150),(300,180),(400,180)]:
        mod.BROAD_WEIGHT=b;mod.SPEC_WEIGHT=s
        m=MultiSimulation(512,20279999,"multi");m.run(672,());d=m.summary()
        rows.append({"weights":[b,s],"reward":d["leisure_mean_reward"],"skill":d["mean_skill"],"generalist_target":d["goals"]["generalist"]["target_slot_rate"],"specialist_target":d["goals"]["specialist"]["target_slot_rate"]})
    mod.BROAD_WEIGHT,mod.SPEC_WEIGHT=orig
    return {"calibration_seed":20279999,"actors":512,"hours":672,"screening_rule":"generalist target slots >= .80, specialist >= .90, reward >=70; choose weakest weights in listed order that satisfy all on separate seed","rows":rows,"chosen":list(orig)}

def compare():
    rows=[]
    for seed in range(20270102,20270107):
        arms={p:MultiSimulation(512,seed,p) for p in mod.POLICIES}
        for week in range(1,5):
            for obj in arms.values():obj.run(168,())
            rows.append({"seed":seed,"week":week,**{p:s.summary() for p,s in arms.items()}})
    return rows

def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=pathlib.Path,default=HERE);a=a.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    tests=[]
    def check(name,ok,detail=None):tests.append({"test":name,"pass":bool(ok),"detail":detail})
    c=calibration();jwrite(out/"CALIBRATION.json",c)
    valid=[r["weights"] for r in c["rows"] if r["generalist_target"]>=.8 and r["specialist_target"]>=.9 and r["reward"]>=70]
    check("別種の事前比較選定規則",valid and valid[0]==c["chosen"],valid)
    # Both fixed/preference arms preserve R08 exact state, not merely reported means.
    r08=HERE.parent.parent/"parallel-r08"/"cpu-ai"/"ai_cpu.py"
    # The frozen copy byte hash is kept independently of remote location availability.
    expected="b7435ccc56a3cd46e329c1ced69df3515f4cfcbd5ae83033efc22b7c1ea90c42"
    check("R08原本のコピー一致",hashlib.sha256((HERE/"r08_ai_cpu.py").read_bytes()).hexdigest()==expected)
    for p in ("fixed","preference"):
        x=MultiSimulation(128,20270102,p);y=Simulation(128,20270102,p!="fixed")
        x.run(672);y.run(672)
        check(f"旧R08 {p} 同状態/履歴",all(np.array_equal(getattr(x,z),getattr(y,z)) for z in STATE_ARRAYS) and x.trace==y.trace)
    s=MultiSimulation(60);mismatches=0;checks=0
    for _ in range(70):
        s.visible();v=s.leisure_priority()
        for i in range(s.n):mismatches+=int(not np.array_equal(v[i],scalar_priority(s,i)));checks+=1
        s.step(())
    check("独立スカラー練習価値一致",mismatches==0,{"comparisons":checks,"mismatch":mismatches})
    x=MultiSimulation(30);x.tick=35;x.fatigue[:]=100;x.hunger[:]=100
    check("長期目標は緊急身体状態を無視しない",not np.any(x.plan()>=READ))
    x.tick=10;x.hunger[:]=10;x.fatigue[:]=10;x.employed[:]=True
    check("長期目標は勤務時刻を無視しない",np.all(x.plan()==WORK))
    x=MultiSimulation(30);x.tick=35;x.fatigue[:]=10;x.hunger[:]=10;x.employed[:]=False
    for actor in range(1,31):x.set_goal(actor,2,[0,0,0,0,0,100,0])
    x.knowledge[:,GARDEN]=False
    check("未受領の技能目標から行動を開放しない",not np.any(x.plan()==GARDEN))
    check("100技能目標の整数オーバーフローなし",practice_bonus(np.array([1],dtype=np.int8),np.array([[100]],dtype=np.int16),np.array([[0]],dtype=np.int16))[0,0]==mod.BROAD_WEIGHT)
    old=x.plan();x.taste[:]=100-x.taste;x.rights[:,GARDEN]=~x.rights[:,GARDEN]
    check("潜在嗜好/実権利の直接参照なし",np.array_equal(x.plan(),old))
    x=MultiSimulation(10);x.tick=35;x.fatigue[:]=10;x.hunger[:]=10;x.employed[:]=False;x.q[:]=50;x.skill[:]=0;x.knowledge[:]=True
    before=x.skill.copy();q=x.q.copy()
    x.set_goal(1,2,[0,0,0,0,90,0,0])
    p1=x.leisure_priority()[0].copy()
    x.set_goal(1,2,[0,0,0,0,0,0,90])
    p2=x.leisure_priority()[0].copy()
    check("本人目標の差が候補順位を変更",int(LEISURE[np.argmax(p1)])==CRAFT and int(LEISURE[np.argmax(p2)])==WALK)
    check("目標更新だけで技能/嗜好を付与しない",np.array_equal(before,x.skill) and np.array_equal(q,x.q))
    # Zero-charter control: identical R08 policy/updates, every state and sampled trace.
    y=MultiSimulation(128,20270102,"multi");z=MultiSimulation(128,20270102,"preference")
    for i in range(1,129):y.set_goal(i,0,[0]*N_ACTIONS)
    y.run(672);z.run(672)
    check("目標ゼロ負対照：R08選好曲線と同一",all(np.array_equal(getattr(y,a),getattr(z,a)) for a in STATE_ARRAYS) and y.trace==z.trace)
    x=MultiSimulation(2);x.tick=42;x.handoff(1,1,1);x.knowledge[0,GARDEN]=True;x.rights[0,GARDEN]=False;x.set_goal(1,2,[0,0,0,0,0,100,0])
    k=x.skill.copy();q=x.q.copy()
    check("目標に沿う不正権限候補も開始前は候補",x.request(1,GARDEN,2)=="PROPOSED")
    x.step((1,))
    check("権限拒否から報酬/技能/受領票を発生させない",x.trace[-1]["state"]=="cancelled" and x.trace[-1]["receipt"] is None and np.array_equal(k[0],x.skill[0]) and np.array_equal(q[0],x.q[0]) and x.experience[0,GARDEN]==0)
    check("旧操作リース拒否維持",x.request(1,MEAL,1)=="REJECT_LEASE")
    jwrite(out/"negative-trace.json",x.trace)
    x=MultiSimulation(128);x.set_goal(1,2,[0,0,0,0,95,0,0]);x.run(333);x.save(out/"checkpoint.npz")
    z=MultiSimulation.load(out/"checkpoint.npz")
    check("変更目標を含む保存再開",x.fingerprint()==z.fingerprint() and x.trace==z.trace and x.target[0,CRAFT]==z.target[0,CRAFT]==95)
    x.run(339);z.run(339)
    check("再開後の全状態/記録一致",x.fingerprint()==z.fingerprint() and x.trace==z.trace)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        with np.load(out/"checkpoint.npz",allow_pickle=False) as f:
            arr={k:f[k].copy() for k in f.files};arr["target"][0,CRAFT]+=1
            np.savez_compressed(t/"tamper.npz",**arr)
        try:MultiSimulation.load(t/"tamper.npz")
        except ValueError:bad=True
        else:bad=False
        check("目標snapshot改変拒否",bad)
        cmd=[sys.executable,str(HERE/"ai_multi.py")]
        subprocess.run(cmd+["--n","128","--hours","333","--save",str(t/"state.npz"),"--out",str(t/"first.json")],check=True)
        subprocess.run(cmd+["--load",str(t/"state.npz"),"--hours","339","--out",str(t/"split.json"),"--trace",str(t/"split-trace.json")],check=True)
        subprocess.run(cmd+["--n","128","--hours","672","--out",str(t/"full.json"),"--trace",str(t/"full-trace.json")],check=True)
        check("独立CLI全summary/trace同値",(t/"split.json").read_bytes()==(t/"full.json").read_bytes() and (t/"split-trace.json").read_bytes()==(t/"full-trace.json").read_bytes())
        subprocess.run([sys.executable,str(HERE/"decision_bridge.py"),"--out",str(t)],check=True,stdout=subprocess.DEVNULL)
        names=["W142-A-model.json","W142-A-observation.json","W142-A-decision.tsv","W142-A-decision.tsv.sha256"]
        check("学習済み決定ブリッジ再生成4件完全一致",all((t/n).read_bytes()==(HERE/n).read_bytes() for n in names))
    rows=compare();jwrite(out/"matched-comparison.json",rows);f=[r for r in rows if r["week"]==4]
    for t in f:
        r=t["multi"]["goals"];p=t["preference"]["goals"];b=t["fixed"]["goals"]
        check(f"同母集団目標クラス/権利分母 {t['seed']}",all(r[k]["actors"]==p[k]["actors"]==b[k]["actors"] and r[k]["target_slots"]==p[k]["target_slots"]==b[k]["target_slots"] for k in r))
    check("全5種：報酬固定基準+8以上、選好のみから低下5以内",all(t["multi"]["leisure_mean_reward"]>=t["fixed"]["leisure_mean_reward"]+8 and t["multi"]["leisure_mean_reward"]>=t["preference"]["leisure_mean_reward"]-5 for t in f))
    check("全5種：全体平均技能R08選好より+8以上",all(t["multi"]["mean_skill"]>=t["preference"]["mean_skill"]+8 for t in f))
    check("全5種：広域目標到達率R08より+0.30以上・基準差0.05以内",all(t["multi"]["goals"]["generalist"]["target_slot_rate"]>=t["preference"]["goals"]["generalist"]["target_slot_rate"]+.30 and t["multi"]["goals"]["generalist"]["target_slot_rate"]>=t["fixed"]["goals"]["generalist"]["target_slot_rate"]-.05 for t in f))
    check("全5種：専門目標90到達率90%以上",all(t["multi"]["goals"]["specialist"]["target_slot_rate"]>=.90 for t in f))
    check("全5種：本人が楽しみ優先ならR08と同じ結果",all(t["multi"]["goals"]["enjoyment"]==t["preference"]["goals"]["enjoyment"] for t in f))
    check("全5種：仕事完了差1%以内",all(abs(t["multi"]["activity_counts"]["work"]/t["fixed"]["activity_counts"]["work"]-1)<.01 for t in f))
    check("全5種：余暇機会差2%以内",all(abs(t["multi"]["leisure_count"]/t["fixed"]["leisure_count"]-1)<.02 for t in f))
    result={"scope":"synthetic CPU candidate; no product or W142 receipt qualification by this test","pass":sum(t["pass"] for t in tests),"fail":sum(not t["pass"] for t in tests),"tests":tests}
    jwrite(out/"TEST-RESULTS.json",result)
    print(json.dumps({"pass":result["pass"],"fail":result["fail"],"failed":[x for x in tests if not x["pass"]]},ensure_ascii=False))
    return int(result["fail"]>0)
if __name__=="__main__":raise SystemExit(main())
