extends Node3D

const CREAM = "ffedce"
const TIMBER = "a05e3c"
const OAK = "d69860"
const DARK = "26464d"
var mats = {}
var vase

func mat(col, glow=false):
    var key = col+str(glow)
    if not mats.has(key):
        var m = StandardMaterial3D.new()
        m.albedo_color = Color(col)
        if glow:
            m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
        m.roughness = .83
        mats[key] = m
    return mats[key]

func place(mesh, pos, col, glow=false):
    var o = MeshInstance3D.new()
    o.mesh = mesh
    o.material_override = mat(col,glow)
    add_child(o)
    o.position = pos
    if glow:
        o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    return o

func collider(pos, dims):
    var body = StaticBody3D.new()
    var c = CollisionShape3D.new()
    c.shape = BoxShape3D.new()
    c.shape.size = dims
    add_child(body)
    body.position = pos
    body.add_child(c)

func box(x,y,z,w,h,d,col,solid=false,glow=false):
    var m = BoxMesh.new()
    m.size = Vector3(w,h,d)
    var p = Vector3(x,y,z)
    if solid:
        collider(p,m.size)
    return place(m,p,col,glow)

func orb(x,y,z,w,h,d,col,glow=false):
    var m = SphereMesh.new()
    m.radial_segments = 24
    m.rings = 12
    var o = place(m,Vector3(x,y,z),col,glow)
    o.scale = Vector3(w,h,d)
    return o

func drum(x,y,z,r,h,col,taper=1.0):
    var m = CylinderMesh.new()
    m.top_radius = r
    m.bottom_radius = r*taper
    m.height = h
    return place(m,Vector3(x,y,z),col)

func plant(x,y,z,s):
    drum(x,y+.23*s,z,.32*s,.46*s,"c16a45",.72)
    drum(x,y+.447*s,z,.35*s,.08*s,"f39657")
    drum(x,y+.49*s,z,.315*s,.02*s,TIMBER)
    for i in 11:
        var a = i*2.4
        var r = (.13+.03*i)*s
        var leaf = orb(x+cos(a)*r,y+(1.36-.053*i)*s,z+sin(a)*r,.3*s,(1.31-.031*i)*s,.19*s,["24796a","59984d","94b452"][i%3])
        leaf.rotation = Vector3(0,-a,-.23-.093*i)
    if y==0:
        collider(Vector3(x,.55,z),Vector3(.9,3.1,.9))

func shadow(parent,x,z,w,d):
    var plane = MeshInstance3D.new()
    plane.mesh = PlaneMesh.new()
    plane.mesh.size = Vector2(w,d)
    var m = StandardMaterial3D.new()
    var tex = GradientTexture2D.new()
    tex.gradient = Gradient.new()
    tex.gradient.colors = PackedColorArray([Color("0b203c95"),Color("0b203c00")])
    tex.fill = GradientTexture2D.FILL_RADIAL
    tex.fill_from = Vector2(.5,.5)
    tex.fill_to = Vector2(.99,.5)
    m.albedo_texture = tex
    m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    plane.material_override = m
    plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    plane.position = Vector3(x,.033,z)
    parent.add_child(plane)

