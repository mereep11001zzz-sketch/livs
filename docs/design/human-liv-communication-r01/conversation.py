"""Artificial world-language routing, permission and knowledge interface.
No real speech recognition, translation, HRTF, model inference, microphone, network.
"""
import json,copy,math
from pathlib import Path
P=Path(__file__).parent
TOKENS=[{"form":"luma","meaning":"水"},{"form":"tava","meaning":"持ってきて"},{"form":"seni","meaning":"あとで"}]
E={"id":"speech-01","world":"w1","speaker":"A","pos":[0,0,0],"voice_level":1.0,"language":"fixture-lang","tokens":TOKENS,"input_kind":"text","claim":{"subject":"cup-1","property":"contents","value":"water","world_verified":False},"hidden_speaker_memory":"do not project"}
L={"id":"B","world":"w1","pos":[1,0,0],"hearing":1.0,"lexicon":{"fixture-lang":{"luma":"水"}},"received":[],"learned":[],"beliefs":[]}
def route(e,l,medium,occlusion=1.0,channel=None):
 # Artificial unitless gate, not physical dB / real audibility.
 if e["world"]!=l["world"]:return {"status":"unavailable","audibility":0}
 if medium=="proximity":
  dist=math.dist(e["pos"],l["pos"]);a=e["voice_level"]*l["hearing"]*occlusion/max(1,dist)
  return {"status":"heard" if a>=.1 else "not_heard","audibility":a}
 if medium=="device":
  allowed=channel and channel.get("active") and channel.get("endpoints")==[e["speaker"],l["id"]]
  return {"status":"heard" if allowed else "unavailable","audibility":l["hearing"] if allowed else 0}
 return {"status":"unavailable","audibility":0}
def project(e,l,r,translated=False,authorized_translation=False):
 if r["status"]!="heard":return {"status":r["status"],"heard":[],"understood":[],"translation":[]}
 lex=l["lexicon"].get(e["language"],{})
 heard=[t["form"] for t in e["tokens"]]
 recognized=[{"form":t["form"],"meaning":lex.get(t["form"]),"status":"known" if t["form"] in lex else "unknown"} for t in e["tokens"]]
 out={"status":"heard","event_id":e["id"],"speaker":e["speaker"],"language":e["language"],"heard":heard,"understood":recognized,"translation":[]}
 if translated and authorized_translation:
  out["translation"]=[{"form":t["form"],"meaning":t["meaning"],"source":"fixture-device","status":"translation"} for t in e["tokens"]]
 return out
def hear_and_record(e,l,p):
 if p["status"]!="heard" or p["event_id"] in l["received"]:return False
 l["received"].append(p["event_id"])
 # Claim is a speaker's statement, not a verified world fact. Only after speaker meaning understood.
 if all(t["status"]=="known" for t in p["understood"]):
  l["beliefs"].append({"subject":e["claim"]["subject"],"property":e["claim"]["property"],"value":e["claim"]["value"],"source":e["speaker"],"status":"reported_unverified","event_id":e["id"]})
 return True
def learn(l,language,token,meaning,teaching_event,confirmed):
 if not confirmed or teaching_event in l["learned"]:return False
 l["lexicon"].setdefault(language,{})[token]=meaning;l["learned"].append(teaching_event);return True
def model_context(l,projection):
 # Only projected knowledge; no raw world or private speaker memory, no unlearned translation.
 return {"listener_id":l["id"],"understood":copy.deepcopy(projection["understood"]),"translation":copy.deepcopy(projection["translation"]),"beliefs":copy.deepcopy(l["beliefs"]),"allowed_actions":["reply","ask_clarify","request_world_action"]}
def validate_proposal(ctx,p):
 if p.get("action") not in ctx["allowed_actions"]:return False
 # A dialogue candidate cannot itself mutate the world. Claims can be only reported/inferred with sources.
 if "world_update" in p or "give_item" in p:return False
 if p.get("claim_status")=="verified_world_fact":return False
 return True
