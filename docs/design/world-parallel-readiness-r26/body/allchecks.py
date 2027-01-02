from continuation import *
import importlib.util
def local(name):
 spec=importlib.util.spec_from_file_location('r26_'+name,O26/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
A=local('audit')
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='first':
  r=trial(120,'withdrawal');(O26/'R26-withdrawal-120.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n')
  for n,case in ((120,'recover'),(240,'recover'),(120,'withdrawal')):A.audit(n,case)
 else:
  A.audit(480,'recover')
  if (O26/'R26-withdrawal-permanent-120.json').exists():A.audit(120,'withdrawal-permanent')
  local('controls')
