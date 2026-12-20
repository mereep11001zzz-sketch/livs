extends SceneTree
# Isolate the shared arm-depot solver from changes to the left bind shape.
func _initialize():call_deferred("go")

func go():
    var folder=OS.get_environment("LIVS_PAIR")
    var baseline="--baseline" in OS.get_cmdline_user_args()
    var probe=load("res://flexor_run.gd")
    var log=FileAccess.open(folder.path_join("isolate.csv"),FileAccess.WRITE) if not baseline else null
    if log:log.store_line("rig,profile,lod,arm_target_ml,old_factor,new_factor,right_mm,old_table_mm,restored_mm,local_mm,unrelated_mm")
    for sex in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(sex)
        var archive=folder.path_join(sex+".dat")
        var fp=FileAccess.open(archive,FileAccess.WRITE if baseline else FileAccess.READ)
        var current=a.meta.depots
        var ref
        if baseline:fp.store_var(current)
        else:ref=fp.get_var()
        var neutral
        for group in [0,1,3,4,5,6]:
            var settings=probe.PROFILES[group]
            a.update_body(settings)
            if baseline:
                fp.store_var([a.orig[0],a.orig[1],a.allocation])
                continue
            var old=fp.get_var()
            var v=[a.orig[0],a.orig[1]]
            if group==0:neutral=v
            a.meta.depots=ref
            a.update_body(settings)
            var ctrl=[a.orig[0],a.orig[1]]
            a.meta.depots=current
            a.update_body(settings)
            for lod in 2:
                var right=0.
                var locked=0.
                var roundtrip=0.
                var local=0.
                var outside=0.
                var ids={}
                for j in a.library[sex][lod+1][1]["Biceps"][0]:ids[j]=true
                for j in v[lod].size():
                    var p=v[lod][j]
                    if old[lod][j].x<0.:
                        right=maxf(right,p.distance_to(old[lod][j]))
                        locked=maxf(locked,ctrl[lod][j].distance_to(old[lod][j]))
                    roundtrip=maxf(roundtrip,p.distance_to(a.orig[lod][j]))
                    if group in [1,3]:
                        var delta=p.distance_to(neutral[lod][j])
                        if ids.has(j):local=maxf(local,delta)
                        else:outside=maxf(outside,delta)
                log.store_csv_line(PackedStringArray([sex,group,lod,a.volume_target.DepotArm,old[2][lod].DepotArm,a.allocation[lod].DepotArm,right*1000.,locked*1000.,roundtrip*1000.,local*1000.,outside*1000.]))
        fp.close()
        a.free()
    if log:log.close()
    print("PAIRED ",baseline)
    quit()
