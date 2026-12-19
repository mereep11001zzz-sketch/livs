extends 'res://lab.gd'
func init_test():
    for a in people:
        for lod in 2:
            a.far_view=bool(lod)
            a.set_layer(0)
            var file=FileAccess.open(folder.path_join(a.sex+str(lod)+".csv"),FileAccess.WRITE)
            var map={}
            for k in a.pads[lod].size():map[a.pads[lod][k]]=k
            var f=FileAccess.open(folder.path_join(a.sex+str(lod)+".tri"),FileAccess.WRITE)
            var tri=a.library[a.sex][lod+1][0][Mesh.ARRAY_INDEX]
            for k in range(0,tri.size(),3):
                if map.has(tri[k]) and map.has(tri[k+1]) and map.has(tri[k+2]):
                    f.store_csv_line([str(map[tri[k]]),str(map[tri[k+1]]),str(map[tri[k+2]])])
            f.close()
            for j in 10:
                a.pose(0,0,0,0,j*.06,0,0,0)
                var tr=a.transforms()
                for v in a.pads[lod]:
                    var q=a.deform(v,tr)-a.rest.HandL
                    var bone=a.rig.get_bone_name(a.idx[lod][4*v])
                    file.store_csv_line([str(j),bone,str(q.x),str(q.y),str(q.z)])
            file.close()
    get_tree().quit()
