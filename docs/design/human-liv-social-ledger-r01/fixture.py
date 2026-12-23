"""Design-only household budget experiment. Fictional integer currency, no real payment."""
import sqlite3, pathlib, sys, json, csv, subprocess, os, concurrent.futures
HERE=pathlib.Path(__file__).resolve().parent
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "outputs").resolve()
def connect(path):
    c=sqlite3.connect(path,timeout=8,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=8000")
    c.execute("PRAGMA synchronous=FULL")
    return c
def init(path):
    path.unlink(missing_ok=True); c=connect(path);c.execute("PRAGMA journal_mode=DELETE"); c.executescript((HERE/"schema.sql").read_text())
    c.executemany("INSERT INTO actor VALUES (?,?)",[("a","W"),("b","W"),("other","W"),("shopowner","W"),("boss","W"),("newlife","W"),("remote","X")])
    c.executemany("INSERT INTO account(id,world,kind,owner,opening,balance) VALUES (?,?,?,?,?,?)",[
      ("a-wallet","W","personal","a",1000,1000),("b-wallet","W","personal","b",800,800),("joint","W","joint",None,0,0),
      ("shop","W","business","shopowner",3000,3000),("work","W","business","boss",5000,5000),
      ("new-wallet","W","personal","newlife",0,0),("remote-wallet","X","personal","remote",900,900)])
    c.executemany("INSERT INTO member VALUES (?,?,?)",[("joint","a",100),("joint","b",100)])
    c.close()
def balance(c,id):return c.execute("SELECT balance FROM account WHERE id=?",(id,)).fetchone()[0]
def snapshot(c): return [tuple(r) for r in c.execute("SELECT id,balance,rev,frozen FROM account ORDER BY id")]
def transfer(path,id,actor,src,dst,amount,rev,tick,crash=False):
    c=connect(path);c.execute("BEGIN IMMEDIATE")
    def reject(reason): c.rollback();c.close();return reason
    try:
        if type(amount) is not int or not 0<amount<=10**9 or src==dst or tick<0:return reject("invalid")
        p=c.execute("SELECT actor_id,src,dst,amount,rev,tick FROM event WHERE id=?",(id,)).fetchone()
        if p:return reject("duplicate" if tuple(p)==(actor,src,dst,amount,rev,tick) else "event_conflict")
        s=c.execute("SELECT * FROM account WHERE id=?",(src,)).fetchone();d=c.execute("SELECT * FROM account WHERE id=?",(dst,)).fetchone()
        a=c.execute("SELECT * FROM actor WHERE id=?",(actor,)).fetchone()
        if not s or not d or not a or s["world"]!=d["world"] or a["world"]!=s["world"]:return reject("world_or_account")
        if s["frozen"] or d["frozen"]:return reject("frozen")
        if s["kind"]=="joint":
            if s["rev"]!=rev:return reject("stale")
            m=c.execute("SELECT limit_minor FROM member WHERE account_id=? AND actor_id=?",(src,actor)).fetchone()
            if not m:return reject("no_permission")
            if amount>m[0]:return reject("over_limit")
        elif s["owner"]!=actor:return reject("no_permission")
        if s["balance"]<amount:return reject("insufficient")
        c.execute("INSERT INTO event VALUES (?,?,?,?,?,?,?)",(id,actor,src,dst,amount,rev,tick))
        c.execute("UPDATE account SET balance=balance-? WHERE id=?",(amount,src))
        if crash: os._exit(71) # process termination before second side and commit
        c.execute("UPDATE account SET balance=balance+? WHERE id=?",(amount,dst))
        c.executemany("INSERT INTO posting VALUES (?,?,?)",[(id,src,-amount),(id,dst,amount)])
        c.commit();c.close();return "applied"
    except BaseException:
        c.rollback();c.close();raise
def propose(c,id,base,a,b):c.execute("INSERT INTO proposal(id,account_id,base_rev,limit_a,limit_b) VALUES (?,'joint',?,?,?)",(id,base,a,b))
def sign(c,id,actor): 
    if not c.execute("SELECT 1 FROM member WHERE account_id='joint' AND actor_id=?",(actor,)).fetchone():return "no_permission"
    if not c.execute("SELECT 1 FROM proposal WHERE id=? AND status='pending'",(id,)).fetchone():return "not_pending"
    c.execute("INSERT OR IGNORE INTO consent VALUES (?,?)",(id,actor));return "signed"
def apply(c,id):
    c.execute("BEGIN IMMEDIATE")
    p=c.execute("SELECT * FROM proposal WHERE id=?",(id,)).fetchone()
    if p["status"]!="pending": c.rollback();return "not_pending"
    rev=c.execute("SELECT rev FROM account WHERE id='joint'").fetchone()[0]
    if rev!=p["base_rev"]:c.rollback();return "stale"
    if not all(c.execute("SELECT 1 FROM consent WHERE proposal_id=? AND actor_id=?",(id,a)).fetchone() for a in ("a","b")): c.rollback();return "await_consent"
    for a,k in [("a","limit_a"),("b","limit_b")]:c.execute("UPDATE member SET limit_minor=? WHERE account_id='joint' AND actor_id=?",(p[k],a))
    c.execute("UPDATE account SET rev=rev+1 WHERE id='joint'");c.execute("UPDATE proposal SET status='applied' WHERE id=?",(id,));c.commit();return "applied"
def visible_accounts(c,actor):
    return [r[0] for r in c.execute("SELECT id FROM account WHERE world=(SELECT world FROM actor WHERE id=?) AND (owner=? OR EXISTS(SELECT 1 FROM member WHERE member.account_id=account.id AND member.actor_id=?)) ORDER BY id",(actor,actor,actor))]
def invariant(c):
    return (c.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not c.execute("PRAGMA foreign_key_check").fetchall()
    and not c.execute("SELECT event_id FROM posting GROUP BY event_id HAVING COUNT(*)<>2 OR SUM(delta)<>0").fetchall()
    and not c.execute("SELECT id FROM event WHERE (SELECT COUNT(*) FROM posting WHERE event_id=event.id)<>2").fetchall()
    and not c.execute("SELECT id FROM account WHERE balance<>opening+COALESCE((SELECT SUM(delta) FROM posting WHERE account_id=account.id),0)").fetchall()
    and c.execute("SELECT SUM(balance) FROM account").fetchone()[0]==c.execute("SELECT SUM(opening) FROM account").fetchone()[0])
def main():
    OUT.mkdir(exist_ok=True,parents=True);path=OUT/"household.sqlite";init(path);c=connect(path)
    checks=[];actions=[]
    def check(n,expected,actual): checks.append({"test":n,"expected":str(expected),"actual":str(actual),"passed":actual==expected})
    def t(id,actor,src,dst,amount,rev=0,tick=1,expect="applied"):
        result=transfer(path,id,actor,src,dst,amount,rev,tick)
        actions.append(dict(id=id,actor=actor,src=src,dst=dst,amount=amount,rev=rev,tick=tick,outcome=result))
        check(id,expect,result)
    check("initial_private_wallets",("1000","800","0"),tuple(str(balance(c,k)) for k in ("a-wallet","b-wallet","joint")))
    t("deposit-a","a","a-wallet","joint",300)
    t("deposit-b","b","b-wallet","joint",200)
    t("unapproved-partner-wallet","b","a-wallet","shop",20,expect="no_permission")
    t("nonmember","other","joint","shop",20,expect="no_permission")
    t("over_initial_limit","a","joint","shop",120,expect="over_limit")
    propose(c,"change",0,200,120);propose(c,"stale-proposal",0,300,300)
    check("nonmember_cannot_consent","no_permission",sign(c,"change","other"))
    check("a_sign","signed",sign(c,"change","a"))
    check("one_signature_not_enough","await_consent",apply(c,"change"))
    check("b_sign","signed",sign(c,"change","b"))
    check("two_signatures_apply","applied",apply(c,"change"))
    check("agreement_revision",1,c.execute("SELECT rev FROM account WHERE id='joint'").fetchone()[0])
    check("old_agreement_rejected","stale",apply(c,"stale-proposal"))
    t("stale-request","a","joint","shop",50,rev=0,expect="stale")
    t("shared-food","a","joint","shop",160,rev=1,tick=2)
    t("shared-food","a","joint","shop",160,rev=1,tick=2,expect="duplicate")
    t("shared-food","a","joint","shop",150,rev=1,tick=2,expect="event_conflict")
    t("personal-purchase","b","b-wallet","shop",100,tick=2)
    t("earned-wage","boss","work","a-wallet",450,tick=3)
    t("amount-invalid","a","a-wallet","shop",-5,expect="invalid")
    t("world-jump","a","a-wallet","remote-wallet",40,expect="world_or_account")
    t("new-life-no-claim","newlife","a-wallet","shop",50,expect="no_permission")
    t("insufficient","b","b-wallet","shop",9999,expect="insufficient")
    check("joint_before_race",340,balance(c,"joint"))
    # independent subprocesses; either may win; exact balances and counts must match.
    cmd=[sys.executable,str(HERE/"fixture.py"),str(OUT),"worker"]
    # Two A-initiated requests of 200; each valid alone, jointly exceeds the balance.
    a=subprocess.Popen(cmd+["race-1"],stdout=subprocess.PIPE,text=True);b=subprocess.Popen(cmd+["race-2"],stdout=subprocess.PIPE,text=True)
    rr=sorted([a.communicate(timeout=10)[0].strip(),b.communicate(timeout=10)[0].strip()])
    check("simultaneous_transactions",["applied","insufficient"],rr)
    check("joint_after_race",140,balance(c,"joint"))
    before=snapshot(c)
    crash=subprocess.run(cmd+["crash"],capture_output=True)
    check("process_terminated_before_commit",71,crash.returncode)
    c.close();c=connect(path)
    check("interrupted_transfer_rolled_back",before,snapshot(c))
    check("no_partial_event",0,c.execute("SELECT count(*) FROM event WHERE id='crash'").fetchone()[0])
    check("balanced_and_integrity",True,invariant(c))
    # separation: fixture freezes only joint fund pending agreed settlement, not confiscation.
    c.execute("BEGIN IMMEDIATE");c.execute("UPDATE account SET frozen=1,rev=rev+1 WHERE id='joint'");c.commit()
    t("separation-pending","a","joint","shop",30,rev=2,tick=4,expect="frozen")
    check("private_a_unchanged_by_freeze",1150,balance(c,"a-wallet"))
    check("private_b_unchanged_by_freeze",500,balance(c,"b-wallet"))
    check("final_invariant",True,invariant(c))
    check("a_sees_only_own_and_joint",["a-wallet","joint"],visible_accounts(c,"a"))
    check("b_sees_only_own_and_joint",["b-wallet","joint"],visible_accounts(c,"b"))
    check("new_life_only_new_wallet",["new-wallet"],visible_accounts(c,"newlife"))
    check("remote_world_only_remote_wallet",["remote-wallet"],visible_accounts(c,"remote"))
    # actual backup file then reopen; compare logical data across all tables.
    backup=OUT/"household-backup.sqlite";backup.unlink(missing_ok=True);bc=connect(backup);c.backup(bc)
    check("backup_logical_equal",list(c.iterdump()),list(bc.iterdump()))
    check("backup_integrity",True,invariant(bc));bc.close()
    for k,q in [("balances","SELECT * FROM account ORDER BY id"),("events","SELECT * FROM event ORDER BY id"),("postings","SELECT * FROM posting ORDER BY event_id,account_id"),("agreements","SELECT * FROM proposal ORDER BY id"),("consents","SELECT * FROM consent ORDER BY proposal_id,actor_id")]:
        rows=[dict(x) for x in c.execute(q)]
        with open(OUT/(k+".csv"),"w",newline="") as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    def save(file,rows):
        with open(OUT/file,"w",newline="") as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    save("actions.csv",actions)
    # avoid gigantic duplicated SQL dumps in check text
    for z in checks:
        if z["test"]=="backup_logical_equal":z.update(expected="matching table dump",actual="matching table dump" if z["passed"] else "different")
    save("checks.csv",checks)
    (OUT/"meta.json").write_text(json.dumps({"sqlite":sqlite3.sqlite_version,"journal_mode":"DELETE","synchronous":"FULL","race_results":rr,"test_count":len(checks),"passed":sum(z["passed"] for z in checks)},indent=2))
    print(json.dumps([z for z in checks if not z["passed"]],indent=2));print(sum(z["passed"] for z in checks),"/",len(checks));c.close()
if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[2]=="worker":
        id=sys.argv[3]; p=OUT/"household.sqlite"
        print(transfer(p,id,"a","joint","shop",200 if id!="crash" else 70,1,3,crash=id=="crash"))
    else: main()
