"""Re-measure the moving cut planes from the two archived MP4s (no test PC needed)."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from cuts import scan


def measure(ff, log, film, table):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        # Decode in sequence, discarding frames outside the measurement.
        args = [ff, '-v', 'error', '-i', str(film), '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']
        with subprocess.Popen(args, stdout=subprocess.PIPE) as proc:
            current = -1

            def read_frame(n):
                nonlocal current
                assert n > current
                while current < n:
                    raw = proc.stdout.read(648 * 1152 * 3)
                    if len(raw) != 648 * 1152 * 3:
                        raise EOFError(f'Incomplete frame {current + 1}')
                    current += 1
                return np.frombuffer(raw, np.uint8).reshape(648,1152,3)

            scan(log, None, work/'scan.csv', reader=read_frame)
            while proc.stdout.read(1024 * 1024):
                pass
            assert proc.wait() == 0
        with table.open() as ref, (work/'scan.csv').open() as got:
            pairs = list(zip(csv.reader(ref), csv.reader(got), strict=True))
        assert len(pairs) == 1733 and pairs[0][0] == pairs[0][1]
        for a, b in pairs[1:]:
            assert a[:9] == b[:9] and b[7:9] == ['41', '0'], (a, b)
        values = np.array([[a[9:], b[9:]] for a, b in pairs[1:]], float)
        deviation = values[:, :, -1]
        print(film.parent.name, 'lines', len(deviation), 'JPEG / video median', np.median(deviation,0),
              'peak', deviation.max(0), 'max change in 3 statistics', np.abs(values[:,0]-values[:,1]).max(0))
        return deviation[:,1]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    root = Path(__file__).resolve().parents[1]/'evidence'
    ev = root/'crease40'
    before, after = [measure(sys.argv[1], ev/'knee-run.jsonl', root/d/'knee.mp4', ev/f)
                     for d, f in [('flex39', 'prior-cuts.csv'), ('crease40', 'cuts.csv')]]
    assert after.max() < before.max() and np.median(after) < np.median(before)
