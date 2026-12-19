import ctypes as c,ctypes.wintypes as w
class Memory(c.Structure):
    _fields_=[('size',w.DWORD),('faults',w.DWORD),('peak',c.c_size_t),('working',c.c_size_t),('rest',c.c_size_t*6)]
class Value(c.Structure):
    _fields_=[('status',w.DWORD),('raw',c.c_int64)]
class Item(c.Structure):
    _fields_=[('name',c.c_wchar_p),('val',Value)]
def ok(rc):
    if rc:raise OSError(hex(rc & 0xffffffff))
class Sample:
    def __init__(self,pid):
        self.pid=pid
        self.p=c.windll.pdh
        self.q=w.HANDLE()
        self.counter=w.HANDLE()
        ok(self.p.PdhOpenQueryW(None,0,c.byref(self.q)))
        ok(self.p.PdhAddEnglishCounterW(self.q,r'\GPU Process Memory(*)\Dedicated Usage',0,c.byref(self.counter)))
        ok(self.p.PdhCollectQueryData(self.q))
    def read(self):
        ok(self.p.PdhCollectQueryData(self.q))
        size=w.DWORD();count=w.DWORD()
        get=self.p.PdhGetFormattedCounterArrayW
        get(self.counter,0x400,c.byref(size),c.byref(count),None)
        buf=c.create_string_buffer(size.value)
        ok(get(self.counter,0x400,c.byref(size),c.byref(count),buf))
        rows=c.cast(buf,c.POINTER(Item))
        gpu=[rows[i].val.raw for i in range(count.value) if rows[i].name.startswith('pid_'+str(self.pid)+'_') and rows[i].val.status in [0,1]]
        k=c.windll.kernel32
        k.OpenProcess.restype=w.HANDLE
        h=w.HANDLE(k.OpenProcess(0x410,False,self.pid))
        m=Memory()
        m.size=c.sizeof(m)
        assert c.windll.psapi.GetProcessMemoryInfo(h,c.byref(m),m.size)
        k.CloseHandle(h)
        return dict(gpu=sum(gpu),matches=len(gpu),ram=m.working,peak=m.peak)
