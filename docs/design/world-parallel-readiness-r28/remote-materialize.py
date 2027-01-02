"""Materialize full connector-returned data, never substitute an original file."""
from pathlib import Path
import base64,json,hashlib,sys
P=Path(__file__).resolve().parent;R=P/'readback';rows=json.loads((P/'upload-list.json').read_text());done={}
journal=P/'remote-connector-readback.tsv'
if journal.exists():
 for l in journal.read_text().splitlines():
  sha,n=l.split('\t',1);done[n]=sha
count=0
for token in sys.argv[1:]:
 i=int(token);r=rows[i];n=r['path'];p=R/'transport'/f'{i}.txt'
 if done.get(n)==r['sha']:
  continue
 payload=p.read_bytes();assert payload[-1:]==b'\n',n;payload=payload[:-1]
 b=payload if n.endswith('.b64') else base64.b64decode(payload,validate=True)
 sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert sha==r['sha'] and len(b)==r['size'],n
 assert b==(P/n).read_bytes(),n
 dst=R/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
 with journal.open('a') as f:f.write(sha+'\t'+n+'\n')
 p.unlink();count+=1
print('verified remote returned bytes',count,'total journal',len(done)+count)
