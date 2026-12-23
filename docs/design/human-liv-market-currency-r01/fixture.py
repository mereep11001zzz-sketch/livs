"""Artificial regional market and currency/payment fixture. No real money or financial services."""
import csv,itertools,random,pathlib,sys,statistics,json,copy
from fractions import Fraction
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs");OUT.mkdir(exist_ok=True,parents=True)
N=32
def market(case,seed):
 rng=random.Random(seed)
 # two fictional sellers in region R, twelve distinct buyers; no price is a real price.
 count=12 if case!="demand_up" else 18
 sellers={"A":{"cost":30,"stock":10,"quality":5,"cash":100},"B":{"cost":32,"stock":10,"quality":5,"cash":100}}
 if case=="cost_up":sellers["A"]["cost"]=45
 if case=="supply_low":sellers["A"]["stock"]=4
 if case=="quality_up":sellers["A"]["quality"]=8
 if case=="no_competition":sellers["B"]["stock"]=0
 if case=="remote_supply":sellers["B"]["stock"]=0 # separate location unless buyer reaches it, unmodeled transport
 # quote is selected by seller. Auto pricing is explicitly a toy heuristic, not a claimed economics model.
 for name,s in sellers.items():
  if not s["stock"]:s["quote"]=None;continue
  comp=sum(1 for k,o in sellers.items() if k!=name and o["stock"]>0)
  s["quote"]=s["cost"]+10+max(0,count-s["stock"])*2+(s["quality"]-5)*2-comp*3
 if case in ("seller_high","seller_high_partial"):sellers["A"]["quote"]=90
 if case=="seller_low":sellers["A"]["quote"]=18
 initial_stock=sum(s["stock"] for s in sellers.values())
 buyers=[{"id":i,"cash":rng.randint(35,95),"value":rng.randint(48,85),"quality_weight":rng.randint(1,4)} for i in range(count)]
 initial_cash=sum(s["cash"] for s in sellers.values())+sum(b["cash"] for b in buyers)
 trade=[]
 for buyer in buyers:
  # some buyers only know one seller; this is observable information, not global omniscience.
  known=["A"] if case in ("partial_information","seller_high_partial") and buyer["id"]%2==0 else ["A","B"]
  available=[]
  for name in known:
   s=sellers[name]
   if s["stock"] and s["quote"]<=buyer["cash"]:
    surplus=buyer["value"]+(s["quality"]-5)*buyer["quality_weight"]-s["quote"]
    if surplus>=0:available.append((surplus,-s["quote"],name))
  if not available:
   trade.append(dict(case=case,seed=seed,buyer=buyer["id"],known="".join(known),choice="-",price=0,quality=0,outcome="no_purchase"));continue
  _,_,name=max(available);s=sellers[name];p=s["quote"]
  buyer["cash"]-=p;s["cash"]+=p;s["stock"]-=1
  trade.append(dict(case=case,seed=seed,buyer=buyer["id"],known="".join(known),choice=name,price=p,quality=s["quality"],outcome="purchase"))
 bought=sum(t["choice"]!="-" for t in trade)
 assert initial_stock==bought+sum(x["stock"] for x in sellers.values())
 assert initial_cash==sum(s["cash"] for s in sellers.values())+sum(b["cash"] for b in buyers)
 assert all(s["stock"]>=0 for s in sellers.values()) and all(b["cash"]>=0 for b in buyers)
 assert all(r["choice"] in r["known"] for r in trade if r["choice"]!="-")
 return dict(case=case,seed=seed,A_quote=sellers["A"]["quote"],A_sold=sum(r["choice"]=="A" for r in trade),A_unsold=sellers["A"]["stock"],B_sold=sum(r["choice"]=="B" for r in trade),units=bought,A_margin=sum(r["price"]-sellers["A"]["cost"] for r in trade if r["choice"]=="A"),avg_price=round(sum(r["price"] for r in trade)/bought,6) if bought else 0),trade
def currency_state():
 return {"balances":{"buyer":{"X":300,"Y":0},"dealer":{"X":400,"Y":500},"seller":{"X":0,"Y":0}},"rev":1,"rate":[3,2],"fees":2,"seen":{}}
