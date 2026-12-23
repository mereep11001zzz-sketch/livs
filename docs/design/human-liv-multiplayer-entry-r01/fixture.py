"""Design-only localhost protocol fixture. No real accounts, game assets or external network."""
import socketserver,socket,threading,itertools,json,pathlib,sys,copy,csv,time
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs");OUT.mkdir(exist_ok=True,parents=True)
PEOPLE={"a":{"family":"F","friend":"G","work":"H"},"b":{"family":"F","friend":"G","work":"H"},"c":{"family":"F","friend":"G","work":"J"},"d":{"family":"F","friend":"G","work":"J"},"e":{"family":"E","friend":"G","work":"H"},"f":{"family":"E","friend":"Q","work":"J"}}
PREF={"P1":["a","b"],"P2":["a"],"P3":["c","d"],"P4":["d","c"]}
def match(pref,rel,occupied=()):
    players=list(pref)
    valid=[]
    for ids in itertools.product(*(pref[p] for p in players)):
        if len(set(ids))!=len(ids) or any(i in occupied or i not in PEOPLE for i in ids):continue
        if rel!="separate" and len({PEOPLE[i][rel] for i in ids})!=1:continue
        valid.append((sum(pref[p].index(i) for p,i in zip(players,ids)),dict(zip(players,ids))))
    return [a for _,a in sorted(valid,key=lambda z:(z[0],tuple(z[1].values())))]
def fresh():
    return {w:{"tick":0,"revision":0,"settings":{"aging":1},"owners":{},"connected":{},"lives":{i:{"autonomous_ticks":0,"assets":100 if w=="W" else 5,"skill":7 if w=="W" else 0} for i in PEOPLE},"proposals":{},"events":{},"history":[]} for w in ["W","X"]}
