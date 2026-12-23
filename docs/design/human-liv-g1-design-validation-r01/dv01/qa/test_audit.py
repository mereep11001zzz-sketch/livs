"""Self-contained synthetic tests, no character assets or renders.

python3 -B qa/test_audit.py <test-results.json> [--stress]
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BOX = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),
       (0,1,5),(0,5,4),(1,2,6),(1,6,5),
       (2,3,7),(2,7,6),(3,0,4),(3,4,7)]


def corners(x0,x1,y0,y1,z0,z1):
    return [(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]


def create_files(d):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.frame_end = 2

    def box(name, dimensions, group):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(corners(*dimensions), [], BOX)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        return obj

    def group(name):
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        return c

    def save(name):
        scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(d / name), compress=True, check_existing=False)

    body = box("Body", (-.1,.1,-.1,.1,0,1.8), scene.collection)
    body.scale.x = 1
    body.keyframe_insert("scale",frame=1)
    body.scale.x = 1.2
    body.keyframe_insert("scale",frame=2)
    layer = box("Outer", (-.01,.01,.102,.106,.5,.8), group("Underwear"))
    box("DV.test", (-.01,.01,.09,.11,.5,.8), group("DV.test"))
    box("Look.test", (-.01,.01,.09,.11,.5,.8), group("Look.test"))
    save("source.blend")
    scene["dv_person"] = "M01"
    scene["dv_revision"] = "r01"
    for file in ("source.blend", "cameras.json", "landmarks.json"):
        target = d/file
        if file.endswith(".json"):
            target.write_text("{}\n")
        scene["dv_"+target.stem+"_sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
    save("study.blend")
    layer.location.y = -.104
    save("contained.blend")
    layer.location.x = .115
    save("cross.blend")
    layer.location.x, layer.location.y = 0., 0.
    placeholder = bpy.data.images.new("fixture", width=4, height=4)
    placeholder.source = "FILE"
    placeholder.filepath = "//synthetic_missing.png"
    placeholder.use_fake_user = True
    scene.unit_settings.scale_length = .001
    body.animation_data_clear()
    save("invalid.blend")
    dense=d/"dense.npz"
    if dense.exists():
        import numpy as np
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        scene.unit_settings.system="METRIC"
        with np.load(dense) as arrays:
            xyz=arrays["xyz"]
            tris=arrays["tris"]
        data=bpy.data.meshes.new("torus")
        data.vertices.add(len(xyz))
        data.vertices.foreach_set("co", np.asarray(xyz*.001,dtype=np.float32).ravel())
        data.loops.add(tris.size)
        data.loops.foreach_set("vertex_index", tris.ravel())
        data.polygons.add(len(tris))
        data.polygons.foreach_set("loop_start",np.arange(0,tris.size,3,dtype=np.int32))
        data.update(calc_edges=True)
        body=bpy.data.objects.new("Body",data)
        scene.collection.objects.link(body)
        body.keyframe_insert("scale",frame=1)
        body.scale.x=1.2
        body.keyframe_insert("scale",frame=2)
        box("Outer",(-.01,.01,.4,.41,.95,.97),group("Underwear"))
        save("dense.blend")


def unit_tests(d, stress):
    import numpy as np
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    import audit

    evidence = []
    def check(name, ok):
        if not ok:
            raise AssertionError(name)
        evidence.append(name)

    p = [(0,0,0),(2,0,0),(0,2,0),(.2,.2,0),(.3,.2,0),(.2,.3,0),
         (.2,.2,-.2),(.2,.2,.2),(.1,-1,0),(2,2,0),(-1,-1,0),
         (0,0,1),(0,0,-1),(.1,-1,1),(-1,.1,.1),(-1,.2,-.1)]
    with audit.kernel(d) as lib:
        def mesh(pts,tri):
            m = audit.Mesh(lib, pts, tri)
            live.append(m)
            return m
        live=[]
        def contact(name, ids, expected, positions=p):
            m=mesh(positions, [(0,1,2),ids])
            found=m.inspect(m)
            check(name, {k:found[k]["pairs"] for k in audit.KIND} ==
                  {k:int(k==expected) for k in audit.KIND})

        contact("ordinary edge", (2,1,9), None)
        contact("ordinary vertex", (0,8,10), None)
        contact("same plane containment", (3,4,5), "coplanar")
        contact("same plane edge fold", (1,0,3), "coplanar")
        contact("same plane shared vertex overlap", (0,3,4), "coplanar")
        contact("opposite winding duplicate", (0,2,1), "duplicate")
        contact("crossing faces", (6,7,13), "cross")
        contact("incident crossing beyond common point", (0,6,7), "cross")
        contact("ordinary nonplanar fan", (0,14,15), None)
        contact("new vertex touching face", (3,13,11), "touch")
        contact("ordinary nonplanar edge", (0,1,11), None)
        contact("edge with asymmetric plane tolerances", (1,0,3), None,
                p[:3]+[(0,-.1,9.95e-8)])
        contact("overlapping boxes separated triangles", (9,13,11), None)
        # Nearly level faces. Plane residuals straddle eps, but the first
        # pair is separated by x+y<=1 and x+y>=3 despite overlapping boxes.
        ramp=[(0.,1.,0.),(1.,0.,0.),(0.,0.,4e-8)]
        flat=[(1.,2.,0.),(2.,2.,0.),(2.,1.,0.)]
        contact("level separated diagonal", (3,4,5), None, ramp+flat)
        contact("level separated reversed", (3,4,5), None, flat+ramp)
        contact("level actual point contact", (3,4,5), "touch", ramp+[(.5,.5,0.)]+flat[1:])
        contact("level actual edge contact", (3,4,5), "touch", ramp+ramp[:2]+[flat[1]])
        contact("shallow transverse crossing", (3,4,5), "cross",
                [(0,0,-1e-6),(2,0,1e-6),(0,2,1e-6),(.2,.3,0),(1.5,.4,0),(.1,1.8,0)])
        a=mesh(p[:3], [(0,1,2)])
        b=mesh([p[k] for k in (6,7,13)], [(0,1,2)])
        check("different meshes same index labels", a.inspect(b)["cross"]["pairs"]==1)
        tilted=np.array(p) @ np.array([[.3,.7,.9],[-.6,.7,-.15],[.9,-.1,-.44]]) + [34,18,1611]
        contact("tilted plane containment", (3,4,5), "coplanar", tilted)
        contact("tilted ordinary edge", (2,1,9), None, tilted)
        contact("tilted crossing", (6,7,13), "cross", tilted)
        cube=corners(-1,1,-1,1,-1,1)
        closed=mesh(cube, BOX)
        t=closed.inspect()
        check("closed surface", t["edges"]==18 and t["face_components"]==1 and
              t["vertex_components"]==1 and t["boundary_edges"]==0 and t["euler"]==2 and
              t["winding_conflicts"]==0 and t["nonpositive_components"]==0 and
              t["area_mm2"]==24 and abs(t["signed_volume_mm3"]-8)<1e-10)
        check("legal neighbors", audit.problem_counts(closed.inspect(closed))==0)
        dist,_=closed.distance([[0,0,0],[1,0,.5],[2,2,2],[0,.1,-.97],[0,-1.01,.86]])
        check("signed nearest with inside/edge/exterior", np.allclose(
            dist, [-1,0,np.sqrt(3),-.03,.01], rtol=0., atol=1e-9))
        rng=np.random.default_rng(606)
        points=rng.uniform(-1.5,1.5,(4096,3))
        q=np.abs(points)-1.
        oracle=np.minimum(q.max(axis=1),0.)+np.linalg.norm(np.maximum(q,0.),axis=1)
        check("4096 signed distances vs analytic cube",np.allclose(
            closed.distance(points)[0],oracle,rtol=0.,atol=1e-9))
        # Independent line/triangle solves for random, non-degenerate crossings.
        def pierces(t,u):
            basis=np.column_stack((u[1]-u[0],u[2]-u[0],np.zeros(3)))
            for i in range(3):
                basis[:,2]=t[i]-t[(i+1)%3]
                a,b,h=np.linalg.solve(basis,t[i]-u[0])
                if 0<a and 0<b and a+b<1 and 0<h<1:
                    return True
            return False
        oracle_ok=True
        for sample in rng.normal(size=(1024,6,3)):
            x,y=sample[:3],sample[3:]
            expected=pierces(x,y) or pierces(y,x)
            pair=mesh(sample,[(0,1,2),(3,4,5)])
            oracle_ok &= bool(pair.inspect(pair)["cross"]["pairs"])==expected
            pair.close()
        check("1024 face pairs vs linear solves",oracle_ok)
        check("reversed shell", mesh(cube, np.array(BOX)[:,::-1]).inspect()["nonpositive_components"]==1)
        check("reversed face", mesh(cube, [BOX[0][::-1]]+BOX[1:]).inspect()["winding_conflicts"]==3)
        hole=mesh(cube, BOX[2:]).inspect()
        check("open border", hole["boundary_edges"]==4 and hole["boundary_components"]==1)
        check("nonmanifold edge", mesh(cube, BOX+[(0,1,6)]).inspect()["edges_over_two_faces"]>=1)
        check("zero area", mesh([(0,0,0),(1,1,1),(2,2,2)], [(0,1,2)]).inspect()["degenerate_triangles"]==1)
        check("unused vertex", mesh(cube+[(1,1,2)], BOX).inspect()["isolated_vertices"]==1)
        split=mesh(p, [(0,1,2),(0,8,10)]).inspect()
        check("bowtie vertex", split["split_fan_vertices"]==1 and split["face_components"]==2)
        multi=mesh(cube+[(x+5,y,z) for x,y,z in cube], BOX+[(a+8,b+8,c+8) for a,b,c in BOX]).inspect()
        check("two disconnected shells", multi["face_components"]==2 and multi["vertex_components"]==2)
        if stress:
            # 1,310,720 triangles, one closed torus. Verify the entire BVH and fan analysis.
            import resource
            import time
            start=time.monotonic()
            u,v=1280,512
            a,b=np.mgrid[:u,:v].reshape(2,-1)
            a=a*(2*np.pi/u)
            b=b*(2*np.pi/v)
            r=275+120*np.cos(b)
            xyz=np.column_stack((r*np.cos(a),r*np.sin(a),120*np.sin(b)+965))
            idx=np.arange(u*v,dtype=np.int32).reshape(u,v)
            next_i=np.roll(idx,-1,0)
            next_j=np.roll(idx,-1,1)
            diag=np.roll(next_i,-1,1)
            tris=np.stack((idx,next_i,diag,diag,next_j,idx), axis=2).reshape(-1,3)
            np.savez(d/"dense.npz",xyz=xyz,tris=tris)
            ring=mesh(xyz,tris)
            top=ring.inspect()
            pairs=ring.inspect(ring)
            check("dense torus", not audit.problem_counts(pairs) and
                  top["face_components"]==1 and top["euler"]==0 and
                  not top["boundary_edges"] and not top["winding_conflicts"] and
                  not top["split_fan_vertices"] and not top["nonpositive_components"])
            print("stress kernel:",len(tris),"triangles,",pairs["aabb_pairs"],"box pairs,",
                  round(time.monotonic()-start,3),"s,",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  "KiB peak RSS (Linux)")
        for m in live:
            m.close()
    (d/"unit.json").write_text(json.dumps(evidence), encoding="utf-8")


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    parser.add_argument("--stress", action="store_true")
    args=parser.parse_args()
    args.result.parent.mkdir(exist_ok=True, parents=True)
    command=["blender", "-b", "--factory-startup", "--disable-autoexec", "-t", "1",
             "--python-exit-code", "1", "-P"]
    with tempfile.TemporaryDirectory(dir=args.result.resolve().parent) as tmp:
        d=Path(tmp) / "M01"
        d.mkdir()
        subprocess.run(command+[str(Path(__file__).resolve()),"--",str(d),
                                "stress" if args.stress else "unit"],check=True)
        evidence=json.loads((d/"unit.json").read_text())
        def cli(case,*extra,expect=0):
            src,out=d/(case+".blend"),d/(case+".json")
            result=subprocess.run(command+[str(HERE/"audit.py"),"--",str(src),str(out),*extra],
                                  capture_output=bool(expect))
            if result.returncode != expect:
                raise AssertionError(case+" exit code")
            report=json.loads(out.read_text())
            if report["sha256"]!=hashlib.sha256(src.read_bytes()).hexdigest():
                raise AssertionError(case+" source digest")
            return report
        def check(label, value):
            if not value:
                raise AssertionError(label)
            evidence.append(label)
        source=cli("source")
        check("source without metadata",source["status"]=="no_findings_in_scope")
        readback={"frames":{k:f["objects"] for k,f in source["frames"].items()},
                  "person":"M01","revision":"r01","source_sha256":source["sha256"]}
        for file in ("study.blend","cameras.json","landmarks.json"):
            key="blend" if file=="study.blend" else Path(file).stem
            readback[key+"_sha256"]=hashlib.sha256((d/file).read_bytes()).hexdigest()
        (d/"readback.json").write_text(json.dumps(readback))
        trace=["--source-report",str(d/"source.json"),"--readback",str(d/"readback.json")]
        good=cli("study","--person","M01","--revision","r01","--strict",*trace)
        check("reopen and ID", good["status"]=="no_findings_in_scope")
        check("independent poses", abs(good["pose_comparison"]["Body"]["span_x_delta_mm"]-40)<.001)
        first=good["frames"]["1"]
        check("diagnostic and look exclusions", first["excluded"]=={"DV.test":"diagnostic","Look.test":"look"})
        gap=first["distance_to_body"]["Outer"]["vertices"]
        check("positive clearance", abs(gap["minimum"]["mm"]-2)<1e-4 and abs(gap["maximum"]["mm"]-6)<1e-4)
        check("source and study agree",source["frames"]==good["frames"])
        check("verified source and readback", all(not good["crosscheck"][k]["differences"]
                                                  for k in ("source_report","readback")))
        contained=cli("contained")
        check("fully embedded with no crossing",
              "frame1/Outer/inside_body" in contained["issues"]["failures"] and
              contained["frames"]["1"]["pairs"][0]["cross"]["pairs"]==0)
        cross=cli("cross")
        check("pose-dependent collision",cross["frames"]["1"]["pairs"][0]["cross"]["pairs"]==0 and
              cross["frames"]["2"]["pairs"][0]["cross"]["pairs"]>0)
        if args.stress:
            dense=cli("dense")
            check("dense two-frame reopen",
                  not dense["issues"]["failures"] and
                  all(f["objects"]["Body"]["triangles"]==1310720 and
                      f["objects"]["Body"]["topology"]["euler"]==0
                      for f in dense["frames"].values()))
        (d/"landmarks.json").write_text("[]\n")
        bad=cli("invalid","--revision","r02","--person","F01","--strict",*trace,expect=1)
        for defect in ("scale_length","external_references","revision_mismatch","person_mismatch",
                       "identical_body_poses","crosscheck/source_report","crosscheck/readback",
                       "crosscheck/landmarks"):
            check("reject "+defect,defect in bad["issues"]["failures"])
        output={"synthetic_only":True,"tools":good["tools"], "passed":len(evidence),"tests":evidence}
        args.result.write_text(json.dumps(output,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        print("Synthetic checks passed:", len(evidence))


if __name__=="__main__":
    if "--" in sys.argv:
        target=Path(sys.argv[sys.argv.index("--")+1])
        unit_tests(target, sys.argv[-1]=="stress")
        create_files(target)
    else:
        run()
