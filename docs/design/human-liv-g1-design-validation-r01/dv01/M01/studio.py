"""Blender 4.3.2 用の形状受け渡しと中立灰色マテリアル。"""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portrait, stance, extremities
from forms import ease


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1.
    s.unit_settings.length_unit = 'MILLIMETERS'
    s.frame_start, s.frame_end = 1, 2
    return s


def gray(name, value, rough=.68, attribute=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (value, value, value, 1.)
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    bs.inputs["IOR"].default_value = 1.4
    bs.inputs["Roughness"].default_value = rough
    if attribute:
        col = mat.node_tree.nodes.new('ShaderNodeAttribute')
        col.attribute_name = attribute
        col.location = (bs.location.x-280, bs.location.y+60)
        mat.node_tree.links.new(col.outputs['Fac'], bs.inputs['Base Color'])
    return mat


def mesh(name, V, Q, T, collection=None):
    scene = bpy.context.scene
    m = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, m)
    (collection or scene.collection).objects.link(ob)
    m.vertices.add(len(V))
    m.vertices.foreach_set("co", (V*.001).astype("f4").ravel())
    idx = np.concatenate([Q.ravel(), T.ravel()]).astype('i4')
    m.loops.add(len(idx))
    m.loops.foreach_set("vertex_index", idx)
    start = np.concatenate([np.arange(len(Q))*4, np.arange(len(T))*3+4*len(Q)]).astype("i4")
    m.polygons.add(len(start))
    m.polygons.foreach_set("loop_start", start)
    m.polygons.foreach_set("use_smooth", np.ones(len(start), bool))
    m.update(calc_edges=True)
    if m.validate(verbose=True):
        raise RuntimeError('Invalid mesh: ' + name)
    return ob


def surface(V, Q, T):
    ob = mesh("Body", V, Q, T)
    x, y, z = V.T
    # 眉弓上の実形レリーフに沿った無彩色の値。目印はメッシュとともに動く。
    tone = np.full(len(V), .44)
    brow = (y > 53.+(portrait.FORWARD+stance.HEAD)) & (z > 1698.) & (z < 1721.) & (np.abs(x)<71.)
    dist = portrait.eyebrow(x[brow], z[brow], np.sign(x[brow]))
    tone[brow] -= .368*ease(dist, .36, -.55)
    rim = (y > 71. + (portrait.FORWARD+stance.HEAD)) & (z > 1680.) & (z < 1701.) & (np.abs(x)<58.)
    aperture = portrait.orbital(x[rim], z[rim], np.sign(x[rim]))[2]
    tone[rim] -= .12*ease(aperture, .87, .1)*ease(z[rim],1685.,1695.)
    lips = (y > 80.+(portrait.FORWARD+stance.HEAD)) & (z > 1598.) & (z < 1625.) & (np.abs(x)<34.5)
    dx=x[lips]+.65*ease(z[lips],1643.,1565.)
    _,h,up,down=portrait.lips(dx,z[lips],np.sign(x[lips]))
    tone[lips] -= .153*ease(np.maximum(h-up,-down-h),.6,-1.1)*ease(np.abs(dx),32.56,28.95)
    digits = ((z>683.) & (z<812.) & (np.abs(x)>225.)) | ((z<47.) & (y>96.))
    depth = y[digits]-stance.shift(x[digits],z[digits])
    tone[digits] += extremities.nail_tone(np.abs(x[digits]),depth,z[digits])
    g = ob.data.attributes.new("Clay", 'FLOAT', 'POINT')
    g.data.foreach_set("value", tone.astype("f4"))
    ob.data.materials.append(gray("Neutral clay", .44, attribute="Clay"))
    return ob


