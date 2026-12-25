"""Existing read-only MCP inventory, CLI imaging and independent file reopening."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from common import ROOT, RULES, load, require, save, file_sha, digest


def blender(script, args, blend=None):
    cmd=['blender','-b','--factory-startup','--disable-autoexec','-t','4','--python-exit-code','1']
    if blend:
        cmd.append(str(blend))
    p=subprocess.run(cmd+['-P',str(ROOT/script),'--',*map(str,args)],capture_output=True,text=True)
    if p.returncode:
        raise RuntimeError(p.stdout[-1700:]+p.stderr[-1200:])


def inventory(path):
    with tempfile.TemporaryDirectory() as folder:
        directory=Path(folder)/'artifact'
        directory.mkdir()
        shutil.copyfile(path,directory/'approved.blend')
        messages=[dict(jsonrpc='2.0',id=i+1,method=k,params=v) for i,(k,v) in enumerate([
            ('initialize',{}),('tools/list',{}),
            ('tools/call',dict(name='inspect_approved',arguments=dict(asset_id='artifact')))])]
        import sys
        result=subprocess.run([sys.executable,str(ROOT.parent/'mcp/server.py')],
               env=dict(os.environ,LIVS_MCP_ROOT=folder),check=True,capture_output=True,text=True,
               input=''.join(json.dumps(q)+'\n' for q in messages))
        a,b,c=[json.loads(line)['result'] for line in result.stdout.splitlines()]
        require(not c['isError'],'MCP inspection failed')
        meshes=json.loads(c['content'][0]['text'])['report']['mesh_objects']
        require(len(meshes)==65 and 'Envelope' in meshes,'expected envelope and 64 regions')
        return dict(server=a['serverInfo'],tool='inspect_approved',advertised=len(b['tools']),
                    meshes=meshes)


def contacts(folder):
    blender('contact_audit.py',[folder/'geometry.npz',folder/'contact.json'])


def inspect(folder,output,graph):
    out=Path(output)
    blend=folder/'model.blend'
    if out==folder:
        blender('blender_view.py',[folder,'reload'],blend)
    else:
        out.mkdir(parents=True,exist_ok=False)
        for name in ('graph.json','geometry.npz'):
            os.link(folder/name,out/name)
        blender('blender_view.py',[out,'reload'],blend)
    check=load(out/'reload.json')
    require(check==load(folder/'render.json'),'changed editable source on reopen')
    require(check['geometry_sha']==graph['geometry_sha'],'model/source mismatch')
    r=inventory(blend)
    save(out/'inventory.json',dict(**r,original_sha256=file_sha(blend)))


def capture(folder,spec,graph,solids,data,master=True):
    measure=load(folder/'measure.json')
    require(not measure['failures'] and measure['geometry_sha']==graph['geometry_sha'],
            'numeric gate not cleared')
    check=load(folder/'contact.json')
    require(check['geometry_sha256']==file_sha(folder/'geometry.npz') and check['passed'],
            'contact gate not cleared')
    require(check['checker_sha256']==file_sha(ROOT/'contact_audit.py'),'audit checker changed')
    t=time.monotonic()
    blender('blender_view.py',[folder,'master' if master else 'view'])
    render_elapsed=time.monotonic()-t
    if master:
        inspect(folder,folder,graph)
    images=sorted((folder/'renders').glob('*.png'))
    report=dict(revision=graph['body_revision'],shape=graph['geometry_sha'],camera=digest(RULES['camera']),
                render_seconds=render_elapsed,inspect_seconds=time.monotonic()-t-render_elapsed,
                images={p.name:file_sha(p) for p in images})
    save(folder/'images.json',report)
    print(folder,len(images),'images, render s',round(render_elapsed,2),'master',master)
