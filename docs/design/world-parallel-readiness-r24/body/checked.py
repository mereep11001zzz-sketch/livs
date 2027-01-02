from run import *
import importlib.util
def local(name):
 spec=importlib.util.spec_from_file_location('r24_'+name,O24/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
audit=local('audit').audit;calc=local('energy').calc;audit_load=local('load_audit').audit_load
def main(n,neg=False):
 for c in ('overload','withdrawal','unreachable') if neg else ():
  r=trial(n,c);(O24/f'R24-{c}-{n}.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n')
  print('negative',c,r['completed'],r['phases'][-1]['first_fail'] if r['phases'] else r.get('detail'),flush=True)
 for c in ('move','overload','withdrawal') if neg else ('move',):
  audit(n,c);
  if n!=480:calc(n,c)
  audit_load(n,c)
if __name__=='__main__':main(int(sys.argv[1]),len(sys.argv)>2)
