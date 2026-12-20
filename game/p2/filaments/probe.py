"""Make two scratch projects, no execution or in-place edits."""
import shutil,sys
from pathlib import Path

baked, output = map(Path,sys.argv[1:3])
assert (baked/'F3.bin').is_file()
output.mkdir()
for name,attr in [('basis','TANGENT'),('strand','CUSTOM0.xyz')]:
    dst = output/name
    shutil.copytree(baked,dst,ignore=shutil.ignore_patterns('.godot','*.uid','*.import'))
    s=(dst/'actor.gd').read_text('utf8')
    assert s.count('vec4(CUSTOM0.xyz,0.)')==1
    s=s.replace('vec4(CUSTOM0.xyz,0.)',f'vec4({attr},0.)')
    a=s.index('    ALBEDO=COLOR.rgb*tint')
    b=s.index('    ALPHA=tex.a;',a)
    c=s.index('void light(){',b)
    d=s.index('""".replace("COVERAGE"',c)
    s=s[:a]+"""    ALBEDO=vec3(0.);
    EMISSION=vec3(0.,lift,abs(normalize(flow).y));
"""+s[b:c]+'void light(){ DIFFUSE_LIGHT=vec3(0.); }\n'+s[d:]
    (dst/'actor.gd').write_text(s,encoding='utf8')
    (output/(name+'-frames')).mkdir()
