"""Prepare a reproducible shader comparison from P2.30 in an empty folder. No UI."""
from pathlib import Path
import argparse,subprocess,hashlib,json
p=argparse.ArgumentParser()
p.add_argument("baked",type=Path)
p.add_argument("out",type=Path)
p.add_argument("test",choices=list("xyz"))
opt=p.parse_args()
base="baf8202c2951908ec571d842e00033a72a60dcc6"
src=Path(__file__).resolve().parents[1]
def git(*args):
 return subprocess.check_output(["git","-C",str(src),*args])
def get(name):
 return git("show",base+":game/p2/"+name)
manifest=json.loads(get("dist/LIVS-P2.30-Win64.json"))
out=opt.out.resolve()
out.mkdir(parents=True,exist_ok=False)
for name,d in manifest["baked"].items():
 data=(opt.baked/name).read_bytes()
 assert hashlib.sha256(data).hexdigest()==d["sha256"]
 (out/name).write_bytes(data)
for name in git("ls-tree","--full-tree","--name-only",base+":game/p2/app").decode().splitlines():
 data=get("app/"+name)
 if name=="lab.gd":
  s=data.decode()
  s=s[:s.index("func groom_suite")] + '''func groom_suite():
    neutral()
    pair=true
    who=0
    hair_id=[0,0]
    alpha=0
    wardrobe()
    for a in people:a.update_body({})
    for style in [1,2,3]:
        tap(KEY_F6)

        both(KEY_Y)
        for lod in 2:
            var tag=str(style)+"-"+str(lod)
            zoom=.86
            for mode in 5:
                for j in 16:
                    orbit=-.024+.003*j
                    await record("optic-"+tag+"-"+str(mode),1)
                orbit=0.
                for a in people:a.hair.mesh=a.hair_mesh(style,bool(lod),true)
                await record("reverse-"+tag+"-"+str(mode),2)
                tap(KEY_U)
            orbit=0.
            tap(KEY_N)
    get_tree().quit()
''' +s[s.index("func run_suite"):]
  data=s.replace("P2.30","P2.31-test").replace('["Cutout","Dither","Blend"]','["Cutout","Dither","Blend","MSAA","Prepass"]').replace("alpha=(alpha+1)%3","alpha=(alpha+1)%5").encode()
 if name=="actor.gd":
  s=data.decode()
  variants={
   'x':'''    var edge_aa="""
    ALPHA_SCISSOR_THRESHOLD=.39;
    ALPHA_ANTIALIASING_EDGE=.16;
    ALPHA_TEXTURE_COORDINATE=UV*vec2(512.,256.);
"""
    var coverage=["ALPHA_SCISSOR_THRESHOLD=0.37;",ordered,"",edge_aa,""][mode]
    var path=[",",",",",",",alpha_to_coverage,",",depth_prepass_alpha,"][mode].trim_suffix(",")
''',
   'y':'''    var coverage=["ALPHA_SCISSOR_THRESHOLD=0.37;",ordered,"","ALPHA=smoothstep(.035,.48,tex.a);","ALPHA=smoothstep(.0,.25,tex.a);"][mode]
    var path=[",",",",",",",depth_prepass_alpha,",",depth_prepass_alpha,"][mode].trim_suffix(",")
''',
   'z':'''    # Opaque locks write depth. Only the feathered margins blend against that depth.
    var coverage=["ALPHA_SCISSOR_THRESHOLD=0.37;",ordered,"","ALPHA_SCISSOR_THRESHOLD=.34;","ALPHA_SCISSOR_THRESHOLD=.25;",
        "if(tex.a>=.34||tex.a<=.02){discard;} ALPHA=smoothstep(.02,.46,tex.a);",
        "if(tex.a>=.25||tex.a<=.015){discard;} ALPHA=smoothstep(.015,.35,tex.a);"][mode]
'''}
  s=s[:s.index("    var coverage=")]+variants[opt.test]+s[s.index("    shader.code="):]
  if opt.test in "xy":
   s=s.replace('cull_disabled;','cull_disabledFLAGS;').replace('.replace("COVERAGE",coverage)','.replace("COVERAGE",coverage).replace("FLAGS",path)')
  else:
   s=s.replace('    optics[mode]=mat','    if mode==3 or mode==4:mat.next_pass=gloss(mode+2)\n    optics[mode]=mat')
  data=s.encode()
 (out/name).write_bytes(data)
