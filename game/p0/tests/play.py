"""Run one Win64 test. Never deploys, moves or repairs a game."""
import argparse, ctypes as c, os, pathlib, time, json, hashlib
from ctypes import wintypes as w

p = argparse.ArgumentParser()
p.add_argument("link", type=pathlib.Path)
p.add_argument("expected", type=pathlib.Path)
p.add_argument("build")
p.add_argument("out", type=pathlib.Path)
p.add_argument("--walk", action="store_true")
a = p.parse_args()
u, k = c.windll.user32, c.windll.kernel32
k.OpenProcess.restype = w.HANDLE
k.QueryFullProcessImageNameW.argtypes = [w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
u.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
cb = c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
dest = a.out.resolve()
dest.mkdir(parents=True,exist_ok=False)
save = dest/"test-save.txt"
source = dest.parent/"test-save.txt"
if not source.is_file():
    raise RuntimeError("missing disposable save")
# Keep the very same file between launches, outside the installation.
os.link(source,save)
os.environ["LIVS_P0_PROBE"] = str(dest)
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def events():
    f = dest/"run.jsonl"
    if not f.exists():
        return []
    return [json.loads(s) for s in f.read_text().splitlines() if s.endswith("}")]

def wait_for(ok,timeout=15):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        if ok():
            return
        time.sleep(.03)
    raise RuntimeError("timeout, last event: "+str(events()[-1:]))

t = time.monotonic()
os.startfile(str(a.link.resolve()))
wait_for(lambda: any(r["event"]=="draw" for r in events()),30)
startup = round((time.monotonic()-t)*1000)
first = events()[0]
pid = first["pid"]
proc = w.HANDLE(k.OpenProcess(0x101000,False,pid))
assert proc
buf, size = c.create_unicode_buffer(4096),w.DWORD(4096)
assert k.QueryFullProcessImageNameW(proc,0,buf,c.byref(size))
exe = pathlib.Path(buf.value)
assert exe == a.expected.resolve() == pathlib.Path(first["exe"]), (exe,a.expected,first)
windows=[]
@cb
def add(hwnd,_):
    cur = w.DWORD()
    u.GetWindowThreadProcessId(hwnd,c.byref(cur))
    if cur.value==pid and u.IsWindowVisible(hwnd):
        windows.append(hwnd)
    return True
u.EnumWindows(add,0)
assert len(windows)==1,windows

def key(v,down):
    cur = w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(windows[0]),c.byref(cur))
    assert cur.value==pid and k.WaitForSingleObject(proc,0)==258
    scan = u.MapVirtualKeyW(v,0)
    flags = (scan<<16)|1|(0x1000000 if 37<=v<=40 else 0)
    assert u.PostMessageW(windows[0],256 if down else 257,v,flags if down else flags|0xc0000000)

time.sleep(.95)
if a.walk:
    for v,d in [(87,.91),(39,.45),(65,.83),(37,.44),(83,.5)]:
        key(v,True)
        time.sleep(d)
        key(v,False)
        time.sleep(.22)
time.sleep(.35)
key(27,True)
assert k.WaitForSingleObject(proc,10000)==0,"exit timeout"
code = w.DWORD()
assert k.GetExitCodeProcess(proc,c.byref(code))
k.CloseHandle(proc)
log=events()
result = dict(link=a.link.name,link_sha256=digest(a.link),exe=str(exe),exe_sha256=digest(exe),
              pck_sha256=digest(exe.with_suffix(".pck")),pid=pid,build=first["build"],color=first["vase"],
              startup_ms=startup,save_sha256=digest(source),read=first["save"],exit=code.value,
              a_only=(exe.parent/"A-only.txt").exists(),keys=[e["event"] for e in log if e["event"]!="draw"],
              travel=max(abs(e["position"][2]-first["position"][2]) for e in log),
              turn=max(abs(e["yaw"]-first["yaw"]) for e in log))
print(json.dumps(result))
(dest/"result.json").write_text(json.dumps(result,indent=2))
assert result["build"]==a.build and result["color"]=={"A":"ff5935","B":"3075ff"}[a.build[3]]
assert result["a_only"]==(a.build[3]=="A")
assert first["save"]==source.read_text().strip() and first["save"]
assert result["keys"][-1]=="escape" and code.value==0
if a.walk:
    assert result["travel"]>1.4 and result["turn"]>.4
