from pathlib import Path
import os
D=Path(__file__).resolve().parent
os.chdir(D)
src=(D/'run.py').read_text()
src=src.replace('locks=[]','D=D/"replay-u03"\nD.mkdir(exist_ok=True)\nlocks=[]',1)
src=src.replace('F=c[\'fields\']','groups={"N06-U03":groups["N06-U03"]}\nF=c[\'fields\']',1)
exec(compile(src,str(D/'run.py'),'exec'),{'__file__':str(D/'run.py'),'__name__':'__main__'})