def exchange(s,e):
 q=copy.deepcopy(s);id=e["id"];key=json.dumps(e,sort_keys=True)
 if id in s["seen"]:return s,"duplicate" if s["seen"][id]==key else "event_conflict"
 if e["rev"]!=s["rev"] or e["rate"]!=s["rate"]:return s,"stale"
 if not e["consent"]:return s,"no_consent"
 amount=e["amount"]
 if type(amount)!=int or amount<=0:return s,"invalid"
 gross=amount+q["fees"];net=int(Fraction(*q["rate"])*amount)
 if net<=0 or q["balances"]["buyer"]["X"]<gross or q["balances"]["dealer"]["Y"]<net:return s,"funds_or_liquidity"
 q["balances"]["buyer"]["X"]-=gross;q["balances"]["dealer"]["X"]+=gross
 q["balances"]["dealer"]["Y"]-=net;q["balances"]["buyer"]["Y"]+=net;q["seen"][id]=key
 return q,"applied"
def totals(s):return {k:sum(a[k] for a in s["balances"].values()) for k in ["X","Y"]}
def buy_y(s,amount,event_id):
 q=copy.deepcopy(s);key=json.dumps({"kind":"buy_y","amount":amount},sort_keys=True)
 if event_id in s["seen"]:return s,"duplicate" if s["seen"][event_id]==key else "event_conflict"
 if type(amount)!=int or amount<=0:return s,"invalid"
 if q["balances"]["buyer"]["Y"]<amount:return s,"funds"
 q["balances"]["buyer"]["Y"]-=amount;q["balances"]["seller"]["Y"]+=amount;q["seen"][event_id]=key
 return q,"applied"
def cash_purchase(coins,merchant,amount):
 # physical coins with stable IDs and face values; deterministic exact enumeration, no real payment.
 opts=[]
 for n in range(1,len(coins)+1):
  for selected in itertools.combinations(coins,n):
   paid=sum(v for _,v in selected)
   if paid<amount:continue
   for m in range(len(merchant)+1):
    for change in itertools.combinations(merchant,m):
     if sum(v for _,v in change)==paid-amount:
      opts.append((n+m,paid,selected,change))
 if not opts:return coins,merchant,"no_change_or_funds"
 _,_,sel,change=min(opts)
 x=sorted([c for c in coins if c not in sel]+list(change));y=sorted([c for c in merchant if c not in change]+list(sel))
 return x,y,"applied"
def electronic(s,instrument,account_owner,merchant_accepts,network,amount,event_id):
 # fixture uses pre-provisioned identity/permissions, not payment system authentication.
 if instrument["owner"]!=account_owner or not instrument["active"]:return s,"permission"
 if not merchant_accepts or not network:return s,"unavailable"
 return buy_y(s,amount,event_id)
