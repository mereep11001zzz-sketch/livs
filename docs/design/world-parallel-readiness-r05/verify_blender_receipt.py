"""Recheck Blender readback/replay after Blender resolved relative Python path in wrong working dir.
The original run is invalid for the two Blender subprocesses; preserve logs and receipt.
All other four track runs were exact. Use absolute script path and --python-exit-code 1,
assert explicit success markers and re-created measured outputs before issuing corrected receipt."""
import pathlib,subprocess,json,hashlib,os
P=pathlib.Path('.').resolve();R=P/'readback/restored';r=R/'root'
H=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
prior=json.loads((P/'INITIAL-VERIFICATION-NOT-VALID.json').read_text())
logs=(P/'verify-remote-initial.log').read_text()
assert 'could not be opened' in logs
for d in ['climate','contract','representative','supply']:assert 'track replay exact '+d in logs
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',LIVS_BLEND_DEST=str(P/'readback/replay-blend'))
for script,output,marker in [('blender_readback.py','BLENDER-READBACK.json','saved blend readback 66 exact'),('blender_import.py','BLENDER-IMPORT.json','Blender import/reopen 270 PASS')]:
 # Remove only detached replay output to prove fresh creation; frozen .blend untouched.
 q=r/output
 q.unlink()
 cp=subprocess.run(['blender','-b','-t','2','--python-exit-code','1','--python',str(r/script)],cwd=r,check=True,env=env,capture_output=True,text=True)
 (P/f'remote-{script}.log').write_text(cp.stdout+cp.stderr)
 assert marker in cp.stdout and q.is_file(),script
 assert H(q)==H(P/'root'/output),output
 print(marker,output,'exact')
# Exact original Blender bytes preserved, separately generated .blend assets in replay directory.
for f in ['A-alt78.blend','B-full-test-room.blend']:
 assert H(r/f)==H(P/'root'/f)
for f in prior['replayed_files']:assert H(R/f)==H(P/f),f
prior['initial_blender_replay_invalid_due_relative_script_path']=True
prior['blender_replay_corrected_absolute_paths']=True
prior['blender_exit_code_and_explicit_markers_verified']=True
prior['blender_import_measurements_exact']=True
prior['result']='EXACT ARCHIVE; 41 CORE REPLAY OUTPUTS EXACT INCLUDING CORRECTED ACTUAL BLENDER READBACK/IMPORT; DESIGN ONLY'
(P/'FINAL-VERIFICATION.json').write_text(json.dumps(prior,indent=2)+'\n')
print('Final receipt corrected',prior['replayed_exact'])