func furnish(color):
    shadow(self,1.65,-1.66,2.3,2.1)
    shadow(self,-3.58,-4.2,5.5,2.65)
    var env = WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color("98def6")
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color("ffeedc")
    env.environment.ambient_light_energy = .63
    add_child(env)
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-37,146,0)
    light.light_energy = 1.35
    light.light_color = Color("ffe0b1")
    light.shadow_enabled = true
    light.directional_shadow_max_distance = 26
    add_child(light)
    var fill = OmniLight3D.new()
    add_child(fill)
    fill.position = Vector3(1.8,3.7,3.3)
    fill.light_color = Color("fff4df")
    fill.light_energy = 2.4
    fill.omni_range = 10
    fill.omni_attenuation = 1.15
    # Seascape seen through the three bays.
    box(0,-1,-23,100,.2,38,"46b6c3",false,true)
    box(0,-1.6,-42,110,5,1,"6bbfd2",false,true)
    for i in 12:
        orb(-26+i*4.7,1.2+sin(i*3.6)*2,-44,12,5+cos(i)*3,7,"85c7d6",true)
        orb(-17+i*3.7,4.3+sin(i*.8),-29,6,1.3+cos(i),3,"fffcdf",true)
    for i in 26:
        box(9*sin(21*i),-.88,-8-.64*i,1.3+.7*sin(i),.02,.16,"a1e7df",false,true)
    for i in 24:
        box(0,-.07,-5.75+i*.5,14,.14,.493,["e0ad79","dda271","e8b680","e2a974"][i%4])
    collider(Vector3(0,-.1,0),Vector3(14,.2,12))
    box(0,2.5,6,14,5,.18,"bacdc0",true)
    collider(Vector3(0,2.5,5.82),Vector3(14,5,.4))
    collider(Vector3(0,2.5,-6),Vector3(14,5,.16))
    box(0,.41,-6,14,.82,.24,"528c89")
    box(0,.85,-5.91,14,.12,.51,OAK)
    box(0,4.65,-6,14,.75,.25,CREAM)
    box(0,5,0,14,.15,12,CREAM)
    for x in [-6.8,-4.2,-1.4,1.4,4.2,6.8]:
        box(x,2.65,-6,.16,3.7,.23,TIMBER)
    box(0,3.75,-6,14,.09,.17,TIMBER)
    for s in [-1,1]:
        box(7*s,2.5,0,.16,5,12,"d1dfce",true)
        box(6.87*s,.19,0,.2,.38,12,TIMBER)
        for z in [-5.76,-2,2,5.75]:
            box(6.8*s,2.5,z,.23,5,.23,OAK)
            box(0,4.8,z,14,.36,.26,TIMBER)
        plant(5.97*s,0,-4.63,1.5)
        plant(5.88*s,0,4.86,1.06)
        for i in 5:
            box(s*(5.01+.37*i),2.53,-5.7,.385,4.4,.24,["f0ad53","ffcd7a"][i%2])
    # Woven rug, cushions and shelves.
    for i in 4:
        box(-.4,.005+i*.005,.15,7.75-i*.24,.01,5.3-i*.24,["20616a","ffe2a1","227078","35868b"][i])
    for i in 21:
        for s in [-1,1]:
            box(-.4+s*3.96,.013,-2.25+i*.24,.18,.018,.11,CREAM)
    for x in [-4.88,-2.28]:
        for z in [-4.67,-3.72]:
            drum(x,.23,z,.085,.46,TIMBER)
    box(-3.58,.44,-4.2,3.64,.31,1.45,TIMBER)
    collider(Vector3(-3.58,.66,-4.2),Vector3(3.72,1.32,1.47))
    for i in 3:
        box(-4.71+1.13*i,.71,-4.11,1.105,.29,1.19,"e68252")
        box(-4.71+1.13*i,1.08,-4.74,1.105,1,.38,"d96946").rotation.x=-.13
    for s in [-1,1]:
        box(-3.58+s*1.8,.87,-4.13,.17,.81,1.4,OAK)
        box(-3.58+s*1.25,1.17,-4.21,.62,.69,.26,CREAM if s==-1 else "fbc24a").rotation=Vector3(-.24,0,s*.22)
    box(6.12,1.32,-1,1,2.64,4,TIMBER,true)
    for i in 4:
        box(5.6,.42+i*.63,-1,.08,.54,3.78,DARK)
        for j in 16:
            var h=.27+.18*abs(sin(i+j*17))
            box(5.49,.15+i*.63+h*.5,-2.71+.222*j,.41,h,.17,["f19748","ead7a1","5c9d8a","c45442","ecd1ad"][(i*3+j*7)%5])
    plant(6,2.64,0,.75)
    for x in [-4,0,4]:
        box(x,2.61,5.83,2.04,2.53,.12,TIMBER)
        box(x,2.61,5.74,1.86,2.35,.07,CREAM)
        orb(x,2.99,5.68,1,1,.06,"fbb047")
        box(x,2.1,5.66,1.57,.68,.07,"318d8c")
    plant(-5.65,0,.6,1.4)
    # A single imported, versioned prop.
    var x = 1.65
    var z = -1.66
    drum(x,.12,z,.65,.24,TIMBER)
    drum(x,.64,z,.53,1.04,"f4d7a1",.9)
    drum(x,1.18,z,.67,.12,OAK)
    collider(Vector3(x,.73,z),Vector3(1.21,2.9,1.21))
    vase = preload("res://vase.glb").instantiate()
    add_child(vase)
    vase.position = Vector3(x,1.24,z)
    vase.scale = Vector3.ONE*1.23
    vase.get_child(0).material_override = mat(color)
    for i in 3:
        var u = -3.8+i*3.8
        drum(u,4.27,-3,.018,1.4,DARK)
        drum(u,3.53,-3,.19,.44,"397a77",2.17)
        orb(u,3.3,-3,.35,.31,.35,"ffeda6",true)
