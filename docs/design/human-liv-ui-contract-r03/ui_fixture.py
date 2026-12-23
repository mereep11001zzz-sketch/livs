"""Pure presentation-contract fixture, not a game runtime or medical calculation."""
import json, copy
from pathlib import Path

S = {
 "actor_id":"demo-liv-a","world_date":"春 5日","world_time":"08:30",
 "body":{"hp":.96,"stamina":.72,"hunger":.48,"sleepiness":.22,"fatigue":.32,"stress":.21},
 "mind":{"mood":"穏やか","thought":"今日は友達と話したいな","reasons":["よく眠れた","約束がある"],
         "emotions":[{"label":"親しみ","level":.76,"target":"demo-liv-b"},{"label":"緊張","level":.26,"target":"demo-liv-b"}]},
 "relationship":{"target_id":"demo-liv-b","target_name":"ミナ","affection":.71,"trust":.63,"respect":.48,
                 "observations":["笑顔で返事をした"],"impression":"話しやすそう","target_hidden_mood":"不安"},
 "symptoms":[{"region":"R.forearm","label":"右前腕に軽い痛み","severity":"軽い","cause_hidden":"fixture-cause-1"},
             {"region":"L.knee","label":"左膝にこわばり","severity":"軽い","cause_hidden":"fixture-cause-2"}],
 "measurements":[{"kind":"pulse","label":"心拍","value":78,"unit":"回/分","recorded":"春 5日 08:33","method":"測定器","known":True}],
 "internal":{"temperature":37.2,"unknown_diagnosis":"fixture-internal-cause","other_liv_hidden_mood":"不安"},
 "plans":[["08:30","朝食","実行中"],["10:00","図書館","予定"],["14:00","友達と会う","約束"]],
 "life_history":[["春 1日","引っ越した"],["春 3日","料理を教わった"],["春 5日","友達との約束"]],
 "growth":[46,48,47,52,54,53,57],
 "control":"self","danger":False,"skip":{"active":False,"requires_consent":False,"approved":False,"interrupted":False},
 "saved_records":[],
}
def active_sample():
    active=copy.deepcopy(S)
    active["world_time"]="15:20";active["danger"]=True
    active["body"].update(hp=.89,stamina=.58,fatigue=.52)
    active["mind"]["mood"]="集中"
    active["symptoms"][0].update(label="右前腕の痛みが強くなった",severity="要確認")
    active["skip"]["interrupted"]=True
    return active
def view(s, viewer):
    if viewer!=s["actor_id"]:
        return {"actor_id":s["actor_id"],"visible":"外見・発言・観察できた行動のみ"}
    b=s["body"]
    assert all(0<=v<=1 for v in b.values())
    r=s["relationship"]
    symptoms=[{k:t[k] for k in ("region","label","severity")} for t in s["symptoms"]]
    measurements=[{k:t[k] for k in ("kind","label","value","unit","recorded","method")} for t in s["measurements"] if t["known"]]
    return {"date":s["world_date"],"time":s["world_time"],"mode":s["control"],
       "hud":{"hp":b["hp"],"stamina":b["stamina"],"life_compact":s["danger"],"hunger":b["hunger"],"sleepiness":b["sleepiness"],"fatigue":b["fatigue"]},
       "mind":copy.deepcopy(s["mind"]),
       "relation":{k:r[k] for k in ("target_id","target_name","affection","trust","respect","observations","impression")},
       "symptoms":symptoms,"measurements":measurements,"diagnosis":"未確認",
       "plans":copy.deepcopy(s["plans"]),"life_history":copy.deepcopy(s["life_history"]),"growth":list(s["growth"]),
       "skip_allowed":not s["skip"]["interrupted"] and (not s["skip"]["requires_consent"] or s["skip"]["approved"])}
def fixture():
    v=view(S,S["actor_id"])
    cases=[]
    def ck(n,condition):
        cases.append({"id":n,"pass":bool(condition)})
    ck("UI01-HUD", v["hud"]["hp"]==.96 and v["hud"]["stamina"]==.72)
    danger=copy.deepcopy(S);danger["danger"]=True
    vd=view(danger,S["actor_id"])
    ck("UI02-danger",vd["hud"]["life_compact"] and vd["hud"]["hp"]==v["hud"]["hp"])
    ck("UI03-self-mood",v["mind"]["thought"]==S["mind"]["thought"])
    ck("UI04-mixed-emotions",len(v["mind"]["emotions"])==2)
    ck("UI05-no-other-inner", "target_hidden_mood" not in v["relation"])
    ck("UI06-other-view",set(view(S,"demo-liv-b"))=={"actor_id","visible"})
    ck("UI07-regional-side",{x["region"] for x in v["symptoms"]}=={"R.forearm","L.knee"})
    ck("UI08-no-hidden-cause",all("cause_hidden" not in x for x in v["symptoms"]) and v["diagnosis"]=="未確認")
    ck("UI09-measured-only",len(v["measurements"])==1 and v["measurements"][0]["kind"]=="pulse" and "internal" not in v)
    sx=copy.deepcopy(S);sx["measurements"][0]["known"]=False
    ck("UI10-measurement-unavailable",len(view(sx,S["actor_id"])["measurements"])==0)
    ck("UI11-time-stamp",v["measurements"][0]["recorded"]=="春 5日 08:33")
    sx=copy.deepcopy(S);sx["skip"].update(requires_consent=True,approved=False)
    ck("UI12-consent",not view(sx,S["actor_id"])["skip_allowed"])
    sx["skip"]["approved"]=True
    ck("UI13-approved-skip",view(sx,S["actor_id"])["skip_allowed"])
    sx["skip"]["interrupted"]=True
    ck("UI14-interrupt",not view(sx,S["actor_id"])["skip_allowed"])
    sx=copy.deepcopy(S);sx["control"]="delegated"
    ck("UI15-control",view(sx,S["actor_id"])["mode"]=="delegated" and view(sx,S["actor_id"])["hud"]==v["hud"])
    ck("UI16-roundtrip",view(json.loads(json.dumps(S)),S["actor_id"])==v)
    ck("UI17-history",v["life_history"]==S["life_history"] and len(v["growth"])==7)
    ck("UI18-active",view(active_sample(),S["actor_id"])["hud"]["life_compact"] and view(active_sample(),S["actor_id"])["hud"]["hp"]==.89 and not view(active_sample(),S["actor_id"])["skip_allowed"])
    return {"fixture_only":True,"counts":{"passed":sum(c["pass"] for c in cases),"total":len(cases)},"cases":cases,"view":v}
if __name__=="__main__":
    t=fixture(); assert t["counts"]["passed"]==t["counts"]["total"]
    Path("fixture-result.json").write_text(json.dumps(t,ensure_ascii=False,indent=2)+"\n")
    Path("sample-state.json").write_text(json.dumps({"normal":S,"active":active_sample()},ensure_ascii=False,indent=2)+"\n")
    print(t["counts"])
