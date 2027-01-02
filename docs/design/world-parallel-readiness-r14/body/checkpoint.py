import pathlib,json
D=pathlib.Path(__file__).resolve().parent;source=(D/'run.py').read_text().split('\ncases=[(120,')[0];exec(compile(source,str(D/'checkpoint.py'),'exec'));(D/'SOURCE-LOCK.json').write_text(json.dumps(dict(r13_files=LOCK14,ancestor_r12=LOCK13,ancestor_r11=LOCK12,ancestor_r10=LOCK11,ancestor_r09=LOCK10,ancestor_files=LOCK,numpy=np.__version__),indent=2)+'\n')
