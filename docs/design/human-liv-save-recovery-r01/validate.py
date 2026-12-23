"""Isolated design fixture; no LIVS production code or real payments."""
import hashlib, json, os, pathlib, signal, sqlite3, subprocess, sys, tempfile

def db(path):
    c=sqlite3.connect(path,timeout=5)
    c.execute("PRAGMA journal_mode=DELETE")
    c.execute("PRAGMA synchronous=FULL")
    return c

def init(path):
    with db(path) as c:
        c.executescript("""
        CREATE TABLE world(id TEXT, format INTEGER, generation INTEGER, tick INTEGER,
         rev INTEGER, highwater INTEGER, buyer INTEGER, seller INTEGER, coat TEXT);
        INSERT INTO world VALUES('W',1,1,50,0,0,100,0,'seller');
        CREATE TABLE event(generation INTEGER,id TEXT,kind TEXT, receipt TEXT, PRIMARY KEY(generation,id));
        CREATE TABLE checkpoint(id TEXT PRIMARY KEY,kind TEXT, generation INTEGER,tick INTEGER,rev INTEGER, highwater INTEGER,buyer INTEGER,seller INTEGER,coat TEXT);
        CREATE TABLE request(id TEXT PRIMARY KEY,generation INTEGER,highwater INTEGER,target TEXT,status TEXT);
        CREATE TABLE vote(request TEXT,person TEXT,PRIMARY KEY(request,person));
        """)
def state(c):
    return tuple(c.execute("SELECT * FROM world").fetchone())

def snapshot(c,id,kind):
    c.execute("INSERT INTO checkpoint SELECT ?,?,generation,tick,rev,highwater,buyer,seller,coat FROM world",(id,kind))

def powercut():
    os.kill(os.getpid(), signal.SIGKILL)

def buy(path,gen,request,crash="none"):
    with db(path) as c:
        c.execute("BEGIN IMMEDIATE")
        w=state(c)
        if gen!=w[2]: return "STALE_GENERATION"
        event=c.execute("SELECT kind,receipt FROM event WHERE generation=? AND id=?",(gen,request)).fetchone()
        if event: return "REPLAY:"+event[1]
        if w[-1]!="seller" or w[-3]<30: return "UNAVAILABLE"
        c.execute("UPDATE world SET buyer=buyer-30")
        if crash=="mid": powercut()
        c.execute("UPDATE world SET seller=seller+30,coat='buyer',rev=rev+1,highwater=highwater+1")
        c.execute("INSERT INTO event VALUES(?,?,?,?)",(gen,request,"buy","PAID"))
        if crash=="before_commit": powercut()
        c.commit()
        if crash=="after_commit": powercut()
        return "PAID"

def propose(c,id,target,gen):
    w=state(c)
    if gen!=w[2]: return "STALE_GENERATION"
    if c.execute("SELECT 1 FROM request WHERE id=?",(id,)).fetchone(): return "DUPLICATE"
    if not c.execute("SELECT 1 FROM checkpoint WHERE id=? AND generation=?",(target,gen)).fetchone(): return "TARGET_MISSING"
    c.execute("INSERT INTO request VALUES(?,?,?,?, 'pending')",(id,gen,w[5],target))
    return "PENDING"

def approve(c,id,person,gen):
    w=state(c)
    if gen!=w[2]: return "STALE_GENERATION"
    r=c.execute("SELECT generation,highwater,status FROM request WHERE id=?",(id,)).fetchone()
    if r is None or r[0]!=gen or r[2]!="pending": return "INVALID_REQUEST"
    if r[1]!=w[5]: return "HEAD_CHANGED"
    if person not in ("P1","P2"): return "NOT_PARTICIPANT"
    c.execute("INSERT OR IGNORE INTO vote VALUES(?,?)",(id,person))
    return "VOTED"

def rewind(c,id,gen):
    c.execute("BEGIN IMMEDIATE")
    w=state(c)
    r=c.execute("SELECT generation,highwater,target,status FROM request WHERE id=?",(id,)).fetchone()
    if gen!=w[2] or not r or r[0]!=gen or r[3]!="pending": return "INVALID_REQUEST"
    if r[1]!=w[5]: return "HEAD_CHANGED"
    if c.execute("SELECT count(*) FROM vote WHERE request=?",(id,)).fetchone()[0]!=2: return "NEED_CONSENT"
    cp=c.execute("SELECT tick,rev,buyer,seller,coat FROM checkpoint WHERE id=?",(r[2],)).fetchone()
    c.execute("UPDATE world SET generation=generation+1,highwater=highwater+1,tick=?,rev=?,buyer=?,seller=?,coat=?",cp)
    c.execute("UPDATE request SET status='applied' WHERE id=?",(id,))
    c.execute("INSERT INTO event VALUES(?,?,?,?)",(gen,id,"rewind","APPLIED"))
    snapshot(c,"after-rewind","recovery")
    c.commit()
    return "REWOUND"

def backup(src,dest):
    with db(src) as c, sqlite3.connect(dest) as d:
        c.backup(d)
    # Save content hash for fixture; no security claim.
    return hashlib.sha256(pathlib.Path(dest).read_bytes()).hexdigest()

