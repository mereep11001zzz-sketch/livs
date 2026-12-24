"""Record capabilities on this machine, including actual LIVS stdio discovery."""
import json, subprocess as sp, sys, platform, pathlib, os, shutil, tempfile
from importlib.metadata import version
P = pathlib.Path
root = P(__file__).resolve().parents[4]
def run(*args, data=None):
    return sp.run(args, input=data, text=True, check=True, stdout=sp.PIPE).stdout.strip()
def file(name):
    p=P(name)
    return p.read_text().strip() if p.is_file() else None
def sample():
    with tempfile.TemporaryDirectory() as t:
        exe=P(t)/"probe"
        run("g++","-std=c++17","-Wall","-O2","-x","c++","-","-o",exe,data="#include <iostream>\nint main(){static_assert(__cplusplus==201703L); std::cout << __cplusplus;}")
        standard=run(exe)
    mcp=root/"tools/cloud/mcp/server.py"
    req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"livs-lab","version":"1"}}},
         {"jsonrpc":"2.0","method":"notifications/initialized"},
         {"jsonrpc":"2.0","id":2,"method":"tools/list"}]
    reply=[json.loads(line)['result'] for line in run(sys.executable,'-B',mcp,data=''.join(json.dumps(x)+'\n' for x in req)).splitlines()]
    script="""import bpy as b, json,sys
d=b.context.preferences.addons['cycles'].preferences
d.refresh_devices()
p=b.types.ParticleSystem.bl_rna.properties
c=b.types.ClothSettings.bl_rna.properties
print('PROBE',json.dumps(dict(version=b.app.version_string,python=sys.version.split()[0],cycles=[x.type for x in d.devices],hair_curves=hasattr(b.data,'hair_curves'),curve_dynamics_flag='use_hair_dynamics' in b.types.Curves.bl_rna.properties,particle_hair_dynamics='use_hair_dynamics' in p,cloth_fields=[x for x in c.keys() if 'stiffness' in x or 'sewing' in x or 'group_mass' in x],self_collision='use_self_collision' in b.types.ClothCollisionSettings.bl_rna.properties)))"""
    result=run('blender','-b','--factory-startup','--disable-autoexec','-t','1','--python-exit-code','1','--python-expr',script)
    return dict(platform=platform.system()+' '+platform.machine(), cpu=next(line.split(':')[1].strip() for line in file('/proc/cpuinfo').splitlines() if 'model name' in line),cpus_in_affinity=len(os.sched_getaffinity(0)),cpu_max=file('/sys/fs/cgroup/cpu.max'),ram_proc=file('/proc/meminfo').splitlines()[0],ram_cgroup_bytes=file('/sys/fs/cgroup/memory.max'),nvidia_smi=bool(shutil.which('nvidia-smi')),gpu_devices=sorted(str(x) for x in [*P('/dev').glob('nvidia[0-9]*'),*P('/dev/dri').glob('renderD*')]),cpp=run('g++','--version').splitlines()[0],cplusplus=standard,python=platform.python_version(),packages={n:version(n) for n in ['numpy','Pillow','scipy']},ffmpeg=run('ffmpeg','-version').splitlines()[0],blender=json.loads(next(x[6:] for x in result.splitlines() if x.startswith('PROBE '))),mcp_server=reply[0]['serverInfo'],mcp_tools=[t['name'] for t in reply[1]['tools']])
if __name__=='__main__':print(json.dumps(sample(),indent=2))
