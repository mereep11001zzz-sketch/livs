"""Artificial interaction-state specimen, not actual human/engine behavior."""
import json, copy, math
BASE = {"individual":"F01-fixture","world":"W1","version":3,"history":["past-01"],"family":["parent-01"],"knowledge":["K01"],"mark":{"id":"M-07","region":"cheek.L","u":0.40,"v":0.50,"diameter_mm":2.0,"opacity":0.55}}
# Artificial limits only; never use as human limits.
LIMITS={"u":(0.35,0.45),"v":(0.45,0.55),"diameter_mm":(1.5,2.5),"opacity":(0.4,0.7)}
class Editor:
 def __init__(self): self.original=copy.deepcopy(BASE); self.draft=copy.deepcopy(BASE); self.undo_stack=[]; self.redo_stack=[]; self.selected=None; self.error=None
 def select(self,region,mark_id):
  if (region, mark_id)!=(self.original["mark"]["region"],self.original["mark"]["id"]): self.error="selection"; return False
  self.selected=mark_id; self.error=None; return True
 def patch(self,changes,source="numeric"):
  if not self.selected: self.error="no_selection"; return False
  proposal=copy.deepcopy(self.draft)
  for k,v in changes.items():
   if k not in LIMITS or not isinstance(v,(int,float)) or not math.isfinite(v) or not LIMITS[k][0]<=v<=LIMITS[k][1]: self.error="out_of_range"; return False
   proposal["mark"][k]=v
  if proposal==self.draft: self.error=None; return True
  self.undo_stack.append(copy.deepcopy(self.draft)); self.redo_stack.clear(); self.draft=proposal; self.error=None; return True
 def undo(self):
  if not self.undo_stack: return False
  self.redo_stack.append(copy.deepcopy(self.draft)); self.draft=self.undo_stack.pop(); self.error=None; return True
 def redo(self):
  if not self.redo_stack: return False
  self.undo_stack.append(copy.deepcopy(self.draft)); self.draft=self.redo_stack.pop(); self.error=None; return True
 def reset(self):
  self.undo_stack.append(copy.deepcopy(self.draft)); self.redo_stack.clear(); self.draft=copy.deepcopy(self.original); self.error=None
 def commit(self,current):
  if current["individual"]!=self.original["individual"] or current["world"]!=self.original["world"] or current["version"]!=self.original["version"]: self.error="stale_revision"; return None
  result=copy.deepcopy(self.draft); result["version"]+=1; return result
def run():
 tests=[]
 def test(name,ok): tests.append({"name":name,"pass":bool(ok)})
 e=Editor(); test("no selection rejects",not e.patch({"u":0.42})); test("wrong target rejects",not e.select("cheek.R","M-07")); test("select exact mark",e.select("cheek.L","M-07"))
 test("direct gesture updates",e.patch({"u":0.42,"v":0.52},"direct")); test("slider reads same draft",e.draft["mark"]["u"]==0.42)
 test("numeric edit updates",e.patch({"diameter_mm":2.3},"numeric")); test("slider shares value",e.draft["mark"]["diameter_mm"]==2.3)
 test("slider edits same draft",e.patch({"opacity":0.62},"slider")); preserved=copy.deepcopy(e.draft)
 test("atomic out of range",not e.patch({"u":0.43,"diameter_mm":3.2}) and e.draft==preserved)
 test("nonfinite rejects",not e.patch({"u":float("nan")}) and e.draft==preserved)
 test("immutable mark ID rejects",not e.patch({"id":"other"}) and e.draft==preserved)
 test("original remains unchanged",e.original==BASE)
 test("undo",e.undo() and e.draft["mark"]["opacity"]==0.55)
 test("redo",e.redo() and e.draft==preserved)
 test("new edit clears redo",e.undo() and e.patch({"opacity":0.61}) and not e.redo())
 e.reset(); test("reset exact",e.draft==BASE)
 test("undo reset retains edit",e.undo() and e.draft["mark"]["opacity"]==0.61)
 stale=copy.deepcopy(BASE); stale["version"]=4; test("stale prevents commit",e.commit(stale) is None)
 wrong=copy.deepcopy(BASE); wrong["world"]="W2"; test("other world rejects",e.commit(wrong) is None)
 c=e.commit(BASE); test("correct commit",c is not None and c["version"]==4); test("history and ID unchanged",all(c[k]==BASE[k] for k in ["individual","world","history","family","knowledge"]) and c["mark"]["id"]==BASE["mark"]["id"])
 test("save reload draft identical",json.loads(json.dumps(c))==c)
 out={"scope":"synthetic UI state, no 3D/actual limits/game","tests":tests,"passed":sum(t["pass"] for t in tests),"total":len(tests),"fixture_limits":LIMITS,"base":BASE,"retained":preserved,"committed":c}
 return out
if __name__=="__main__":
 r=run();print(json.dumps(r,ensure_ascii=False,indent=2));assert r["passed"]==r["total"]