def eye(side, materials):
    """同一閉曲面に瞳孔・虹彩の領域を分ける。虹彩境界を正面で円とする。"""
    cx, cy, cz = portrait.eye_center(side)
    cy += (portrait.FORWARD+stance.HEAD)
    rx, ry, rz = portrait.EYE_R
    n = 96
    phi = np.arange(n)*2.*np.pi/n
    radial = 1./np.sqrt((np.cos(phi)/rx)**2 + (np.sin(phi)/rz)**2)
    radii = np.array([1.6, 3.0, 4.0, 4.5, 5.25, 6.2, 7.1, 7.94, 8.55, 8.86, 9.4, 10.4, 11.3])
    angle = np.arcsin(radii[:, None]/radial[None, :])
    extra = np.linspace(angle[-1], np.full(n, np.pi), 38)[1:-1]
    th = np.concatenate((angle, extra))
    v = np.stack((np.sin(th)*np.cos(phi)*radial+cx, np.cos(th)*ry+cy-portrait.EYE_SHEAR*np.sin(th)*np.cos(phi)*radial*side, np.sin(th)*np.sin(phi)*radial+cz),axis=-1).reshape(-1,3)
    poles = len(v)
    V = np.concatenate((v, [[cx,cy+ry,cz],[cx,cy-ry,cz]]))
    i = np.arange(poles-n)
    j = i//n*n+(i+1)%n
    Q = np.stack((i,j,j+n,i+n),axis=1)
    q = np.arange(n)
    a = np.stack((np.full(n,poles), (q+1)%n, q),axis=1)
    b = np.stack((np.full(n,poles+1), q+poles-n, (q+1)%n+poles-n),axis=1)
    ob = mesh('Eye.'+('R' if side>0 else 'L'), V, Q, np.concatenate((a,b)))
    for mat in materials:
        ob.data.materials.append(mat)
    idx = np.zeros(len(Q)+2*n, 'i4')
    idx[:2*n], idx[2*n:7*n], idx[7*n:8*n]=3, 1, 2
    idx[-2*n:-n] = 3
    ob.data.polygons.foreach_set("material_index", idx)
    return ob


def eyes():
    mats = [gray('Sclera', .418, .53), gray('Iris', .10, .39),
            gray('Limbus', .058, .46), gray('Pupil', .018, .34)]
    return [eye(side, mats) for side in (1.,-1.)]



def deliver(archive,destination):
    s = new_scene()
    with np.load(archive) as a:
        V,Q,T = a['V'],a['Q'],a['T']
        ob = surface(V,Q,T)
        eyes()
        col = bpy.data.collections.new("Underwear")
        s.collection.children.link(col)
        pants = mesh("Trunks",a['Vtr'],a['Qtr'],a['Ttr'],col)
        pants.data.materials.append(gray("Trunk knit",.24))
        pants['relation'] = 'Fitted closed shell. No pelvic motion in shoulder study.'
        ob.shape_key_add(name='Standing')
        key = ob.shape_key_add(name='A')
        key.data.foreach_set("co", (a["A"]*.001).astype('f4').ravel())
        key.value = 0.
        key.keyframe_insert("value",frame=1)
        key.value = 1.
        key.keyframe_insert("value",frame=2)
        s.frame_set(1)
        s.timeline_markers.new('Standing',frame=1)
        s.timeline_markers.new('A',frame=2)
        ob['role'] = 'Continuous adult M01 surface'
        s['revision'] = 'DV01-M01-06'
        s['source_art'] = 'c9d777bff939f41ff35353ca043510a573b4aaa0'
        s['authority'] = 'Design study only. No production approval.'
        s['axis'] = '+X anatomical right, +Y anterior, +Z superior'
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_distance = 3.
                area.spaces.active.region_3d.view_location = (0.,0.,.925)
                area.spaces.active.shading.color_type='MATERIAL'
        # 姿勢キーと無彩色の値を確定した後に、両姿勢の同じ頭部だけに適用する。
        from brow_release import install
        target = Path(destination).resolve()
        target.mkdir(parents=True,exist_ok=True)
        install(ob, target)
        # 第6稿までの実形状と台帳を照合してから、下眼瞼と頬だけを変える。
        import orbit_release
        orbit_release.install(s, ob, target)
        # 空シーンから再構成した同一個体の体表と下着へ第8稿の支持面を適用。
        import support_release
        support_release.install(s,target)
        # 元と同じ第8稿を得た場合のみ、目頭・顔の支持と前腋の修正に進む。
        import junction_release
        junction_release.install(s,target)
        bpy.ops.wm.save_as_mainfile(filepath=str(target/'source.blend'),compress=True,check_existing=False)


if __name__ == '__main__':
    deliver(*sys.argv[sys.argv.index('--')+1:])
