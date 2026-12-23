"""Independent import of a fresh build, the archived editable original and its studio study."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def sha(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s, 'sha256').hexdigest()


def read(f):
    return json.loads(f.read_text(encoding='utf8'))


def items(path, keys):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    out = {}
    s = bpy.context.scene
    for i in (1, 2):
        s.frame_set(i)
        dg = bpy.context.evaluated_depsgraph_get()
        out[str(i)] = poses = {}
        for key in keys:
            obj = s.objects[key].evaluated_get(dg)
            m = obj.data
            token = hashlib.sha256(np.asarray(obj.matrix_world, dtype='<f8').tobytes())
            for group, col, n, dtype in [(m.vertices, 'co', 3, '<f4'), (m.loops, 'vertex_index', 1, '<i4'),
                                          (m.polygons, 'loop_start', 1, '<i4'),
                                          (m.polygons, 'material_index', 1, '<i4'),
                                          (m.polygons, 'use_smooth', 1, '?')]:
                a = np.empty(len(group)*n, dtype=dtype)
                group.foreach_get(col, a)
                token.update(a.tobytes())
            attributes = []
            for attr in sorted(m.attributes, key=lambda a: a.name):
                if attr.name in ('NeutralTone', 'Clay'):
                    a = np.empty(len(attr.data), dtype='<f4')
                    attr.data.foreach_get('value', a)
                    attributes.append(attr.name)
                    token.update(a.tobytes())
            mats = []
            for mat in m.materials:
                bs = next(t for t in mat.node_tree.nodes if t.type == 'BSDF_PRINCIPLED')
                color = bs.inputs['Base Color']
                mats.append([mat.name, list(color.default_value), bs.inputs['Roughness'].default_value,
                             bs.inputs['IOR'].default_value, [e.from_node.attribute_name for e in color.links]])
            token.update(json.dumps(mats, sort_keys=True).encode())
            poses[key] = dict(vertices=len(m.vertices), polygons=len(m.polygons), slots=len(mats),
                              attributes=attributes, signature=token.hexdigest())
    return out


def run(folder, comparison, destination, identity):
    master = folder.parent / 'source.blend'
    study = folder / 'study.blend'
    test = comparison / 'build' / 'source.blend'
    a = read(folder / 'source-audit.json')
    b = read(comparison / 'audit.json')
    assert a['sha256'] == sha(master) and b['sha256'] == sha(test)
    assert a['status'] == b['status'] == 'no_findings_in_scope'
    # Compare full geometric, topological and proximity evidence disregarding
    # the original and rebuilt Blender file's own serialization and program versions.
    for key in ('frames','external','issues','pose_comparison','scene'):
        assert a[key] == b[key], key
    first = items(master, a['frames']['1']['objects'])
    for path in [study, test]:
        second = items(path, a['frames']['1']['objects'])
        assert first == second, path.name
    rr = read(folder / 'readback.json')
    assert rr['source_sha256'] == sha(master) and rr['blend_sha256'] == sha(study)
    checks = {}
    for file in ['landmarks.json', 'reopen.json' if rr['person'] == 'M01' else 'controls.json']:
        v = sha(folder.parent / file)
        assert v == sha(comparison / 'build' / file)
        checks[file] = v
    result = dict(person=rr['person'], revision=rr['revision'], source_commit=identity,
                  source_sha256=sha(master), study_sha256=sha(study), rebuilt_sha256=sha(test),
                  identical_file_bytes=sha(master)==sha(test), equal_auxiliary_files=checks,
                  compared=['editable source', 'study', 'independent build from source commit'],
                  signature_fields=['object matrix','vertices','loop indices','face offsets',
                                  'material indices','smooth flags','gray attributes','material slot names',
                                  'base colors','roughness','IOR','color attributes'],
                  scope='Both evaluated poses with no auto-run. No cross-platform or dynamics claim.',
                  replay_audit_matches_source=True, pose_signature_agreement=True,
                  application=bpy.app.version_string, signatures=first)
    destination.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf8')
    print('MATCH', rr['person'], rr['revision'], len(first['1'])*2, checks)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]
    run(*[Path(x).resolve() for x in a[:3]], a[3])
