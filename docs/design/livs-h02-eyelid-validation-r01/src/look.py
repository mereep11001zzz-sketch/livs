"""Reusable Principled graphs bound to stable mesh coordinates."""
import bpy
from mathutils.bvhtree import BVHTree
from finish import *

def colorize(ob,colors,kind):
    mat=ob.data.materials[0]
    color=ob.data.color_attributes.new(name='H02.Color',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',np.ascontiguousarray(np.c_[colors,np.ones(len(colors))],dtype='f').ravel())
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    p=nodes.get('Principled BSDF')
    a=nodes.new('ShaderNodeVertexColor')
    a.location=(-600,240)
    a.layer_name=color.name
    link(a.outputs['Color'],p.inputs['Base Color'])
    if kind=='skin':
        tex=nodes.new('ShaderNodeTexNoise')
        tex.location=(-520,-60)
        tex.inputs['Scale'].default_value=185.
        tex.inputs['Detail'].default_value=2.5
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-250,-40)
        bump.inputs['Strength'].default_value=.22
        bump.inputs['Distance'].default_value=.045
        link(tex.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],p.inputs['Normal'])
        p.inputs['Subsurface Weight'].default_value=.022
        p.inputs['Subsurface Scale'].default_value=.97
    return p

def dress(v,ix,eyes,mesh,material,brow_source=None):
    # For the partial-coverage control only, anchor the eyebrow geometry to the
    # very same surface used by the paired previous example.
    target=v if brow_source is None else brow_source
    tree=BVHTree.FromPolygons(target.tolist(),chart_faces(ix).tolist())
    ob=mesh('H02.Surface',v,chart_faces(ix),material('Skin | orbit',eyes['L']['p']['skin'],.57,.23))
    colorize(ob,attr_skin(v,ix,eyes),'skin')
    actors={ob.name:ob}
    for idx,e in zip(ix,eyes.values()):
        side=e['side']
        p=e['p']
        pts,fs,fans,colors=optical(e)
        globe=mesh('Globe.'+side,pts,fs.tolist()+fans.tolist(),material('Iris.'+side,p['iris'],.255,.21))
        globe.location=e['center']
        bsdf=colorize(globe,colors,'globe')
        bsdf.inputs['Coat Weight'].default_value=.39+e['q'](27)
        bsdf.inputs['Coat Roughness'].default_value=.095
        bsdf.inputs['Coat IOR'].default_value=1.38
        actors[globe.name]=globe
        v0,v1=brow(e,tree)
        for label,col,rough,geom in [
           ('Brow',p['hair'],.70,v0),
           ('Locks',np.asarray(p['hair'])*1.20,.49,v1),
           ('Lashes',(.015,.007,.005),.45,lashes(e,v[idx]))]:
            mat=material(label+'.'+side,col,rough,.23)
            obj=mesh(label+'.'+side,*geom,mat)
            actors[obj.name]=obj
    return actors
