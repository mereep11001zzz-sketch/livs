"""Ask only the approved inspection tool to reopen the actual file over MCP stdio."""
import json, os, subprocess, sys, shutil, tempfile, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[5]
def run(folder):
    original=folder/'study.blend'
    readback=json.loads((folder/'readback.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        place=Path(tmp)/'study'
        place.mkdir()
        staged=place/'approved.blend'
        shutil.copyfile(original,staged)
        with staged.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        assert sha==readback['blend_sha256']
        p=subprocess.Popen([sys.executable,'-B',str(ROOT/'tools/cloud/mcp/server.py')],text=True,
          stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=dict(os.environ,LIVS_MCP_ROOT=tmp))
        def req(i,method,params):
            p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=i,method=method,params=params))+'\n');p.stdin.flush()
            answer=json.loads(p.stdout.readline())
            assert answer['id']==i and 'result' in answer,answer
            return answer['result']
        try:
            server=req(1,'initialize',{'protocolVersion':'2025-06-18'})
            assert 'inspect_approved' in [t['name'] for t in req(2,'tools/list',{})['tools']]
            result=req(3,'tools/call',dict(name='inspect_approved',arguments=dict(asset_id='study')))
            assert not result['isError'],result
        finally:
            p.stdin.close()
            p.wait(timeout=8)
        report=json.loads((place/'approved-inspection.json').read_text())
        assert 'Body' in report['mesh_objects']
        out=dict(sha256=sha,connection='stdio',server=server['serverInfo'],tool='inspect_approved',result=report)
        (folder/'mcp-inventory.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
        print(report['note'],len(report['mesh_objects']),'meshes.')
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
