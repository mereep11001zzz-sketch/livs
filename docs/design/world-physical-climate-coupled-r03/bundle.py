import pathlib,sys,base64,hashlib,json,zipfile
P=pathlib.Path(__file__).parent
group=sys.argv[1]; labels=sys.argv[2:]
members=[]
for label in labels:
    members.extend(sorted(x for x in P.glob(label+'*') if x.is_file() and x.suffix in ['.log','.json','.npz','.png','.tsv']))
members=list(dict.fromkeys(members))
z=P/f'{group}.zip'
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
    for p in members: f.write(p,p.name)
b=z.read_bytes(); parts=[]
for i in range(0,len(b),36000):
    name=f'{group}-{i//36000+1:03d}.b64';(P/name).write_text(base64.b64encode(b[i:i+36000]).decode()+'\n');parts.append(name)
mf={'files':[{'name':z.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'parts':parts}],'members':[{'name':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in members]}
(P/f'artifacts-{group}.json').write_text(json.dumps(mf,indent=2)+'\n')
print(json.dumps({'group':group,'bytes':len(b),'parts':parts,'files':[p.name for p in members]}))
