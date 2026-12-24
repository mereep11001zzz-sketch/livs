"""同じ設計から別々に作った保存原本を読み、両姿勢で形状と台帳を照合する。"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def signatures(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'source.blend'), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    signatures_by_pose = {}
    for frame in (1, 2):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        entries = {}
        for name in ('Body', 'Trunks', 'Eye.R', 'Eye.L'):
            mesh = scene.objects[name].evaluated_get(graph).data
            digest = sha256()
            for group, field, size, fmt in (
                (mesh.vertices, 'co', 3, '<f4'),
                (mesh.loops, 'vertex_index', 1, '<i4'),
                (mesh.polygons, 'loop_start', 1, '<i4'),
                (mesh.polygons, 'material_index', 1, '<i4'),
            ):
                array = np.empty(len(group)*size, dtype=fmt)
                group.foreach_get(field, array)
                digest.update(array.tobytes())
            if name == 'Body':
                clay = mesh.attributes['Clay']
                gray = np.empty(len(clay.data), '<f4')
                clay.data.foreach_get('value', gray)
                digest.update(gray.tobytes())
            entries[name] = digest.hexdigest()
        signatures_by_pose[str(frame)] = entries
    return scene['revision'], signatures_by_pose


def main(first, second, destination):
    first, second = Path(first).resolve(), Path(second).resolve()
    if first == second:
        raise ValueError('別々に保存した2ファイルを指定してください。')
    rev, poses = signatures(first)
    other_rev, other_poses = signatures(second)
    assert (rev, poses) == (other_rev, other_poses), (rev, poses, other_rev, other_poses)
    for file in ('landmarks.json', 'reopen.json', 'brow-r06.json', 'orbit-r07.json', 'support-r08.json', 'junction-r09.json'):
        assert (first/file).read_bytes() == (second/file).read_bytes(), file
    for file in ('brow-r06.npz','orbit-r07.npz'):
        with np.load(first/file,allow_pickle=False) as a, np.load(second/file,allow_pickle=False) as b:
            assert a.files==b.files==['id','old_m','new_m']
            assert all(np.array_equal(a[k],b[k]) for k in a.files)
    path='support-r08.npz'
    with np.load(first/path,allow_pickle=False) as a, np.load(second/path,allow_pickle=False) as b:
        assert a.files==b.files==[t+'_'+k for t in ('Standing','A','Trunks') for k in ('id','old_m','new_m')]
        assert all(np.array_equal(a[k],b[k]) for k in a.files)
    path='junction-r09.npz'
    with np.load(first/path,allow_pickle=False) as a, np.load(second/path,allow_pickle=False) as b:
        assert a.files==b.files==[t+'_'+k for t in ('Standing','A','Clay') for k in ('id','before','after')]
        assert all(np.array_equal(a[k],b[k]) for k in a.files)
    data = {
        'junction_patch_and_report_match': True,
        'support_patch_and_report_match': True,
        'revision': rev,
        'source_sha256': sha256((first/'source.blend').read_bytes()).hexdigest(),
        'method': 'SHA256 of evaluated coordinates <f4, loop vertices / polygon starts / material IDs <i4, Body Clay <f4, in this order',
        'match': True, 'brow_patch_and_report_match': True, 'orbit_patch_and_report_match': True,
        'poses': poses,
        'landmarks_and_reopen_byte_identical': True,
    }
    Path(destination).write_text(json.dumps(data,indent=2)+'\n', encoding='utf-8')
    print('REPEAT OK', rev)


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
