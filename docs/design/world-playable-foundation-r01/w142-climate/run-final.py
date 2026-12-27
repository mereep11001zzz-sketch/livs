import importlib.util,sys
from pathlib import Path
p=Path('w142-climate')
spec=importlib.util.spec_from_file_location('icefinal',p/'coupled-ice.py');m=importlib.util.module_from_spec(spec);sys.modules['icefinal']=m;spec.loader.exec_module(m)
m.P=p/'final-run'
m.main()
