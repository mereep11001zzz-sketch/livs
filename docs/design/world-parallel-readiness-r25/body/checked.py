from run import *
import importlib.util
def local(name):
 spec=importlib.util.spec_from_file_location('r25_'+name,O25/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
audit=local('audit').audit;audit_load=local('load_audit').audit_load;audit_energy=local('energy').audit_energy
def main(n,neg=False):
 for c in ('overload','withdrawal') if neg else ():
  r=trial(n,c);(O25/f'R25-{c}-{n}.json').write_text(json.dumps(r,separators=(',',':'),default=lambda x:x.item())+'\n')
  print('negative',c,r['completed'],r['phases'][-1]['first_fail'],flush=True)
 for c in ('move','overload','withdrawal') if neg else ('move',):
  audit(n,c);audit_load(n,c);audit_energy(n,c)
if __name__=='__main__':main(int(sys.argv[1]),len(sys.argv)>2)
