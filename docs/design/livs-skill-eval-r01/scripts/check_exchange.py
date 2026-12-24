"""Approved-only MCP inventory plus an independent reader for this particular uncompressed GLB."""
import json,os,shutil,struct,sys,tempfile,subprocess as sp,hashlib
from pathlib import Path as P
import numpy as np
from scipy.spatial import cKDTree
from packs import REPO

def glb(folder):
    expected=json.loads((folder/'mesh.json').read_text())
    b=(folder/'s01.glb').read_bytes()
    assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b))
    n,tag=struct.unpack_from('<I4s',b,12)
    assert tag==b'JSON'
    j=json.loads(b[20:n+20])
    size,tag=struct.unpack_from('<I4s',b,n+20)
    assert tag==b'BIN\0' and n+28+size==len(b)
    assert len(j['meshes'])==1 and len(j['nodes'])==1 and len(j['buffers'])==1
    assert 'uri' not in j['buffers'][0]
    mesh=j['meshes'][0]
    p,=mesh['primitives']
    assert mesh['weights']==[1] and mesh['extras']['targetNames']==['Local basin']
    def array(a,component,count,cols):
        v=j['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and v['buffer']==0
        typ={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[component]
        offset=a.get('byteOffset',0)
        assert offset+np.dtype(typ).itemsize*cols*count<=v['byteLength']
        return np.frombuffer(b,dtype=typ,count=count*cols,
                        offset=n+28+v.get('byteOffset',0)+offset).reshape(-1,cols)
    def read(idx):
        a=j['accessors'][idx]
        cols={'VEC3':3,'SCALAR':1}[a['type']]
        comp=a['componentType']
        data=(array(a,comp,a['count'],cols).copy() if 'bufferView' in a
              else np.zeros((a['count'],cols),dtype=np.float32))
        if 'sparse' in a:
            patch=a['sparse']
            ids=array(patch['indices'],patch['indices']['componentType'],patch['count'],1).ravel()
            assert np.all(np.diff(ids.astype(int))>0) and ids[-1]<len(data)
            data[ids]=array(patch['values'],comp,patch['count'],cols)
        return data
    v=read(p['attributes']['POSITION'])+read(p['targets'][0]['POSITION'])
    mm=v[:,[0,2,1]].astype(float)*[1000,-1000,1000]
    d,ids=cKDTree(expected['mm']).query(mm)
    assert len(set(ids))==len(mm)==len(expected['mm']) and d.max()<0.00005
    triangles=ids[read(p['indices']).reshape(-1,3)]
    def oriented(rows):
        return sorted(min((a,b,c),(b,c,a),(c,a,b))for a,b,c in rows)
    assert oriented(triangles)==oriented(expected['triangles'])
    return {'sha256':hashlib.sha256(b).hexdigest(),'vertices':len(mm),'triangles':len(triangles),
            'max_error_mm':float(d.max()),'oriented_triangle_set_equal':True,'morph_weight':1}

def run(folder):
    check=glb(folder)
    with tempfile.TemporaryDirectory() as tmp:
        asset=P(tmp)/'s01'
        asset.mkdir()
        shutil.copyfile(folder/'s01.blend',asset/'approved.blend')
        data=[dict(jsonrpc='2.0',method='initialize',params={'protocolVersion':'2025-06-18'},id=1),
              dict(jsonrpc='2.0',method='tools/call',params={'name':'inspect_approved','arguments':{'asset_id':'s01'}},id=2)]
        output=sp.check_output([sys.executable,REPO/'tools/cloud/mcp/server.py'],
                input=''.join(json.dumps(x)+'\n' for x in data),text=True,env=dict(os.environ,LIVS_MCP_ROOT=tmp))
        hello,reply=[json.loads(x)['result'] for x in output.splitlines()]
        assert not reply['isError'],reply
        inv=json.loads((asset/'approved-inspection.json').read_text())
        assert list(inv['mesh_objects'].values())==[check['vertices']]
    evidence={'glb':check,'server':hello['serverInfo'],'inspect_approved':inv}
    (folder/'exchange.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('EXCHANGE',evidence)
if __name__=='__main__':
    run(P(sys.argv[1]))
