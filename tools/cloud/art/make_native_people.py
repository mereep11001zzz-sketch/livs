"""Create two original synthetic human skin fixtures for LIVS (Blender 4.x)."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

NAMES = ("Hips", "Spine", "Neck", "Head", "Thigh.L", "Shin.L", "Foot.L",
         "Thigh.R", "Shin.R", "Foot.R", "UpperArm.L", "Forearm.L", "Hand.L",
         "UpperArm.R", "Forearm.R", "Hand.R")
PROFILES = {
    "fixture-m": dict(height=1.81, pelvis=.17, shoulders=.24, waist=.158, leg=.066, arm=.048,
                      head=(.101,.082,.131), skin=(.50,.27,.16), hair=(.043,.028,.022),
                      top=(.076,.27,.33), shorts=(.034,.048,.079)),
    "fixture-f": dict(height=1.66, pelvis=.177, shoulders=.191, waist=.130, leg=.062, arm=.040,
                      head=(.093,.078,.124), skin=(.72,.43,.29), hair=(.19,.057,.027),
                      top=(.45,.10,.16), shorts=(.057,.062,.095)),
}


def material(label, color, rough=.72):
    m = bpy.data.materials.new(label)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    pbr = m.node_tree.nodes.get("Principled BSDF")
    pbr.inputs["Base Color"].default_value = (*color, 1.0)
    pbr.inputs["Roughness"].default_value = rough
    return m


class Skin:
    def __init__(self):
        self.points, self.faces, self.colors, self.weights = [], [], [], []

    def rings(self, rails, mat, spokes=12, pose=lambda x: x):
        from math import cos, sin, tau
        start = len(self.points)
        for cx, cy, z, rx, ry, weights in rails:
            for j in range(spokes):
                a = j * tau / spokes
                self.points.append(tuple(pose((cx + rx*cos(a), cy + ry*sin(a), z))))
                self.weights.append(weights)
        self.face(tuple(start+i for i in reversed(range(spokes))), mat)
        for k in range(len(rails)-1):
            lo = start+k*spokes
            hi = lo+spokes
            for j in range(spokes):
                n = (j+1) % spokes
                self.face((lo+j, lo+n, hi+n, hi+j), mat)
        hi = start+(len(rails)-1)*spokes
        self.face(tuple(hi+i for i in range(spokes)), mat)

    def face(self, vertices, mat):
        self.faces.append(vertices)
        self.colors.append(mat)

    def ell(self, at, radii, mat, bone, *, scale=1.0, count=8, spokes=16):
        from math import sin, cos, pi
        cx, cy, cz = at
        rx, ry, rz = (v*scale for v in radii)
        # Small caps rather than pole duplicates: nonzero mesh area, smooth silhouette.
        rails = [(cx, cy, cz + rz*sin(a), rx*cos(a), ry*cos(a), {bone:1.0})
                 for a in ((i / count - .5) * 3.10 for i in range(count+1))]
        self.rings(rails, mat, spokes)

    def limb(self, anchors, radii, names, material_ids):
        from mathutils import Vector
        a, b, c = map(Vector, anchors)
        root, tip = names
        # The transition loops share weights on both adjacent bones.
        values = [
            (a.lerp(b, -.06), radii[0]*.58,{root:1}),
            (a.lerp(b, .12), radii[0],{root:1}),
            (a.lerp(b, .46), radii[0]*.93,{root:1}),
            (a.lerp(b, .82), radii[1]*1.08,{root:.86,tip:.14}),
            (b, radii[1],{root:.5,tip:.5}),
            (b.lerp(c, .18), radii[1]*1.02,{root:.14,tip:.86}),
            (b.lerp(c, .52), radii[2]*1.12,{tip:1}),
            (b.lerp(c, 1.03), radii[2]*.70,{tip:1}),
        ]
        before = len(self.colors)
        self.rings([(p.x,p.y,p.z,r,r*.91,w) for p,r,w in reversed(values)], material_ids[0])
        if len(material_ids) > 1:
            # Four highest rings carry the opaque shorts. Rest stays bare.
            first_up = before + 1 + 4 * 12
            for idx in range(first_up, len(self.colors)):
                self.colors[idx] = material_ids[1]

    def commit(self, label, mats):
        mesh=bpy.data.meshes.new(label+"Skin")
        mesh.from_pydata(self.points, [], self.faces)
        mesh.update()
        obj=bpy.data.objects.new(label+"Skin",mesh)
        bpy.context.collection.objects.link(obj)
        for m in mats:
            mesh.materials.append(m)
        for face, color in zip(mesh.polygons,self.colors):
            face.material_index=color
            face.use_smooth=True
        groups={name:obj.vertex_groups.new(name=name) for name in NAMES}
        for idx, weights in enumerate(self.weights):
            if abs(sum(weights.values()) - 1.0) > 1e-6:
                raise RuntimeError("invalid weights")
            for name, weight in weights.items():
                groups[name].add([idx], weight, "REPLACE")
        return obj


def build(label):
    p=PROFILES[label]
    h=p["height"]
    k=h/1.81
    W=lambda z:z*k
    hip=(0,0,W(.89))
    assets=Skin()
    palette=[material("Skin",p["skin"]), material("Hair",p["hair"]),
             material("Fixture tank",p["top"]), material("Fixture shorts",p["shorts"]),
             material("Eye white",(.92,.92,.91)), material("Eye detail",(.017,.023,.026)),
             material("Lips",tuple(c*s for c,s in zip(p["skin"],(.82,.60,.66))))]
    bones={"Hips":(hip,(0,0,W(1.02)),None),
           "Spine":((0,0,W(1.02)),(0,0,W(1.45)),"Hips"),
           "Neck":((0,0,W(1.45)),(0,0,W(1.58)),"Spine"),
           "Head":((0,0,W(1.58)),(0,0,W(1.78)),"Neck")}
    zc=W(1.665)
    hx,hy,hz=p["head"]
    torso=[(.87,p["pelvis"]*.80,.083,{"Hips":1}),
           (.93,p["pelvis"],.105,{"Hips":1}),
           (1.01,p["pelvis"]*.95,.093,{"Hips":.8,"Spine":.2}),
           (1.11,p["waist"],.089,{"Hips":.25,"Spine":.75}),
           (1.23,p["waist"]*1.09,.103,{"Spine":1}),
           (1.37,p["shoulders"]*.84,.103,{"Spine":1}),
           (1.44,p["shoulders"]*.93,.083,{"Spine":1}),
           (1.49,.065,.054,{"Spine":.75,"Neck":.25})]
    start=len(assets.colors)
    assets.rings([(0,0,W(z),rx,ry,weights) for z,rx,ry,weights in torso],2,20)
    for idx in range(start, start + 1 + 2*20): assets.colors[idx]=3
    assets.ell((0,0,W(1.50)),(.058,.048,W(.091)),0,"Neck")
    assets.ell((0,-.008,zc),(hx,hy,hz),0,"Head")
    assets.ell((0,-hy-.004,zc-W(.018)),(.026,.032,.033),0,"Head",count=6)
    assets.ell((0,-hy-.022,zc-W(.061)),(.034,.008,.007),6,"Head",count=4)
    for s,side in ((-1,"L"),(1,"R")):
        assets.ell((s*hx*.97,-.001,zc-W(.009)),(.018,.024,.038),0,"Head",count=6)
        assets.ell((s*hx*.45,-hy*.89,zc+W(.021)),(.030,.014,.015),4,"Head",count=6)
        assets.ell((s*hx*.45,-hy*1.03,zc+W(.021)),(.013,.0065,.012),5,"Head",count=5)
        assets.ell((s*hx*.40,-hy*.83,zc+W(.049)),(.030,.007,.005),1,"Head",count=4)
    assets.ell((0,.014,zc+hz*.44),(hx*1.045,hy*1.06,hz*.68),1,"Head",count=9)
    if label == "fixture-f":
        for s in (-1,1):
            assets.ell((s*hx*.88,.038,zc-W(.078)),(.042,.061,W(.144)),1,"Head",count=7)
        assets.ell((0,.049,zc-W(.075)),(hx*.86,hy*.64,W(.124)),1,"Head")
    else:
        assets.ell((-.043,-.021,zc+hz*.76),(hx*.62,hy*.79,hz*.37),1,"Head")
        assets.ell((.036,-.007,zc+hz*.71),(hx*.62,hy*.72,hz*.42),1,"Head")
    for s,side in ((-1,"L"),(1,"R")):
        upper=(s*p["pelvis"]*.59,0,W(.94))
        knee=(s*p["pelvis"]*.60,-.014,W(.48))
        ankle=(s*p["pelvis"]*.66,-.009,.082)
        toe=(ankle[0],-.127,.052)
        thigh,shin,foot=(n+"."+side for n in ("Thigh","Shin","Foot"))
        bones.update({thigh:(upper,knee,"Hips"),shin:(knee,ankle,thigh),foot:(ankle,toe,shin)})
        assets.limb((upper,knee,ankle),(p["leg"]*1.13,p["leg"]*.70,p["leg"]*.61),(thigh,shin),(0,3))
        assets.ell((ankle[0],-.046,.050),(.049,.087,.05),0,foot,count=7)
        shoulder=(s*p["shoulders"],0,W(1.409))
        elbow=(s*(p["shoulders"]+.108),.007,W(1.16))
        wrist=(s*(p["shoulders"]+.154),-.006,W(.945))
        hand_end=(s*(p["shoulders"]+.181),-.016,W(.875))
        up,fore,hand=(n+"."+side for n in ("UpperArm","Forearm","Hand"))
        bones.update({up:(shoulder,elbow,"Spine"),fore:(elbow,wrist,up),hand:(wrist,hand_end,fore)})
        assets.ell(shoulder,(p["arm"]*1.2,p["arm"],W(.079)),2,up)
        assets.limb((shoulder,elbow,wrist),(p["arm"],p["arm"]*.78,p["arm"]*.57),(up,fore),(0,))
        assets.ell((wrist[0]+s*.013,-.012,W(.903)),(.028,.030,W(.061)),0,hand,count=6)
    body=assets.commit(label,palette)
    data=bpy.data.armatures.new(label+"Armature")
    rig=bpy.data.objects.new(label+"Rig",data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name in NAMES:
        head,tail,parent=bones[name]
        bone=data.edit_bones.new(name)
        bone.head,bone.tail=head,tail
        if parent: bone.parent=data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    mod=body.modifiers.new("LIVS native skin","ARMATURE")
    mod.object=rig
    body.parent=rig
    rig.show_in_front=True
    rig["asset_type"]="original synthetic runtime fixture, not approved concept art"
    bpy.context.scene.unit_settings.system="METRIC"
    bpy.context.scene.unit_settings.scale_length=1
    bpy.ops.object.select_all(action="DESELECT")
    return rig,body


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path,help="new directory")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    for label in PROFILES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rig,body=build(label)
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(("NativeSyntheticM-M01" if label == "fixture-m" else "NativeSyntheticF-F01")+".blend")))
        rig.select_set(True)
        body.select_set(True)
        status=bpy.ops.export_scene.gltf(filepath=str(out/(("NativeSyntheticM-M01" if label == "fixture-m" else "NativeSyntheticF-F01")+".glb")),export_format="GLB",
            use_selection=True,export_animations=False,export_skins=True,export_morph=False,
            export_yup=True,export_cameras=False,export_lights=False)
        if "FINISHED" not in status:
            raise RuntimeError("failed to export "+label)
        print(json.dumps({"asset":label,"bones":len(rig.data.bones),"vertices":len(body.data.vertices),
                           "faces":len(body.data.polygons),"blender":bpy.app.version_string}))

if __name__=="__main__":
    main()