class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True;daemon_threads=True
    def __init__(self,state):
        self.state=copy.deepcopy(state);self.lock=threading.RLock();super().__init__(("127.0.0.1",0),Handler)
    def step(self,w):
        with self.lock:
            q=self.state[w]
            if not q["connected"]:return "paused"
            q["tick"]+=1
            for i,p in q["owners"].items():
                if p not in q["connected"]:q["lives"][i]["autonomous_ticks"]+=1
            return "advanced"
    def snapshot(self):
        with self.lock:return copy.deepcopy(self.state)
    def dispatch(self,player,w,req):
        with self.lock:
            q=self.state[w];op=req["op"];rid=req.get("id");key=player+":"+rid if rid else None
            body=json.dumps(req,sort_keys=True)
            if key and key in q["events"]:return {"status":"duplicate" if q["events"][key]==body else "event_conflict"}
            res={"status":"applied"}
            if op=="get":
                # Return only own life and common world values, not other private histories.
                ids=[i for i,o in q["owners"].items() if o==player]
                return {"status":"ok","tick":q["tick"],"revision":q["revision"],"settings":q["settings"],"own_lives":{i:q["lives"][i] for i in ids}}
            if op=="advance":return {"status":self.step(w)}
            if op=="claim":
                i=req["liv"]
                if i not in q["lives"]:return {"status":"unknown_liv"}
                if i in q["owners"] and q["owners"][i]!=player:return {"status":"occupied"}
                if any(o==player and k!=i for k,o in q["owners"].items()):return {"status":"already_has_life"}
                if any(p["state"]=="proposed" and i in p["assignments"].values() for p in q["proposals"].values() if p["kind"]=="group"):return {"status":"reserved"}
                q["owners"][i]=player
            elif op=="group":
                if req["proposal"] in q["proposals"]:return {"status":"proposal_conflict"}
                prefs=req["preferences"];rel=req["relation"]
                if player not in prefs or set(prefs)-set(q["connected"]):return {"status":"not_present"}
                if rel not in ("family","friend","work","separate"):return {"status":"invalid"}
                reserved={i for p in q["proposals"].values() if p["kind"]=="group" and p["state"]=="proposed" for i in p["assignments"].values()}
                if any(o in prefs for o in q["owners"].values()):return {"status":"already_has_life"}
                matches=match(prefs,rel,set(q["owners"])|reserved)
                if not matches:return {"status":"no_match"}
                q["proposals"][req["proposal"]]=dict(kind="group",assignments=matches[0],required=sorted(prefs),signed=[],state="proposed")
                res["candidates"]=matches
            elif op=="settings":
                if req["proposal"] in q["proposals"]:return {"status":"proposal_conflict"}
                if player not in q["owners"].values():return {"status":"permission"}
                if req["base"]!=q["revision"]:return {"status":"stale"}
                if req["aging"] not in (1,2,3):return {"status":"invalid"}
                q["proposals"][req["proposal"]]=dict(kind="settings",required=sorted(set(q["owners"].values())),signed=[],state="proposed",base=req["base"],aging=req["aging"])
            elif op=="sign":
                p=q["proposals"].get(req["proposal"])
                if not p or p["state"]!="proposed" or player not in p["required"]:return {"status":"permission_or_state"}
                if p["kind"]=="settings" and (p["base"]!=q["revision"] or p["required"]!=sorted(set(q["owners"].values()))):return {"status":"stale"}
                if player not in p["signed"]:p["signed"].append(player);p["signed"].sort()
                if p["signed"]==p["required"]:
                    if p["kind"]=="group":
                        if any(i in q["owners"] for i in p["assignments"].values()) or any(o in q["owners"].values() for o in p["required"]):p["state"]="cancelled";return {"status":"conflict"}
                        for owner,i in p["assignments"].items():q["owners"][i]=owner
                    else:
                        q["settings"]["aging"]=p["aging"];q["revision"]+=1
                        q["history"].append({"tick":q["tick"],"revision":q["revision"],"setting":copy.deepcopy(q["settings"]),"signed":p["signed"]})
                    p["state"]="accepted";res["status"]="accepted"
                else:res["status"]="pending"
            elif op=="decline":
                p=q["proposals"].get(req["proposal"])
                if not p or p["state"]!="proposed" or player not in p["required"]:return {"status":"permission_or_state"}
                p["state"]="cancelled"
            else:return {"status":"invalid"}
            if key:q["events"][key]=body
            return res
class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        bound=None
        try:
            init=json.loads(self.rfile.readline())
            p=init["player"];w=init["world"]
            # Fictional test token, no real authentication scheme.
            if init.get("token")!="test-"+p or w not in self.server.state:
                self.wfile.write(b'{"status":"invalid"}\n');return
            with self.server.lock:
                if p in self.server.state[w]["connected"]:
                    self.wfile.write(b'{"status":"already_connected"}\n');return
                self.server.state[w]["connected"][p]=True;bound=(p,w)
            self.wfile.write(b'{"status":"connected"}\n')
            for line in self.rfile:
                req=json.loads(line)
                z=self.server.dispatch(p,w,req)
                self.wfile.write(json.dumps(z,sort_keys=True).encode()+b"\n")
        finally:
            if bound:
                p,w=bound
                with self.server.lock:
                    q=self.server.state[w];q["connected"].pop(p,None)
                    for v in q["proposals"].values():
                        if v["state"]=="proposed" and p in v["required"]:v["state"]="cancelled"
class Client:
    def __init__(self,s,p,w,token=None):
        self.sock=socket.create_connection(s.server_address,timeout=3);self.f=self.sock.makefile("rwb");self.start=self.request(player=p,world=w,token=token or "test-"+p)
    def request(self,**x):
        self.f.write(json.dumps(x).encode()+b"\n");self.f.flush();return json.loads(self.f.readline())
    def close(self):self.f.close();self.sock.close()
def launch(state):
    s=Server(state);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();return s,t
def disconnect(s,c,w,p):
    c.close()
    for _ in range(200):
        if p not in s.snapshot()[w]["connected"]:return
        time.sleep(.005)
    raise RuntimeError("disconnect timeout")
