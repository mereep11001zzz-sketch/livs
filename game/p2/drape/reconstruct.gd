extends SceneTree
# Rebuild the large per-frame buffers offline. Compare every deformed vertex via
# the hashes in the Win64 log. Never write into the project or a save directory.
var people=[]
var folder=OS.get_environment("LIVS_GROOM_OUT")
var blend={}
var t=0.
func _initialize():call_deferred("go")
func go():
    var reader=FileAccess.open(OS.get_environment("LIVS_REPLAY"),FileAccess.READ)
    var probe=load("res://drape.gd").new()
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        a.speed=1./30.
        people.append(a)
    var count=0
    while not reader.eof_reached():
        var line=reader.get_line()
        if line.is_empty():continue
        var r=JSON.parse_string(line)
        if r.event!="frame":continue
        var profile=int(r.stage.get_slice("-",2))
        var lod=int(r.stage.get_slice("-",1))
        if int(r.local_frame)==0:
            for i in 2:
                var a=people[i]
                a.far_view=bool(lod)
                a.set_layer(0)
                a.update_body(r.config.models[i])
                a.dress(2,3)
            probe.begin_block(self,profile)
        for i in 2:
            var a=people[i]
            a.pose(0,0,r.pose["82"],0,0,r.blink,r.pose["74"],r.turn)
            a.position=a.vec(r.models[i].pos)
        blend[KEY_Q]=r.pose["81"]
        t=r.local_frame/30.
        var out={"models":[{},{}],"blink":r.blink,"pose":{KEY_J:r.pose["74"]}}
        probe.snapshot(self,out)
        for i in 2:
            if r.models[i].skin_sha256!=out.models[i].skin_sha256:
                print("skin mismatch ",count," ",i)
                quit(1)
                return
            for j in out.models[i].ribbon.size():
                if absf(out.models[i].ribbon[j]-r.models[i].ribbon[j])>.000001:
                    print("hair mismatch ",count," ",i," ",j)
                    quit(1)
                    return
        if int(r.local_frame)==71:
            for f in probe.outputs:f.close()
            probe.outputs.clear()
            print("verified ",r.stage)
        count+=1
    print("matched skin digests ",2*count)
    quit(0 if count==1152 else 1)
