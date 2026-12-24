"""局所試写の検査記録を出力。PNG の画素の圧縮列はそのまま、テキスト付帯情報は除く。"""
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys
import zlib


def split(data):
    if data[:8]!=b'\x89PNG\r\n\x1a\n':
        raise ValueError('Not a PNG')
    i=8
    while i<len(data):
        n,k=struct.unpack('>I4s',data[i:i+8])
        raw=data[i:i+n+12]
        crc=struct.unpack('>I',raw[-4:])[0]
        if len(raw)!=n+12 or crc!=zlib.crc32(raw[4:-4]):
            raise ValueError('Truncated or damaged PNG')
        yield k,raw
        i+=len(raw)
    if k!=b'IEND':
        raise ValueError('Incomplete PNG')


def pixels(data):
    return sha256(b''.join(raw[8:-4] for k,raw in split(data) if k==b'IDAT')).hexdigest()


def transfer(src,dst):
    if dst.exists():
        raise FileExistsError(dst)
    dst.write_bytes(src.read_bytes())


def main(original,destination):
    original=Path(original).resolve()
    dst=Path(destination).resolve()
    dst.mkdir(parents=True,exist_ok=True)
    for name in ('R05','A','B','C','D'):
        f=original/name
        out=dst/name
        out.mkdir()
        for part in ('check.json','projection.csv','planes.npz','shape.json'):
            transfer(f/part,out/part)
        if name!='R05':
            transfer(f/'patch.npz',out/'patch.npz')
        info=json.loads((f/'images.json').read_text())
        for view,row in info['views'].items():
            data=(f/(view+'.png')).read_bytes()
            if sha256(data).hexdigest()!=row['sha256']:
                raise ValueError('Trial render mismatch')
            kept=data[:8]+b''.join(raw for k,raw in split(data) if k not in (b'tEXt',b'zTXt',b'iTXt'))
            if pixels(kept)!=pixels(data):
                raise ValueError('Different image bytes')
            row['sha256']=sha256(kept).hexdigest()
            row['idat_sha256']=pixels(kept)
            (out/(view+'.png')).write_bytes(kept)
        (out/'images.json').write_text(json.dumps(info,indent=2)+'\n')
    for part in ('section-metrics.json','sections.csv','planes.svg','planes.png'):
        if (original/part).exists():
            transfer(original/part,dst/part)


if __name__=='__main__':
    main(*sys.argv[1:])
