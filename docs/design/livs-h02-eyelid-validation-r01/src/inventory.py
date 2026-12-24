"""Send trusted copies to the pinned read-only Blender inventory tool over stdio."""
import json,os,shutil,subprocess,sys,tempfile,hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SERVER=ROOT.parents[2]/'tools/cloud/mcp/server.py'

def call(proc,index,method,params):
    packet=dict(jsonrpc='2.0',id=index,method=method,params=params)
    proc.stdin.write(json.dumps(packet)+'\n')
    proc.stdin.flush()
    response=json.loads(proc.stdout.readline())
    assert response.get('id')==index and 'error' not in response, response
    return response['result']

def main(orig,out):
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        server=subprocess.Popen([sys.executable,str(SERVER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                text=True,env=dict(os.environ,LIVS_MCP_ROOT=tmp))
        try:
            welcome=call(server,1,'initialize',{'protocolVersion':'2025-06-18'})
            schema=call(server,2,'tools/list',{})
            assert any(t['name']=='inspect_approved' for t in schema['tools'])
            sources=sorted(orig.glob('*.blend'))
            assert sources
            for j,src in enumerate(sources,3):
                asset=src.stem.lower()
                folder=Path(tmp)/asset
                folder.mkdir()
                dest=folder/'approved.blend'
                shutil.copyfile(src,dest)
                response=call(server,j,'tools/call',dict(name='inspect_approved',arguments=dict(asset_id=asset)))
                assert not response.get('isError'),response
                result=json.loads(response['content'][0]['text'])
                assert json.loads((folder/result['file']).read_text())==result['report']
                assert src.read_bytes()==dest.read_bytes()
                actual=result['report']['mesh_objects']
                assert 'H02.Surface' in actual
                body=dict(protocol=welcome,operation='inspect_approved',source=src.name,
                          sha256=hashlib.sha256(src.read_bytes()).hexdigest(),result=result)
                (out/(src.stem+'.json')).write_text(json.dumps(body,indent=2)+'\n')
                print('INVENTORY',src.name,len(actual),sum(actual.values()),flush=True)
        finally:
            server.stdin.close()
            assert server.wait(timeout=10)==0

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
