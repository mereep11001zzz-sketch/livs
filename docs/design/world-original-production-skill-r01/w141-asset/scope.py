"""Classify declared signed R2 input before admitting it into R1; does not validate a file for R1."""
import numpy as np
import r1,verify
def screen(path,truth):
 try:
  checked=verify.verify(path,truth)
 except Exception as e:
  return {'status':'FAIL','reason':str(e)}
 if any(row['local_det']<0 for row in checked['records'].values()):
  return {'status':'OUT_OF_SCOPE_R1','reason':'legal authorized negative local determinant; R1 contract positive only'}
 return {'status':'NOT_R1_QUALIFIED','reason':'R2 no-mirror payload differs from R1 UV/metadata contract'}
if __name__=='__main__':
 import sys,json
 print(json.dumps(screen(sys.argv[1],sys.argv[2])))