def assess(path,expected_hash,expected_world,confirmed):
    b=pathlib.Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected_hash: return "CORRUPT"
    try:
        with sqlite3.connect(f"file:{path}?mode=ro",uri=True) as c:
            if c.execute("PRAGMA integrity_check").fetchone()[0]!="ok": return "CORRUPT"
            w=state(c)
    except sqlite3.DatabaseError: return "CORRUPT"
    if w[0]!=expected_world: return "WORLD_MISMATCH"
    if w[1]!=1: return "FORMAT_MISMATCH"
    if w[5]<confirmed: return "LOSS_WARNING:"+str(confirmed-w[5])
    return "MATCH"

def run():
    rows=[]
    def check(label,actual,expected):
        rows.append(dict(test=label,actual=actual,expected=expected,passed=actual==expected))
        assert actual==expected,(label,actual,expected)
    def pair(path):
        with db(path) as c: return state(c)[-3:]
    with tempfile.TemporaryDirectory() as p:
        p=pathlib.Path(p)
        for mode in ("mid","before_commit","after_commit"):
            f=p/(mode+".sqlite")
            init(f)
            r=subprocess.run([sys.executable,__file__,"child",str(f),mode],capture_output=True)
            check(mode+": process killed",r.returncode,-signal.SIGKILL)
            check(mode+": atomic state",pair(f), (70,30,"buyer") if mode=="after_commit" else (100,0,"seller"))
            check(mode+": retry",buy(f,1,"X"),"REPLAY:PAID" if mode=="after_commit" else "PAID")
            check(mode+": state after retry",pair(f),(70,30,"buyer"))
            check(mode+": replay",buy(f,1,"X"),"REPLAY:PAID")
            with db(f) as c:
                check(mode+": one receipt",c.execute("SELECT count(*) FROM event").fetchone()[0],1)
                check(mode+": integrity",c.execute("PRAGMA integrity_check").fetchone()[0],"ok")
        f=p/"world.sqlite"; init(f)
        with db(f) as c: snapshot(c,"initial","manual")
        old=p/"old.sqlite"; oh=backup(f,old)
        check("first buy",buy(f,1,"X"),"PAID")
        with db(f) as c:
            snapshot(c,"auto","auto")
            check("propose",propose(c,"R","initial",1),"PENDING")
            check("P1 vote",approve(c,"R","P1",1),"VOTED")
            check("outsider rejected",approve(c,"R","P3",1),"NOT_PARTICIPANT")
        with db(f) as c: check("one vote insufficient",rewind(c,"R",1),"NEED_CONSENT")
        with db(f) as c: check("P2 vote",approve(c,"R","P2",1),"VOTED")
        with db(f) as c: check("approved rewind",rewind(c,"R",1),"REWOUND")
        with db(f) as c:
            check("original revision/tick restored",state(c)[3:5],(50,0))
            check("new generation/highwater",state(c)[2:6],(2,50,0,2))
            check("audit retained",c.execute("SELECT count(*) FROM event").fetchone()[0],2)
            check("save types",sorted(x[0] for x in c.execute("SELECT kind FROM checkpoint")),["auto","manual","recovery"])
            check("old consent rejected",approve(c,"R","P2",1),"STALE_GENERATION")
            check("old request rejected even with new generation",approve(c,"R","P2",2),"INVALID_REQUEST")
        check("restore coat and money",pair(f),(100,0,"seller"))
        check("old purchase rejected",buy(f,1,"X"),"STALE_GENERATION")
        check("old event did not charge",pair(f),(100,0,"seller"))
        check("new intentional purchase",buy(f,2,"X"),"PAID")
        check("new retry",buy(f,2,"X"),"REPLAY:PAID")
        check("exact new state",pair(f),(70,30,"buyer"))
        with db(f) as c:
            check("one new receipt",c.execute("SELECT count(*) FROM event WHERE generation=2 AND kind='buy'").fetchone()[0],1)
            snapshot(c,"manual-2","manual")
            check("new head",state(c)[5],3)
        fresh=p/"latest.sqlite"; fh=backup(f,fresh)
        check("success backup verified",assess(fresh,fh,"W",3),"MATCH")
        check("older backup explicit loss",assess(old,oh,"W",3),"LOSS_WARNING:3")
        check("wrong world rejected",assess(fresh,fh,"X",3),"WORLD_MISMATCH")
        check("new backup re-read",pair(fresh),(70,30,"buyer"))
        with db(fresh) as c: check("preserved audit after recovery",c.execute("SELECT count(*) FROM event").fetchone()[0],3)
        data=bytearray(fresh.read_bytes());data[-1]^=1;fresh.write_bytes(data)
        check("corruption rejected",assess(fresh,fh,"W",3),"CORRUPT")
        # stale vote when head changes (separate world fixture).
        f=p/"stale.sqlite";init(f)
        with db(f) as c:
            snapshot(c,"initial","manual");propose(c,"R","initial",1);approve(c,"R","P1",1)
        buy(f,1,"Y")
        with db(f) as c: check("vote bound to head",approve(c,"R","P2",1),"HEAD_CHANGED")
        with db(f) as c: check("rewind old head denied",rewind(c,"R",1),"HEAD_CHANGED")
    return dict(sqlite=sqlite3.sqlite_version,passed=len(rows),tests=rows)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":
        buy(sys.argv[2],1,"X",sys.argv[3])
    else: print(json.dumps(run(),ensure_ascii=False,indent=2))
