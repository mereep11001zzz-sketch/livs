"""Hold a disposable B executable exclusively and confirm Windows rejects CreateProcess."""
import ctypes as c, sys, subprocess
from ctypes import wintypes as w
from pathlib import Path

exe = Path(sys.argv[1]).resolve()
if exe.name.lower()!="livs.exe" or not (exe.parent.parent/"disposable.flag").is_file():
    raise SystemExit("Use a disposable test directory with disposable.flag beside Playtest")
k = c.WinDLL("kernel32",use_last_error=True)
k.CreateFileW.restype = w.HANDLE
handle = k.CreateFileW(str(exe),0x80000000,0,None,3,0,None)
if handle==w.HANDLE(-1).value:
    raise c.WinError(c.get_last_error())
try:
    try:
        subprocess.Popen([str(exe)],cwd=exe.parent)
    except OSError as error:
        print(exe,"CreateProcess",error.winerror)
        if error.winerror!=32:
            raise
    else:
        raise RuntimeError("Unexpected launch")
finally:
    k.CloseHandle(w.HANDLE(handle))