def main():
 checks=[];traces=[];groups=[]
 def check(name,expected,actual):checks.append(dict(test=name,expected=str(expected),actual=str(actual),passed=expected==actual))
 def record(label,c,expected,**req):
    z=c.request(**req);check(label,expected,z["status"]);traces.append(dict(test=label,op=req.get("op"),status=z["status"],response=json.dumps(z,sort_keys=True)));return z
 for name,pref,rel,occupied in [("family",PREF,"family",[]),("occupied",PREF,"family",["a"]),("friends",{"P1":["a","e"],"P2":["b","f"]},"friend",[]),("coworkers",{"P1":["a","c"],"P2":["e","d"]},"work",[]),("separate",{"P1":["a","b"],"P2":["a","e"]},"separate",[])]:
    m=match(pref,rel,occupied);groups.append(dict(case=name,relation=rel,available=len(m),best=json.dumps(m[0],sort_keys=True) if m else "none"))
 check("greedy would choose a and block P2",True,PREF["P1"][0]==PREF["P2"][0])
 check("joint matching finds family",{"P1":"b","P2":"a","P3":"c","P4":"d"},match(PREF,"family")[0])
 check("occupied no family match",[],match(PREF,"family",["a"]))
 s,t=launch(fresh());cs={p:Client(s,p,"W") for p in PREF}
 check("four localhost TCP connections",4,len(s.snapshot()["W"]["connected"]))
 z=record("group proposal",cs["P1"],"applied",op="group",id="G1",proposal="group1",preferences=PREF,relation="family")
 check("group proposal no control",{},s.snapshot()["W"]["owners"])
 record("proposal id cannot overwrite",cs["P2"],"proposal_conflict",op="group",id="overwrite",proposal="group1",preferences=PREF,relation="family")
 record("reserved life cannot claim",cs["P1"],"reserved",op="claim",id="premature",liv="a")
 for p in ["P1","P2","P3"]:record("partial_"+p,cs[p],"pending",op="sign",id="approve",proposal="group1")
 check("three of four consent no commit",{},s.snapshot()["W"]["owners"])
 record("fourth consent",cs["P4"],"accepted",op="sign",id="approve",proposal="group1")
 check("matching assigned ownership",{"a":"P2","b":"P1","c":"P3","d":"P4"},s.snapshot()["W"]["owners"])
 record("request replay",cs["P4"],"duplicate",op="sign",id="approve",proposal="group1")
 record("request collision",cs["P4"],"event_conflict",op="sign",id="approve",proposal="wrong")
 record("same world own only",cs["P1"],"ok",op="get")
 check("private life projection",["b"],list(cs["P1"].request(op="get")["own_lives"]))
 # separate world uses separate life records; same simultaneous candidate contention
 x1=Client(s,"P1","X");x2=Client(s,"P2","X")
 record("no family match across incompatible candidates",x1,"no_match",op="group",id="badgroup",proposal="badgroup",preferences={"P1":["a"],"P2":["e"]},relation="family")
 record("new world group reservation",x1,"applied",op="group",id="xgroup",proposal="xgroup",preferences={"P1":["a"],"P2":["b"]},relation="family")
 record("group rejected by one member",x2,"applied",op="decline",id="xdecline",proposal="xgroup")
 check("group decline releases candidates", "cancelled",s.snapshot()["X"]["proposals"]["xgroup"]["state"])
 out=[]
 th=[threading.Thread(target=lambda c,i:out.append(c.request(op="claim",id=i,liv="a")["status"]),args=(x1,"claim1")),threading.Thread(target=lambda c,i:out.append(c.request(op="claim",id=i,liv="a")["status"]),args=(x2,"claim2"))]
 for a in th:a.start()
 for a in th:a.join()
 check("concurrent claim one winner",["applied","occupied"],sorted(out))
 check("separate world assets not copied",5,s.snapshot()["X"]["lives"]["a"]["assets"])
 check("separate world skill not copied",0,s.snapshot()["X"]["lives"]["a"]["skill"])
 # World setting proposal requires all registered world owners in this conservative fixture.
 record("setting proposal",cs["P1"],"applied",op="settings",id="S1",proposal="settingsA",base=0,aging=2)
 record("one sign pending",cs["P1"],"pending",op="sign",id="S1P1",proposal="settingsA")
 check("before consent settings unchanged",1,s.snapshot()["W"]["settings"]["aging"])
 record("decline cancels",cs["P2"],"applied",op="decline",id="reject",proposal="settingsA")
 record("cancelled cannot sign",cs["P3"],"permission_or_state",op="sign",id="late",proposal="settingsA")
 record("setting proposal again",cs["P1"],"applied",op="settings",id="S2",proposal="settingsB",base=0,aging=2)
 for p in ["P1","P2","P3","P4"]:record("setting sign "+p,cs[p],"accepted" if p=="P4" else "pending",op="sign",id="S2sign",proposal="settingsB")
 check("new revision",1,s.snapshot()["W"]["revision"])
 check("setting applied same value",2,cs["P4"].request(op="get")["settings"]["aging"])
 record("old revision refused",cs["P2"],"stale",op="settings",id="old",proposal="settingsC",base=0,aging=3)
 record("advance with four",cs["P1"],"advanced",op="advance")
 disconnect(s,cs["P4"],"W","P4")
 check("remaining players still active",3,len(s.snapshot()["W"]["connected"]))
 check("world step advances", "advanced",s.step("W"))
 check("disconnected own life autonomous tick",1,s.snapshot()["W"]["lives"]["d"]["autonomous_ticks"])
 for p in ["P1","P2","P3"]:disconnect(s,cs[p],"W",p)
 check("empty world paused","paused",s.step("W"))
 check("empty world tick frozen",2,s.snapshot()["W"]["tick"])
 p4=Client(s,"P4","W")
 check("reconnect same life",["d"],list(p4.request(op="get")["own_lives"]))
 check("reconnect retains autonomous record",1,p4.request(op="get")["own_lives"]["d"]["autonomous_ticks"])
 record("proposal before disconnect",p4,"applied",op="settings",id="S3",proposal="settingsD",base=1,aging=3)
 disconnect(s,p4,"W","P4")
 check("disconnect cancels pending proposal", "cancelled",s.snapshot()["W"]["proposals"]["settingsD"]["state"])
 disconnect(s,x1,"X","P1");disconnect(s,x2,"X","P2")
 snap=s.snapshot();s.shutdown();s.server_close();t.join(timeout=3)
 persisted=json.loads(json.dumps(snap,sort_keys=True))
 s2,t2=launch(persisted);p1=Client(s2,"P1","W")
 check("reload own life",["b"],list(p1.request(op="get")["own_lives"]))
 check("reload same world tick",2,p1.request(op="get")["tick"])
 check("reload same setting",2,p1.request(op="get")["settings"]["aging"])
 check("reload prior request remains duplicate","duplicate",p1.request(op="sign",id="S2sign",proposal="settingsB")["status"])
 disconnect(s2,p1,"W","P1");check("logical copy identical after reconnect cycle",persisted,s2.snapshot());s2.shutdown();s2.server_close();t2.join(timeout=3)
 # independent runs may have either race winner in X; record summary without exact identity expectation.
 for q in checks:
    if q["test"]=="logical copy identical after reconnect cycle":q.update(expected="same state",actual="same state" if q["passed"] else "different")
 def write(file,rows):
  with open(OUT/file,"w",newline="") as f:w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
 write("checks.csv",checks);write("network-trace.csv",traces);write("group-matches.csv",groups)
 (OUT/"world-snapshot.json").write_text(json.dumps(persisted,sort_keys=True,indent=2))
 print(sum(q["passed"] for q in checks),"/",len(checks));print([q for q in checks if not q["passed"]])
if __name__=="__main__":main()
