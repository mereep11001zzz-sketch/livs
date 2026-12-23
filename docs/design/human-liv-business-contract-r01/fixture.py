"""Original artificial work contract and business goods/ledger test, no external transactions."""
import copy,csv,json,pathlib,sys,hashlib
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs");OUT.mkdir(parents=True,exist_ok=True)
def wage_offer(work,skill,demand,available):
    # arbitrary fixture-only bounds; not adopted economic model
    low=work*10+skill*2+demand*5
    return (low,min(low+30,available)) if available>=low else None
def initial():
    return dict(cash={"A":100,"B":120,"company":500,"supplier":800,"customer":400,"escrow":0},
       wood={"company":6,"supplier":12,"consumed":0},goods={"company":0,"customer":0},
       equipment={"company":True},actors={"A":{"skill":4,"credential":True,"portfolio":["sample_A"]},"B":{"skill":2,"credential":False,"portfolio":["sample_B"]}},
       job={"id":"J","rev":0,"skill_min":3,"credential":True,"work":10,"demand":3,"open":True},
       proposals={},contracts={},events={},delegation={"manager":{"active":True,"rev":1,"purchase_cap":40}},tick=0)
def money(s,src,dst,n):
    if type(n)!=int or n<=0 or s["cash"][src]<n:raise ValueError("funds")
    s["cash"][src]-=n;s["cash"][dst]+=n
def invariant(s):
    return sum(s["cash"].values())==1920 and min(s["cash"].values())>=0 and sum(s["wood"].values())==18 and min(s["wood"].values())>=0 and (s["goods"]["company"]+s["goods"]["customer"])*2==s["wood"]["consumed"] and min(s["goods"].values())>=0 and s["cash"]["escrow"]==sum(c["pay"] for c in s["contracts"].values() if c["status"] in ("active","done"))
def apply(s,event):
    # all steps in this fixture are atomic copy-validate-commit; not a storage/network transaction
    eid=event["id"];canonical=json.dumps(event,sort_keys=True,separators=(",",":"))
    if eid in s["events"]: return s,("duplicate" if s["events"][eid]==canonical else "event_conflict")
    q=copy.deepcopy(s);kind=event["kind"]; actor=event.get("actor")
    try:
        if kind=="propose":
            j=q["job"]; p=q["actors"].get(event.get("candidate"))
            if actor!="company" or not j["open"] or event["rev"]!=j["rev"]:return s,"stale_or_unavailable"
            if not p or p["skill"]<j["skill_min"] or (j["credential"] and not p["credential"]):return s,"requirements_unmet"
            band=wage_offer(j["work"],p["skill"],j["demand"],q["cash"]["company"])
            if not band:return s,"funds"
            if type(event["pay"])!=int or not band[0]<=event["pay"]<=band[1]:return s,"outside_offer_band"
            q["proposals"][eid]=dict(candidate=event["candidate"],pay=event["pay"],rev=j["rev"],signed=["company"],state="proposed")
        elif kind=="counter":
            p=q["proposals"].get(event["proposal"])
            if not p or actor!=p["candidate"] or p["state"]!="proposed":return s,"not_authorized"
            if p["rev"]!=q["job"]["rev"] or not q["job"]["open"]:return s,"stale_or_unavailable"
            if type(event["pay"])!=int or event["pay"]<=0:return s,"invalid"
            # counter proposal is not consent to old terms; no obligation until both approve
            p.update(pay=event["pay"],signed=[actor],state="countered")
        elif kind=="decline":
            p=q["proposals"].get(event["proposal"])
            if not p or actor not in ("company",p["candidate"]) or p["state"] not in ("proposed","countered"):return s,"not_authorized"
            p["state"]="declined"
        elif kind=="sign":
            p=q["proposals"].get(event["proposal"])
            if not p or actor not in ("company",p["candidate"]) or p["state"] not in ("proposed","countered"):return s,"not_authorized"
            if p["rev"]!=q["job"]["rev"] or not q["job"]["open"]:return s,"stale_or_unavailable"
            if event["pay"]!=p["pay"]:return s,"stale_terms"
            if actor not in p["signed"]:p["signed"].append(actor)
            if set(p["signed"])=={"company",p["candidate"]}:
                j=q["job"]; pp=q["actors"][p["candidate"]]
                band=wage_offer(j["work"],pp["skill"],j["demand"],q["cash"]["company"])
                if not band or p["pay"]>band[1]:return s,"funds_or_limit"
                money(q,"company","escrow",p["pay"])
                p["state"]="accepted";j["open"]=False;j["rev"]+=1
                q["contracts"][event["proposal"]]=dict(worker=p["candidate"],pay=p["pay"],work=0,status="active")
        elif kind=="work":
            c=q["contracts"].get(event["contract"])
            if not c or actor!=c["worker"] or c["status"]!="active":return s,"contract_not_active"
            units=event["units"]
            if type(units)!=int or not 1<=units<=3:return s,"invalid"
            if not q["equipment"]["company"] or q["wood"]["company"]<2*units:return s,"resources"
            if c["work"]+units>3:return s,"quota"
            q["wood"]["company"]-=2*units;q["wood"]["consumed"]+=2*units
            q["goods"]["company"]+=units;c["work"]+=units
            if c["work"]==3:c["status"]="done"
        elif kind=="settle":
            c=q["contracts"].get(event["contract"])
            if actor!="company" or not c or c["status"]!="done":return s,"not_payable"
            money(q,"escrow",c["worker"],c["pay"]);c["status"]="paid"
        elif kind=="buy_material":
            count=event["count"]; cost=event["cost"]
            if type(count)!=int or count<=0 or type(cost)!=int or cost<=0:return s,"invalid"
            if actor!="company":
                d=q["delegation"].get(actor)
                if not d or not d["active"] or d["rev"]!=event["rev"]:return s,"permission"
                if cost>d["purchase_cap"]:return s,"over_cap"
                d["purchase_cap"]-=cost # cumulative cap for this grant
            if q["wood"]["supplier"]<count:return s,"stock"
            money(q,"company","supplier",cost);q["wood"]["supplier"]-=count;q["wood"]["company"]+=count
        elif kind=="revoke":
            if actor!="company":return s,"permission"
            d=q["delegation"].get(event["delegate"])
            if not d or d["rev"]!=event["rev"]:return s,"stale"
            d["active"]=False;d["rev"]+=1
        elif kind=="sale":
            # This test uses an agreed quote (no market/price model). Consent inputs are artificial.
            if actor!="company" or not event["customer_consent"]:return s,"no_agreement"
            n=event["count"];price=event["total"]
            if type(n)!=int or n<=0 or type(price)!=int or price<=0:return s,"invalid"
            if q["goods"]["company"]<n:return s,"stock"
            money(q,"customer","company",price);q["goods"]["company"]-=n;q["goods"]["customer"]+=n
        else:return s,"unknown"
    except ValueError:return s,"funds"
    q["events"][eid]=canonical
    if not invariant(q):raise AssertionError("broken conservation")
    return q,"applied"
