"""Inspect a trusted local original, through the pinned repository's limited stdio MCP."""
import json, os, subprocess, sys, tempfile
from pathlib import Path


def inspect(src, target):
    server=Path(__file__).resolve().parents[4]/'tools/cloud/mcp/server.py'
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder=Path(tmp)/'m01'
        folder.mkdir()
        os.link(src,folder/'approved.blend')
        req=[('initialize',{'protocolVersion':'2025-06-18','capabilities':{},
                            'clientInfo':{'name':'LIVS-M01-probe','version':'1'}}),
             ('tools/list',{}),
             ('tools/call',{'name':'inspect_approved','arguments':{'asset_id':'m01'}})]
        data=''.join(json.dumps(dict(jsonrpc="2.0",id=i+1,method=m,params=p))+'\n'
                     for i,(m,p) in enumerate(req))
        result=subprocess.run([sys.executable,str(server)],env=dict(os.environ,LIVS_MCP_ROOT=tmp),
                              input=data,stdout=subprocess.PIPE,text=True,check=True)
        init,tools,inventory=[json.loads(r)['result'] for r in result.stdout.splitlines()]
        assert not inventory['isError'],inventory
        report=dict(server=init['serverInfo'],tools=[t['name'] for t in tools['tools']],
                    result=json.loads(inventory['content'][0]['text'])['report'])
        with target.open('x') as f:
            json.dump(report,f,indent=2)
            f.write('\n')
        print(report['server'],len(report['tools']),report['result']['mesh_objects'])


if __name__=='__main__':
    inspect(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
