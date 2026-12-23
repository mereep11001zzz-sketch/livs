"""Real OpenAL Soft loopback rendering of an original synthetic tone, no microphone/voice/game/network."""
import ctypes as C, ctypes.util, math, json, wave, hashlib, os, platform, time
from pathlib import Path
import numpy as np
P=Path(__file__).parent
lib=C.CDLL(ctypes.util.find_library("openal") or "libopenal.so.1")
def fn(n,r,*a):
 f=getattr(lib,n);f.restype=r;f.argtypes=list(a);return f
vp=C.c_void_p; i=C.c_int; u=C.c_uint; f=C.c_float; ch=C.c_char_p;b=C.c_byte
ext=fn("alcIsExtensionPresent",b,vp,ch);proc=fn("alcGetProcAddress",vp,vp,ch)
create=fn("alcCreateContext",vp,vp,C.POINTER(i));make=fn("alcMakeContextCurrent",b,vp);destroy=fn("alcDestroyContext",None,vp);close=fn("alcCloseDevice",b,vp);alcerr=fn("alcGetError",i,vp)
getalc=fn("alcGetIntegerv",None,vp,i,i,C.POINTER(i))
alerr=fn("alGetError",i);getstr=fn("alGetString",ch,i);getbuf=fn("alGenBuffers",None,i,C.POINTER(u));getsrc=fn("alGenSources",None,i,C.POINTER(u));delbuf=fn("alDeleteBuffers",None,i,C.POINTER(u));delsrc=fn("alDeleteSources",None,i,C.POINTER(u))
bufdata=fn("alBufferData",None,u,i,vp,i,i);si=fn("alSourcei",None,u,i,i);sf=fn("alSourcef",None,u,i,f);s3=fn("alSource3f",None,u,i,f,f,f);play=fn("alSourcePlay",None,u);distance=fn("alDistanceModel",None,i)
orient=fn("alListenerfv",None,i,C.POINTER(f));listener=fn("alListener3f",None,i,f,f,f)
assert ext(None,b"ALC_SOFT_loopback")
openloop=C.CFUNCTYPE(vp,ch)(proc(None,b"alcLoopbackOpenDeviceSOFT"))
def render_case(name,pos,gain,orientation=(0,0,-1,0,1,0),hrtf=False):
 dev=openloop(None);assert dev
 hrtf_supported=bool(ext(dev,b"ALC_SOFT_HRTF"))
 attrs=[0x1007,48000,0x1990,0x1501,0x1991,0x1406]
 if hrtf_supported:attrs += [0x1992,1 if hrtf else 0]
 attrs += [0];ctx=create(dev,(i*len(attrs))(*attrs));assert ctx,hex(alcerr(dev))
 assert make(ctx)
 vendor=getstr(0xB001).decode();version=getstr(0xB002).decode();renderer=getstr(0xB003).decode()
 hrtf_enabled=i()
 if hrtf_supported:getalc(dev,0x1992,1,C.byref(hrtf_enabled))
 render=C.CFUNCTYPE(None,vp,vp,i)(proc(dev,b"alcRenderSamplesSOFT"))
 bid=u();sid=u();getbuf(1,C.byref(bid));getsrc(1,C.byref(sid))
 sr=48000
 x=np.arange(sr,dtype=np.float64)/sr
 # original 2-tone source, not speech. Ramp 20 ms to avoid discontinuities.
 tone=(.18*np.sin(2*np.pi*440*x)+.10*np.sin(2*np.pi*1200*x))*np.minimum(np.minimum(x/.02,(1-x)/.02),1).clip(0,1)
 pcm=np.round(tone*32767).astype(np.int16)
 bufdata(bid,0x1101,pcm.ctypes.data,pcm.nbytes,sr);si(sid,0x1009,int(bid.value))
 distance(0xD002);sf(sid,0x1020,1.0);sf(sid,0x1021,1.0);sf(sid,0x1023,100.0);sf(sid,0x100A,gain)
 listener(0x1004,0,0,0);orient(0x100F,(f*6)(*orientation));s3(sid,0x1004,*pos)
 assert alerr()==0;play(sid);assert alerr()==0
 out=np.zeros((sr,2),np.float32);start=time.perf_counter();render(dev,out.ctypes.data,sr);elapsed=time.perf_counter()-start
 assert alerr()==0 and alcerr(dev)==0
 roi=out[4800:43200,:];rms=np.sqrt(np.mean(roi**2,axis=0));db=20*np.log10(np.maximum(rms,1e-10));overall=float(np.sqrt(np.mean(roi**2)))
 wav=np.clip(np.round(out*32767),-32768,32767).astype("<i2");path=P/(name+".wav")
 with wave.open(str(path),"wb") as wf:wf.setnchannels(2);wf.setsampwidth(2);wf.setframerate(sr);wf.writeframes(wav.tobytes())
 # delete source before buffer
 delsrc(1,C.byref(sid));delbuf(1,C.byref(bid));make(None);destroy(ctx);close(dev)
 return {"case":name,"pos":pos,"gain":gain,"orientation":orientation,"hrtf_requested":hrtf,"hrtf_supported":hrtf_supported,"hrtf_enabled":bool(hrtf_enabled.value),"rms_L":float(rms[0]),"rms_R":float(rms[1]),"db_L":float(db[0]),"db_R":float(db[1]),"overall_rms":overall,"peak":float(np.max(np.abs(out))),"render_seconds":elapsed,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"driver":vendor,"version":version,"renderer":renderer}