def main():
 s=initial();checks=[];trace=[]
 def check(n,expected,actual):checks.append(dict(test=n,expected=str(expected),actual=str(actual),passed=expected==actual))
 def run(id,kind,expected="applied",**kw):
    nonlocal s
    ev={"id":id,"kind":kind,**kw}
    before=json.dumps(s,sort_keys=True);s,out=apply(s,ev);check(id,expected,out)
    if out!="applied":check(id+" no state mutation",before,json.dumps(s,sort_keys=True))
    trace.append(dict(event=id,kind=kind,outcome=out,company=s["cash"]["company"],worker_A=s["cash"]["A"],escrow=s["cash"]["escrow"],material=s["wood"]["company"],goods=s["goods"]["company"],employer_job_open=s["job"]["open"]))
 check("initial_conservation",True,invariant(s))
 # independently vary inputs; don't interpret fictional bands as wages.
 bands=[]
 for name,w,skill,demand,cap in [("base",10,4,3,500),("higher_skill",10,6,3,500),("higher_demand",10,4,5,500),("higher_work",12,4,3,500),("funds_limit",10,4,3,130),("insufficient",10,4,3,50)]:
    x=wage_offer(w,skill,demand,cap);bands.append(dict(case=name,work=w,skill=skill,demand=demand,funds=cap,min_offer=x[0] if x else "",max_offer=x[1] if x else ""))
 check("same_work_more_skill",True,bands[1]["min_offer"]>bands[0]["min_offer"])
 check("same_skill_more_demand",True,bands[2]["min_offer"]>bands[0]["min_offer"])
 check("same_skill_more_work",True,bands[3]["min_offer"]>bands[0]["min_offer"])
 check("funds_limit",130,bands[4]["max_offer"])
 check("no_offer_if_insufficient","",bands[5]["min_offer"])
 run("bad_qualification","propose","requirements_unmet",actor="company",candidate="B",rev=0,pay=130)
 run("P1","propose",actor="company",candidate="A",rev=0,pay=130)
 run("P_high","propose",actor="company",candidate="A",rev=0,pay=130)
 run("counter_high","counter",actor="A",proposal="P_high",pay=200)
 run("counter_reject_limit","sign","funds_or_limit",actor="company",proposal="P_high",pay=200)
 run("P3","propose",actor="company",candidate="A",rev=0,pay=135)
 check("offer_does_not_create_job",0,len(s["contracts"]))
 run("counter","counter",actor="A",proposal="P1",pay=145)
 check("counter_does_not_create_job",0,len(s["contracts"]))
 run("stale_terms","sign","stale_terms",actor="company",proposal="P1",pay=130)
 run("P2","propose",actor="company",candidate="A",rev=0,pay=130)
 run("decline","decline",actor="A",proposal="P2")
 run("declined_sign","sign","not_authorized",actor="company",proposal="P2",pay=130)
 run("sign","sign",actor="company",proposal="P1",pay=145)
 check("agreed_reserves_cash",145,s["cash"]["escrow"])
 run("stale_open_offer","sign","stale_or_unavailable",actor="A",proposal="P3",pay=135)
 failed_equipment=copy.deepcopy(s);failed_equipment["equipment"]["company"]=False
 got,result=apply(failed_equipment,{"id":"equipment_test","kind":"work","actor":"A","contract":"P1","units":1})
 check("equipment_failure","resources",result);check("equipment_failure_no_mutation",True,got==failed_equipment)
 skillonly=copy.deepcopy(initial());skillonly["actors"]["B"]["credential"]=True
 _,res=apply(skillonly,{"id":"skillonly","kind":"propose","actor":"company","candidate":"B","rev":0,"pay":130});check("skill_only_insufficient","requirements_unmet",res)
 credonly=copy.deepcopy(initial());credonly["actors"]["B"]["skill"]=4
 _,res=apply(credonly,{"id":"credonly","kind":"propose","actor":"company","candidate":"B","rev":0,"pay":130});check("credential_only_insufficient","requirements_unmet",res)
 run("sign","sign","duplicate",actor="company",proposal="P1",pay=145)
 run("sign","sign","event_conflict",actor="company",proposal="P1",pay=140)
 run("early_pay","settle","not_payable",actor="company",contract="P1")
 run("wrong_worker","work","contract_not_active",actor="B",contract="P1",units=1)
 run("produce2","work",actor="A",contract="P1",units=2)
 run("quota","work","resources",actor="A",contract="P1",units=2)
 run("produce1","work",actor="A",contract="P1",units=1)
 check("only_completed_goods",3,s["goods"]["company"])
 run("pay","settle",actor="company",contract="P1")
 check("actual_worker_paid_once",245,s["cash"]["A"])
 run("pay","settle","duplicate",actor="company",contract="P1")
 run("second_pay_id","settle","not_payable",actor="company",contract="P1")
 run("no_sale_agreement","sale","no_agreement",actor="company",count=1,total=80,customer_consent=False)
 run("stock_fail","sale","stock",actor="company",count=4,total=200,customer_consent=True)
 run("sale","sale",actor="company",count=2,total=160,customer_consent=True)
 run("delegate_purchase","buy_material",actor="manager",count=2,cost=25,rev=1)
 run("over_delegation","buy_material","over_cap",actor="manager",count=2,cost=20,rev=1)
 run("unauthorized","buy_material","permission",actor="B",count=1,cost=10,rev=1)
 run("revoke","revoke",actor="company",delegate="manager",rev=1)
 run("revoked_purchase","buy_material","permission",actor="manager",count=1,cost=10,rev=1)
 check("final_currency_material_conservation",True,invariant(s))
 check("final_company_cash",490,s["cash"]["company"])
 check("final_company_goods",1,s["goods"]["company"])
 check("final_company_material",2,s["wood"]["company"])
 snapshot=json.dumps(s,sort_keys=True)
 reloaded=json.loads(snapshot)
 e={"id":"later_sale","kind":"sale","actor":"company","count":1,"total":75,"customer_consent":True}
 ns,res=apply(s,e);ns2,res2=apply(reloaded,e)
 check("reload_next_event_equal",True,ns==ns2 and res==res2)
 def write(f,rows):
    with open(OUT/f,"w",newline="") as ff:w=csv.DictWriter(ff,rows[0].keys());w.writeheader();w.writerows(rows)
 # compact mutation verification after actual comparison
 for x in checks:
    if "no state mutation" in x["test"]:x.update(expected="same state",actual="same state" if x["passed"] else "changed state")
 write("offers.csv",bands);write("trace.csv",trace);write("checks.csv",checks)
 (OUT/"final-state.json").write_text(json.dumps(s,sort_keys=True,indent=2))
 print(sum(c["passed"] for c in checks),"/",len(checks));print([c for c in checks if not c["passed"]]);print(s["cash"],s["goods"],s["wood"])
if __name__=="__main__":main()
