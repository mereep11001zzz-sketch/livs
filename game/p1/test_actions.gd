extends SceneTree
var failed := false
var scene
var output := ""
func check(v: bool, label: String):
    if not v:
        failed = true
        push_error(label)
func send(code: int, pressed := true):
    var e := InputEventKey.new()
    e.keycode = code
    e.pressed = pressed
    Input.parse_input_event(e)
    Input.flush_buffered_events()
func ticks(n: int):
    for i in n:
        await physics_frame
func shot(name: String):
    if output.is_empty():
        return
    await RenderingServer.frame_post_draw
    var frame := root.get_texture().get_image()
    check(frame.save_png(output.path_join(name+".png")) == OK,"could not save "+name)

func _initialize():
    run.call_deferred()
func run():
    var args := OS.get_cmdline_user_args()
    if not args.is_empty():
        output = args[0]
    scene = load("res://room.tscn").instantiate()
    root.add_child(scene)
    await ticks(3)
    var rig = scene.actions
    for variant in [0,1]:
        var tag := "A" if variant == 0 else "B"
        scene.set_variant(variant)
        var scale_before: Vector3 = scene.actor.scale
        scene.set_preset(0)
        await shot(tag+"-front")
        scene.set_preset(1)
        await shot(tag+"-side")
        scene.set_preset(2)
        await shot(tag+"-back")
        scene.set_preset(4)
        await shot(tag+"-face")
        scene.set_preset(5)
        await shot(tag+"-hand")
        scene.set_preset(6)
        await shot(tag+"-feet")
        scene.set_preset(3)
        await shot(tag+"-oblique")
        send(KEY_F1)
        await ticks(2)
        var begin: Vector3 = scene.player.position
        send(KEY_W)
        await ticks(14)
        send(KEY_W,false)
        await ticks(4)
        check(scene.player.position.distance_to(begin)>.18,"walk input "+tag)
        check(scene.player.is_on_floor(),"capsule grounded "+tag)
        check(absf(rig.low("Leg0"))<.0001 and absf(rig.low("Leg2"))<.0001,"shoe ground "+tag)
        var stopped: Vector3 = scene.player.position
        await ticks(6)
        check(stopped.distance_to(scene.player.position)<.01,"stopped "+tag)
        send(KEY_F1)
        await ticks(2)
        var arm: Transform3D = rig.world_bone("Arm0")
        send(KEY_C)
        send(KEY_R)
        send(KEY_J)
        send(KEY_B)
        await ticks(7)
        check(rig.blink_time>0 and rig.eyes[0].scale.y<.65*scale_before.y,"blink geometry "+tag)
        await ticks(20)
        check(scene.actor.position.y < -.015 and rig.stance>.95,"crouch lowers body "+tag)
        check(absf(rig.low("Leg0"))<.0001 and absf(rig.low("Leg2"))<.0001,"crouch shoe contact "+tag)
        check(not rig.world_bone("Arm0").is_equal_approx(arm),"arm rotation "+tag)
        check(rig.mouth_open and rig.mouth.scale.y>2.0,"jaw opened "+tag)
        await shot(tag+"-combined")
        send(KEY_C)
        send(KEY_R)
        send(KEY_J)
        await ticks(19)
        check(rig.stance<.003 and not rig.mouth_open and rig.blink_time==0.0,"return to idle "+tag)
        check(rig.world_bone("Arm0").is_equal_approx(arm),"arm restored "+tag)
        check(scene.actor.scale.is_equal_approx(scale_before),"pose changes body scale "+tag)
        print("P1_ACTION ",tag," walk/floor-capsule/stop/crouch/arm/blink/jaw/return; shape preserved")
        for trial in [0,1,2]:
            send([KEY_1,KEY_2,KEY_3][trial])
            await ticks(2)
            var original: Vector3 = rig.tool.global_position
            send(KEY_G)
            await ticks(45)
            print("P1_CONTACT ",tag," trial=",trial," ",JSON.stringify(rig.last_contact))
            if trial == 2:
                check(rig.grip==6 and not rig.last_contact.get("valid",true),"unreachable should fail "+tag)
                check(rig.tool.global_position.is_equal_approx(original),"unreachable tool moved "+tag)
                continue
            check(rig.grip==3 and rig.last_contact.get("valid",false),"hold from opposed contact "+tag)
            # Negative controls for one gap, penetration and loss of Y/Z overlap.
            var original_pad: Vector3 = rig.fingers[0].position
            for displacement in [Vector3(-.01,0,0),Vector3(.01,0,0),Vector3(0,.16,0),Vector3(0,0,.18)]:
                rig.fingers[0].position = original_pad+displacement
                check(not rig.contact().valid,"accepted invalid pad "+str(displacement))
            rig.fingers[0].position = original_pad
            check(rig.contact().valid,"pad restore "+tag)
            scene.set_preset(7)
            if trial==0: await shot(tag+"-held")
            send(KEY_H)
            await ticks(30)
            check(rig.tool.global_position.distance_to(original)>.16,"held tool must move "+tag)
            check(rig.tool.global_position.is_equal_approx(rig.glove.global_position),"held tool follows "+tag)
            check(rig.last_contact.get("valid",false),"held contact after moving "+tag)
            send(KEY_G)
            await ticks(47)
            check(rig.grip==5 and is_equal_approx(rig.tool.global_position.y,.085),"released tool settles "+tag)
            check(rig.tool.global_position.distance_to(rig.glove.global_position)>.25,"released tool not attached "+tag)
            if trial==0: await shot(tag+"-released")
        scene.set_preset(4)
        var save := "user://p1-test-transient.json"
        rig.mouth_open = true
        scene.save_state(save)
        check(scene.load_state(save) and scene.variant==variant and scene.preset==4,"restore variant and preset "+tag)
        check(rig.grip==0 and !rig.mouth_open and !rig.crouch and rig.blink_time==0 and rig.trial==0,"do not restore temporary states "+tag)
        DirAccess.remove_absolute(ProjectSettings.globalize_path(save))
    if not failed:
        print("P1_ACTION_CONTACT_PASS")
    quit(1 if failed else 0)