def main():
 cases=["base","cost_up","supply_low","quality_up","demand_up","no_competition","seller_high","seller_low","partial_information","seller_high_partial"]
 runs=[];alltr=[];checks=[];summary=[]
 def check(name,cond):checks.append({"test":name,"passed":bool(cond)})
 for case in cases:
  rs=[]
  for seed in range(8400,8400+N):
   q,rows=market(case,seed);runs.append(q);rs.append(q);alltr+=rows
  summary.append(dict(case=case,seed_count=N,quote_A=rs[0]["A_quote"],sold_A_median=statistics.median(q["A_sold"] for q in rs),unsold_A_median=statistics.median(q["A_unsold"] for q in rs),total_units_median=statistics.median(q["units"] for q in rs),margin_A_median=statistics.median(q["A_margin"] for q in rs),trade_price_median=statistics.median(q["avg_price"] for q in rs)))
 ix={q["case"]:q for q in summary}
 for case in ("cost_up","supply_low","quality_up","demand_up","no_competition"):check(case+" changes proposed quote",ix[case]["quote_A"]>ix["base"]["quote_A"])
 check("free high quote leads to more unsold",ix["seller_high"]["unsold_A_median"]>ix["base"]["unsold_A_median"])
 check("free low quote produces negative margin",ix["seller_low"]["margin_A_median"]<0)
 check("hidden shop not omniscient",all(r["choice"] in r["known"] for r in alltr if r["choice"]!="-"))
 check("partial knowledge reduces alternative purchases",ix["seller_high_partial"]["total_units_median"]<ix["seller_high"]["total_units_median"])
 check("all 320 market runs conserved money and stock",len(runs)==320)
 s=currency_state();trace=[]
 def log(name,result):
  trace.append(dict(event=name,result=result,rev=s["rev"],rate=str(Fraction(*s["rate"])),buyer_X=s["balances"]["buyer"]["X"],buyer_Y=s["balances"]["buyer"]["Y"],dealer_X=s["balances"]["dealer"]["X"],dealer_Y=s["balances"]["dealer"]["Y"],seller_Y=s["balances"]["seller"]["Y"]))
 baseline=totals(s);e=dict(id="FX1",rev=1,rate=[3,2],consent=True,amount=101)
 s,result=exchange(s,e);check("101X -> floor151Y +2X fee",result=="applied" and s["balances"]["buyer"]=={"X":197,"Y":151});log("exchange",result)
 old=copy.deepcopy(s);s,res=exchange(s,e);check("same id duplicate",res=="duplicate" and s==old);log("duplicate",res)
 d=copy.deepcopy(e);d["amount"]=100;s,res=exchange(s,d);check("changed replay rejected",res=="event_conflict" and s==old);log("conflict",res)
 prior_balances=copy.deepcopy(s["balances"]);s["rev"]=2;s["rate"]=[5,4];old=copy.deepcopy(s);check("rate change does not alter balances",s["balances"]==prior_balances)
 s,res=exchange(s,dict(id="FX2",rev=1,rate=[3,2],consent=True,amount=20));check("old quote refused",res=="stale" and s==old);log("stale",res)
 s,res=exchange(s,dict(id="FX3",rev=2,rate=[5,4],consent=False,amount=20));check("no consent",res=="no_consent" and s==old);log("declined",res)
 s,res=exchange(s,dict(id="FX4",rev=2,rate=[5,4],consent=True,amount=20));check("new FX20X ->25Y fee2",res=="applied" and s["balances"]["buyer"]=={"X":175,"Y":176});log("new_quote",res)
 old=copy.deepcopy(s);s,res=exchange(s,dict(id="FX5",rev=2,rate=[5,4],consent=True,amount=2000));check("insufficient buyer",res=="funds_or_liquidity" and s==old);log("insufficient",res)
 poor=copy.deepcopy(s);poor["balances"]["dealer"]["Y"]=1
 pp,res=exchange(poor,dict(id="FX6",rev=2,rate=[5,4],consent=True,amount=20));check("insufficient dealer",res=="funds_or_liquidity" and pp==poor)
 s,res=buy_y(s,60,"PAY1");check("settled local purchase no implicit conversion",res=="applied" and s["balances"]["seller"]["Y"]==60 and s["balances"]["buyer"]["X"]==175);log("purchase",res)
 check("each currency conserved separately",totals(s)==baseline)
 inst={"owner":"buyer","active":True};before=copy.deepcopy(s)
 s,res=electronic(s,inst,"buyer",True,True,20,"PAY2");check("allowed electronic payment",res=="applied" and s["balances"]["buyer"]["Y"]==96);log("electronic",res)
 old=copy.deepcopy(s);s,res=electronic(s,inst,"buyer",True,True,20,"PAY2");check("electronic duplicate",res=="duplicate" and old==s);log("electronic_duplicate",res)
 old=copy.deepcopy(s);s,res=electronic(s,inst,"buyer",True,True,-20,"PAYbad");check("negative electronic amount",res=="invalid" and old==s);log("electronic_invalid",res)
 for name,instr,owner,merchant,network in [("wrong_owner",inst,"other",True,True),("deactivated",{"owner":"buyer","active":False},"buyer",True,True),("merchant_not_accepted",inst,"buyer",False,True),("network_down",inst,"buyer",True,False)]:
  old=copy.deepcopy(s);s,res=electronic(s,instr,owner,merchant,network,20,name);check(name,res in ("permission","unavailable") and old==s);log(name,res)
 coins=[("c1",10),("c2",5),("c3",2)];merchant=[("m1",5),("m2",2)]
 x,y,res=cash_purchase(coins,merchant,8)
 check("cash change physical coins",res=="applied" and sum(v for _,v in x)==9 and sum(v for _,v in y)==15)
 check("same coin IDs preserved",sorted(x+y)==sorted(coins+merchant))
 c,d,res=cash_purchase([("c",10)],[],8);check("no exact change refuses",res=="no_change_or_funds" and c==[("c",10)] and not d)
 check("individual currency totals after card",totals(s)==baseline)
 serial=json.loads(json.dumps(s));e=dict(id="FX7",rev=2,rate=[5,4],consent=True,amount=3)
 check("reload next exchange",exchange(s,e)==exchange(serial,e))
 def write(file,rows):
  with open(OUT/file,"w",newline="") as f:w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
 write("market-summary.csv",summary);write("market-runs.csv",runs);write("market-trades.csv",alltr);write("fx-trace.csv",trace);write("checks.csv",checks)
 (OUT/"final-state.json").write_text(json.dumps(s,sort_keys=True,indent=2))
 print(sum(c["passed"] for c in checks),"/",len(checks));print([c for c in checks if not c["passed"]]);print(*summary,sep="\n")
if __name__=="__main__":main()
