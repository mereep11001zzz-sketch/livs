extends SceneTree
# Fixed actors, interpolation-independent seed. Use snapshots of the full
# stride (including transfer and both sides of the swing) for both LODs.
var folder=OS.get_environment("KNEE_PROBE")
var log_file
var frame=0
var peak=0.
var comparisons=0

func _initialize():call_deferred("run")
func sample(a,cycle,ids,case_id,phase,bend):
    a.speed=1./30.
    a.pose(cycle.signal_arm,bend,0.,0.,0.,0.,0.,0.,null,0.,0.,cycle)
    var tr=a.transforms()
    # Independent check against the original general-purpose path.
    var levels=[9.,9.,9.,9.]
    var lod=int(a.far_view)
    for j in a.soles[lod]:
        var v=a.deform(j,tr)
        var k=2*int(v.x>0.)+int(a.orig[lod][j].z>.040)
        levels[k]=minf(levels[k],v.y*a.scale.y+a.position.y)
        comparisons+=1
    for k in 4:peak=maxf(peak,absf(levels[k]-a.region_height[k]))
    assert(peak<.000001)
    var raw=PackedVector3Array()
    for j in ids:raw.append(a.deform(j,tr))
    for joint in tr:raw.append_array([joint.basis.x,joint.basis.y,joint.basis.z,joint.origin])
    var file=FileAccess.open(folder.path_join("%04d.bin"%frame),FileAccess.WRITE)
    file.store_buffer(raw.to_byte_array())
    file.close()
    var row={"subject":a.sex+str(lod),"n":frame,"stage":"mix"+str(case_id)+"-"+str(phase),"options":a.options,"count":ids.size(),"effective":a.crouched,"max_sole_error":peak}
    log_file.store_line(JSON.stringify(row,"",true,true))
    frame+=1

func run():
    assert(folder!="")
    var seed_value=OS.get_environment("KNEE_SEED")
    assert(seed_value.length()==40)
    var cases=[]
    var rng=RandomNumberGenerator.new()
    rng.seed=seed_value.substr(0,12).hex_to_int()
    for j in 12:
        var opt={}
        for key in ["Shin","Femur","Fat","Quadriceps","Pelvis","Distribution","WeightShift","Height"]:
            opt[key]=rng.randf_range(-1.,1.)
        cases.append(opt)
    log_file=FileAccess.open(folder.path_join("steps.jsonl"),FileAccess.WRITE)
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        a.measure_feet=true
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var ids=PackedInt32Array()
            var ref=a.library[tag][lod+1][0][0]
            for j in ref.size():
                if absf(ref[j].y-a.standard.ShinL.y)<.218:ids.append(j)
            for j in cases.size():
                a.update_body(cases[j])
                var cycle=load("res://stride.gd").new()
                for k in 16:cycle.tick(1./30.,true)
                for k in 16:
                    var bend=.5-.5*cos(k*PI/8.)
                    sample(a,cycle,ids,j,k,bend)
                    cycle.tick(1./30.,true)
                    cycle.tick(1./30.,true)
        a.free()
    log_file.close()
    print("Combined frames ",frame,", sole vertices ",comparisons,", maximum error (m) ",peak)
    quit()
