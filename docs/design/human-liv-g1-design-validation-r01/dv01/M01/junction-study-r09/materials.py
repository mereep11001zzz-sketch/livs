"""初回の眉属性除去の対照に使った第8稿原本を再読込し、既定の材質名を照合する。"""
from hashlib import sha256
from pathlib import Path
import sys
import json

import bpy


def main(base,out):
    model=base/'source.blend'
    digest=sha256(model.read_bytes()).hexdigest()
    assert digest=='805c766cf99b52c939e47852d4404b84144892ed6a9c229d864b53ceb4473455'
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene['revision']=='DV01-M01-08'
    materials={n:[m.name for m in scene.objects[n].data.materials] for n in ('Body','Eye.R','Eye.L')}
    assert materials['Body']==['Neutral clay']
    assert materials['Eye.R']==materials['Eye.L']==['Sclera','Iris','Limbus','Pupil']
    record={'source_sha256':digest,'materials':materials,'stage':'reopened unmodified source'}
    out.write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    main(*(Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]))