cases=[render_case("front_1m",(0,0,-1),1),render_case("front_4m",(0,0,-4),1),render_case("left",(-2,0,-1),1),render_case("right",(2,0,-1),1),
 render_case("front_gain25",(0,0,-1),.25),render_case("left_turn",(2,0,-1),1,orientation=(1,0,0,0,1,0))]
if cases[0]["hrtf_supported"]:
 cases.append(render_case("hrtf_left",(-2,0,-1),1,hrtf=True));cases.append(render_case("hrtf_right",(2,0,-1),1,hrtf=True))
r={x["case"]:x for x in cases};a=r["front_1m"];checks=[]
def ck(n,condition):checks.append({"id":n,"pass":bool(condition)})
ck("AL01_loopback_output",a["overall_rms"]>0)
ck("AL02_center_balance",abs(a["db_L"]-a["db_R"])<.5)
ck("AL03_distance_ratio",abs(r["front_4m"]["overall_rms"]/a["overall_rms"]-.25)<.03)
ck("AL04_left_direction",r["left"]["rms_L"]>r["left"]["rms_R"])
ck("AL05_right_direction",r["right"]["rms_R"]>r["right"]["rms_L"])
ck("AL06_gain_ratio",abs(r["front_gain25"]["overall_rms"]/a["overall_rms"]-.25)<.02)
ck("AL07_listener_rotation",r["left_turn"]["rms_L"]>r["left_turn"]["rms_R"])
ck("AL08_no_clipping",all(0<x["peak"]<.98 for x in cases))
if "hrtf_left" in r:
 ck("AL09_hrtf_enabled",r["hrtf_left"]["hrtf_enabled"] and r["hrtf_right"]["hrtf_enabled"])
 ck("AL10_hrtf_left_right",r["hrtf_left"]["rms_L"]>r["hrtf_left"]["rms_R"] and r["hrtf_right"]["rms_R"]>r["hrtf_right"]["rms_L"])
result={"scope":"actual OpenAL Soft software loopback; artificial two-tone, gain factor not physical wall, no voice/mic or LIVS runtime","platform":platform.platform(),"cases":cases,"tests":checks,"passed":sum(x["pass"] for x in checks),"total":len(checks)}
(P/'loopback-result.json').write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2));assert all(x["pass"] for x in checks),checks
