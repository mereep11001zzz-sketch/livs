extends SceneTree
# Exercise the camera independently of reach. Some boundary shapes cannot
# reach the test block, so use the released state only for the projection.
func _initialize():call_deferred("go")
func go():
    var lab=load("res://lab.gd").new()
    root.add_child(lab)
    await process_frame
    lab.set_process(false)
    var csv=FileAccess.open(OS.get_environment("LIVS_FRAME_CSV"),FileAccess.WRITE)
    csv.store_line("sex,lod,height,hair,azimuth,span,width,height_px,left,top,right,bottom")
    for alt in 2:
        if alt:lab.both(KEY_X)
        for lod in 2:
            for k in 2:
                var a=lab.people[k]
                lab.who=k
                lab.pair=false
                lab.view=8
                lab.grasp=4
                lab.piece.position=Vector3(.193,.018,.397)
                for h in [-1.,0.,1.]:
                    a.update_body({} if h==0. else {"Height":h,"HeadHeight":h,"Skull":h})
                    a.pose(0.,0.,0.,0.,0.,0.,0.,0.)
                    lab.layout()
                    var tr=a.transforms()
                    var pts=PackedVector3Array()
                    for j in a.orig[lod].size():pts.append(a.to_global(a.deform(j,tr)))
                    for j in 8:pts.append(lab.piece.to_global(lab.piece.mesh.get_aabb().get_endpoint(j)))
                    for style in [0,1,2,3]:
                        a.dress(style,3)
                        var all=pts.duplicate()
                        if style:
                            var box=a.hair.mesh.get_aabb()
                            for j in 8:all.append(a.hair.to_global(box.get_endpoint(j)))
                        for yaw in [0.,1.57,3.14,-1.57]:
                            lab.orbit=yaw
                            lab.layout()
                            var r=Rect2(lab.cam.unproject_position(all[0]),Vector2.ZERO)
                            for point in all:r=r.expand(lab.cam.unproject_position(point))
                            csv.store_line("%s,%d,%d,%d,%.2f,%.3f,%d,%d,%.3f,%.3f,%.3f,%.3f"%[a.sex,lod,h,style,yaw,lab.cam.size,lab.cam.get_viewport().get_visible_rect().size.x,lab.cam.get_viewport().get_visible_rect().size.y,r.position.x,r.position.y,r.end.x,r.end.y])
            lab.grasp=0
            lab.tap(KEY_N)
    csv.close()
    quit()
