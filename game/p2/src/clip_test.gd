extends 'res://lab.gd'
func init_test():
    var prop=Vector3(.255,1.07,.355)
    var half=Vector3(.016,.018,.0425)
    for a in people:
        for lod in 2:
            a.far_view=bool(lod);a.set_layer(0)
            var failures=[]
            a.position.z=.08
            for i in 101:
                var t=i/100.
                a.move_hand(prop,t)
                var c=a.contacts(prop,half)
                if c[1]>0:failures.append([i,snappedf(c[0][0],.0001),snappedf(c[0][1],.0001)])
                if i==100:print(a.sex,lod," ",c," fails ",failures)
    get_tree().quit()
