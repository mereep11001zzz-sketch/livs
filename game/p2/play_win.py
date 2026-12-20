"""Run one Win64 test. Never deploys, moves or repairs a game."""
import argparse, ctypes as c, os, pathlib, time, json, hashlib
from ctypes import wintypes as w

p = argparse.ArgumentParser()
p.add_argument("link", type=pathlib.Path)
p.add_argument("expected", type=pathlib.Path)
p.add_argument("build")
p.add_argument("out", type=pathlib.Path)
p.add_argument("--suite",default="full")
p.add_argument("--forearm-pair",action="store_true",help="Initialize the trial profile with two right forearm variants")
a = p.parse_args()
u, k = c.windll.user32, c.windll.kernel32
k.OpenProcess.restype = w.HANDLE
k.QueryFullProcessImageNameW.argtypes = [w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)]
u.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
cb = c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
dest = a.out.resolve()
dest.mkdir(parents=True,exist_ok=False)
if a.forearm_pair:
    assert a.suite=='restore' and not (dest.parent/'p2-person.json').exists()
link_before = hashlib.sha256(a.link.read_bytes()).hexdigest()
if a.suite not in ('full','restore','bench','probe','flexor','cranial','thigh','pinch','drape','groom','face','volume','thorax','measure','wrist','arm','joint','shoulder','extremities','gait','digits','foot','knee'):raise ValueError('suite')
os.environ.pop("LIVS_P0_PROBE",None)
os.environ["LIVS_P2_CAPTURE"]=str(dest)
os.environ["LIVS_P2_SUITE"]=a.suite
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
assert exe == a.expected.resolve() == pathlib.Path(first["path"]), (exe,a.expected,first)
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

import atexit
def leave():
    if k.WaitForSingleObject(proc,0)==258:key(27,True)
atexit.register(leave)
if a.forearm_pair:
    # Only the named P2 process with an isolated capture profile receives keys.
    assert first["build"]==a.build and events()[1]["config"]["special"]==[False,False]
    for vk in [ord('X'),ord('Y'),9,ord('X'),ord('Y'),ord('Y'),9,116,121]:
        key(vk,True)
        key(vk,False)
        time.sleep(.18)
    profile=dest.parent/'p2-person.json'
    wait_for(profile.is_file)
    saved=json.loads(profile.read_bytes())
    assert saved['special']==[True,True] and saved['hair']==[1,2] and saved['view']==3
    (dest/'initial.json').write_bytes(profile.read_bytes())
key(123,True)
key(123,False)
if a.suite=="bench":
    from gpu_sample import Sample
    sampler=Sample(pid)
    stats={}
    for name in ['near','short','long','dither','blend','fringe','curl','far-curl','far-bare','far','same4','mixed4','outside4','edit1','rebind1','toLow','toFull','fringe4','curl4','curl8']:
        wait_for(lambda:(dest/'stage.txt').is_file() and (dest/'stage.txt').read_text()==name,40)
        wait_for(lambda:(dest/(name+'.jpg')).is_file(),40)
        stats[name]=sampler.read()
        assert stats[name]['matches']>0
        (dest/'os.json').write_text(json.dumps(stats,indent=2))
        (dest/(name+'.done')).write_text('sampled')
wait_for(lambda: (dest/"finished.txt").is_file(),480 if a.suite in ("flexor","drape","thigh","cranial","groom") else 180)
key(27,True)
assert k.WaitForSingleObject(proc,10000)==0,"exit timeout"
code = w.DWORD()
assert k.GetExitCodeProcess(proc,c.byref(code))
atexit.unregister(leave)
k.CloseHandle(proc)
log=events()
if a.forearm_pair:
    first_frame=next(x for x in log if x["event"]=="frame")
    assert first_frame["config"]==saved and first_frame["keys"]==["X","Y","Tab","X","Y","Y","Tab","F5","F10","F12"],first_frame["keys"]
result = dict(link=a.link.name,link_sha256=digest(a.link),exe=str(exe),exe_sha256=digest(exe),
              pck_sha256=digest(exe.with_suffix(".pck")),pid=pid,build=first["build"],
              startup_ms=startup,link_path=str(a.link.resolve()),suite=a.suite,exit=code.value,last_event=log[-1]["event"])
print(json.dumps(result))
(dest/"result.json").write_text(json.dumps(result,indent=2))
assert result["build"]==a.build and code.value==0
assert result["link_sha256"]==link_before
assert "escape" in [item["event"] for item in log]