def run():
 tests=[]
 def ck(n,b):tests.append({"id":n,"pass":bool(b)})
 l=copy.deepcopy(L);e=copy.deepcopy(E);r=route(e,l,"proximity")
 p=project(e,l,r);ck("CO01_near",r["status"]=="heard")
 ck("CO02_partial",len([x for x in p["understood"] if x["status"]=="known"])==1 and [x["meaning"] for x in p["understood"]]==["水",None,None])
 ck("CO03_no_hidden", "hidden_speaker_memory" not in p and all(t["meaning"] is None for t in p["understood"] if t["status"]=="unknown"))
 r2=route(e,l,"proximity",occlusion=.05);ck("CO04_occlusion",r2["status"]=="not_heard")
 ck("CO05_no_subtitle_leak",project(e,l,r2)["heard"]==[])
 f=copy.deepcopy(l);f["pos"]=[20,0,0];ck("CO06_far",route(e,f,"proximity")["status"]=="not_heard")
 f=copy.deepcopy(l);f["hearing"]=.05;ck("CO07_sense_difference",route(e,f,"proximity")["status"]=="not_heard")
 f["world"]="different";ck("CO08_world",route(e,f,"proximity")["status"]=="unavailable")
 c={"active":True,"endpoints":["A","B"]};far=copy.deepcopy(l);far["pos"]=[20,0,0]
 ck("CO09_device_permission",route(e,far,"device",channel=c)["status"]=="heard")
 ck("CO10_wrong_endpoint",route(e,far,"device",channel={"active":True,"endpoints":["A","C"]})["status"]=="unavailable")
 ck("CO11_disabled_device",route(e,far,"device",channel={"active":False,"endpoints":["A","B"]})["status"]=="unavailable")
 ck("CO12_translation_not_free",project(e,l,r,True,False)["translation"]==[])
 tr=project(e,l,r,True,True);ck("CO13_translation_label",len(tr["translation"])==3 and all(t["status"]=="translation" for t in tr["translation"]))
 ck("CO14_translation_no_skill",len(l["lexicon"]["fixture-lang"])==1)
 ck("CO15_heard_not_world_truth",hear_and_record(e,l,p) and not l["beliefs"])
 ck("CO16_event_duplicate",not hear_and_record(e,l,p))
 ck("CO17_unconfirmed_no_learning",not learn(l,"fixture-lang","tava","持ってきて","teaching-a",False))
 ck("CO18_learning",learn(l,"fixture-lang","tava","持ってきて","teaching-a",True))
 ck("CO19_learning_once",not learn(l,"fixture-lang","tava","wrong","teaching-a",True))
 ck("CO20_improved_understanding",len([x for x in project(e,l,r)["understood"] if x["status"]=="known"])==2)
 learn(l,"fixture-lang","seni","あとで","teaching-b",True);e["id"]="speech-02"
 pp=project(e,l,r);hear_and_record(e,l,pp);ck("CO21_report_not_verified",l["beliefs"][0]["status"]=="reported_unverified")
 ctx=model_context(l,pp);ck("CO22_context_scoped","hidden_speaker_memory" not in json.dumps(ctx) and "world_verified" not in json.dumps(ctx))
 ck("CO23_candidate_world_mutation_rejected",not validate_proposal(ctx,{"action":"reply","world_update":True}))
 ck("CO24_unknown_action",not validate_proposal(ctx,{"action":"grant_item"}))
 ck("CO25_unverified_claim",not validate_proposal(ctx,{"action":"reply","claim_status":"verified_world_fact"}))
 ck("CO26_clarify_allowed",validate_proposal(ctx,{"action":"ask_clarify"}))
 e2=copy.deepcopy(e);e2["input_kind"]="voice";ck("CO27_same_world_rules",route(e2,l,"proximity")==route(e,l,"proximity"))
 ck("CO28_roundtrip",json.loads(json.dumps(l))==l)
 return {"scope":"artificial permission, visibility, knowledge and dialogue proposal checks; not acoustics/ASR/LLM/real translation", "original":p,"translation_example":tr,"learned":pp,"tests":tests,"passed":sum(t["pass"] for t in tests),"total":len(tests)}
if __name__=="__main__":
 o=run();assert o["passed"]==o["total"];(P/'conversation-result.json').write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n");print(o["passed"],o["total"])
