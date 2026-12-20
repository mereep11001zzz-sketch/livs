"""Compare exported LIVS --poses data to a separate headless skinning audit.

Usage: compare_poses.py <Windows slot> <director mode> <independent audit folder> <report>
The independent probe stores mesh data followed by world-space bone matrices.
The exported player's sidecar stores only the matrices. No private meshes are copied.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compare(slot, mode, audit):
    log = json.loads((slot / (mode + '.json')).read_text(encoding='utf-8'))
    result = dict(mode=mode, build=log['build'], residents={})
    frames = log['poses']['ticks']
    for who in ('M01', 'F01'):
        bones = log['poses']['bones'][who]
        index = json.loads((audit / (who + '-game.json')).read_text(encoding='utf-8'))
        if (index['id'] != who or index['mode'] != mode or index['bones'] != bones
                or len(index['samples']) != frames):
            raise ValueError('Mismatched motion, length or skeleton')
        frame_bytes = len(bones) * 12 * 4
        first = index['samples'][0]['offset']
        for i, sample in enumerate(index['samples']):
            if sample['offset'] != first + frame_bytes*i or sample['tick'] != i:
                raise ValueError('Nonconsecutive probe samples')
        with (audit / (who + '-game.bin')).open('rb') as stream:
            stream.seek(first)
            reference = stream.read()
        capture = (slot / (mode + '-' + who + '.f32')).read_bytes()
        if len(reference) != len(capture) or len(reference) != frames*frame_bytes:
            raise ValueError('Unexpected stream length')
        size = (frames, len(bones), 3, 4)
        delta = (np.frombuffer(capture, '<f4').reshape(size).astype(float)
                 - np.frombuffer(reference, '<f4').reshape(size))
        if not np.isfinite(delta).all():
            raise ValueError('Non-finite transform')
        heads_mm = np.linalg.norm(delta[..., 3], axis=-1) * 1000
        basis = np.max(np.abs(delta[..., :3]))
        result['residents'][who] = dict(
            glb_sha256=index['glb_sha256'], ticks=frames, bones=len(bones),
            headless_sha256=sha(reference), player_sha256=sha(capture), exact_bytes=reference == capture,
            max_translation_mm=float(heads_mm.max()), max_basis_element_delta=float(basis),
            largest_translation_bone=bones[int(np.argmax(heads_mm)) % len(bones)],
            largest_translation_tick=int(np.argmax(heads_mm)) // len(bones),
        )
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('slot', type=Path)
    p.add_argument('mode')
    p.add_argument('audit', type=Path)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    report = compare(args.slot, args.mode, args.audit)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2), encoding='utf-8')
    for who, r in report['residents'].items():
        print(args.mode, who, r['ticks'], 'exact', r['exact_bytes'], 'max mm',
              r['max_translation_mm'], 'basis delta', r['max_basis_element_delta'])
