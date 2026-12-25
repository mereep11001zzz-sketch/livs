"""Immutable records and common coordinates. File publishing follows the G1 protocol."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parent
DOCS = ROOT.parents[2] / 'docs/design/livs-skill-architecture-r01/g2a-r01'


class Rejected(ValueError):
    pass


def require(value, reason):
    if not value:
        raise Rejected(reason)


def unique(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj, 'duplicate id: '+k)
        obj[k] = v
    return obj


def load(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique)


def native(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):
        return obj.item()
    raise TypeError(type(obj).__name__)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False,
                      default=native).encode()


def digest(obj):
    return sha256(canon(obj)).hexdigest()


def file_sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def publish(path, write):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.partial-') as tmp:
        write(tmp)
        tmp.flush()
        os.link(tmp.name, path)


def save(path, record):
    data = json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2,
                      default=native).encode()+b'\n'
    publish(path, lambda f: f.write(data))


def unit(vector):
    norm = np.linalg.norm(vector)
    require(np.isfinite(norm) and norm > 1e-12, 'invalid axis')
    return np.asarray(vector)/norm


def frame(z):
    """Row axes in world coordinates. Section 16.4 uses projected +X."""
    z = unit(z)
    ref = np.array([1., 0., 0.] if abs(z[0]) < .999 else [0., 1., 0.])
    x = unit(ref - z*(z @ ref))
    return np.array([x, np.cross(z, x), z])


def camera_frame(direction):
    # G1 geometry.frame, with +Y up on horizontal diagnostic images.
    z = unit(direction)
    up = (0., 0., 1.) if abs(z[2]) < .95 else (0., 1., 0.)
    x = unit(np.cross(up, z))
    return np.array([x, np.cross(z, x), z])


RULES = load(ROOT/'protocol.json')
LIMIT = RULES['bounds']
