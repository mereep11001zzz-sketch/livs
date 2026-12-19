extends SceneTree
const Chart=preload("res://arm_chart.gd")
func _initialize():call_deferred("run")
func run():
    for tag in ["M","F"]:
        var a=load("res://actor.gd").new()
        root.add_child(a)
        a.setup(tag)
        for opts in [{},{"Biceps":1.,"Triceps":1.,"Flexors":1.,"Extensors":1.,"Fat":1.,"ArmShare":1.}]:
            a.update_body(opts)
            a.ensure_tissues()
            for col in 3:
                var kind=int(col==2)
                var start=a.rest.ForeL if kind else a.rest.ArmL
                var end=a.rest.HandL if kind else a.rest.ForeL
                var o=start.lerp(end,[.34,.56,.45][col])
                var d=(end-start).normalized()
                var x=Vector3.BACK.cross(d).normalized()
                var y=d.cross(x)
                var record=[]
                for i in 5:
                    var ar=a.meshes[i].mesh.surface_get_arrays(0)
                    var lo=0
                    var hi=ar[0].size()
                    if i>=2:
                        var paths=a.meta.arm_paths[["Structure","Muscle","Support"][i-2]]
                        var local=paths.filter(func(b):return b[1]=="L" and int(b[2])==kind)
                        lo=int(local[0][3])
                        hi=int(local[-1][4])
                    var shapes=Chart.slices(ar,lo,hi,o,d,x,y)
                    record.append(shapes.size())
                    for poly in shapes:
                        if Geometry2D.triangulate_polygon(poly).is_empty():print("outline only ",tag,col,i)
                print(tag,opts.size()," ",col," ",record)
        a.free()
    quit()
