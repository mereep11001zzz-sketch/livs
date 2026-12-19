extends Control
var lab
var badge
var focus
var pose
var readout
var trial
var meters
var message
var buttons := {}
const INK := "101f30"
const MINT := "78efd0"
const MUTED := "9bb6c9"

func caption(x,y,value,size,hue):
    var item := Label.new()
    add_child(item)
    item.position = Vector2(x,y)
    item.add_theme_font_size_override("font_size",size)
    item.add_theme_color_override("font_color",Color(hue))
    item.text = value
    return item

func tile(hue):
    var style := StyleBoxFlat.new()
    style.set_corner_radius_all(6)
    style.bg_color = Color(hue)
    return style

func button(k,x,y,w,title):
    var item := Button.new()
    add_child(item)
    item.position = Vector2(x,y)
    item.size = Vector2(w,32)
    item.text = title
    item.focus_mode = Control.FOCUS_NONE
    item.add_theme_font_size_override("font_size",14)
    item.add_theme_stylebox_override("normal",tile("21384b"))
    item.add_theme_stylebox_override("hover",tile("32566b"))
    item.add_theme_stylebox_override("pressed",tile("336e70"))
    item.pressed.connect(lab.command.bind(k))
    buttons[k] = item

func setup(app):
    lab = app
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    size = Vector2(1152,648)
    caption(28,19,"L I V S    /    MOTION LAB",16,"e6f1f5")
    caption(696,20,lab.Build.ID,15,MINT)
    badge = caption(28,544,"",30,MINT)
    focus = caption(29,587,"",17,"f1f8ff")
    meters = caption(541,587,"",14,"e7f2fd")
    caption(879,17,"VIEW",13,MUTED)
    button(KEY_TAB,879,42,124,"A / B    Tab")
    button(KEY_F1,1011,42,122,"Walk    F1")
    for i in 8:
        button(lab.VIEW_KEYS[i],879+(i%2)*132,81+38*floori(i/2.0),123,lab.NAMES[i]+"   F"+str(i+2))
    button(KEY_SPACE,879,235,254,"Reset view    Space")
    caption(880,273,"Right drag to orbit   /   Scroll to zoom",13,MUTED)
    caption(879,306,"BODY",13,MUTED)
    for i in 4:
        button([KEY_C,KEY_R,KEY_B,KEY_J][i],879+132*(i%2),331+38*floori(i/2.0),123,["Crouch    C","Raise    R","Blink    B","Jaw    J"][i])
    caption(879,416,"GRIP TEST",13,MUTED)
    for i in 3:
        button(KEY_1+i,879+i*87,441,80,["Home 1","Both 2","Solo 3"][i])
    button(KEY_G,879,479,123,"Grip / Drop   G")
    button(KEY_H,1011,479,122,"Carry   H")
    readout = caption(879,517,"",14,MINT)
    button(KEY_F10,879,566,123,"Save   F10")
    button(KEY_F11,1011,566,122,"Load   F11")
    message = caption(879,608,"",14,MUTED)

func _draw():
    for rect in [Rect2(17,11,211,43),Rect2(681,11,146,38),Rect2(17,541,221,75),Rect2(524,580,304,36)]:
        draw_style_box(tile("102030db"),rect)
    draw_rect(Rect2(858,0,294,648),Color(INK))
    draw_line(Vector2(858,0),Vector2(858,648),Color("365365"),2)
    for y in [299,408,556]:
        draw_line(Vector2(879,y),Vector2(1133,y),Color("2c4052"))
    draw_line(Vector2(29,50),Vector2(82,50),Color(MINT),3)
    draw_line(Vector2(29,619),Vector2(829,619),Color("628597"),1)

func refresh():
    var a = lab.actions
    badge.text = "PIP   /   "+("A" if lab.variant==0 else "B")
    focus.text = ("0%d   %s   ·   %.2fx"%[lab.preset+1,lab.NAMES[lab.preset],1/lab.zoom]) if lab.comparing else "Walk   ·   WASD / Arrows"
    meters.text = "SOLE    L %+.2f mm     R %+.2f mm"%[a.low("Leg0")*1000,a.low("Leg2")*1000]
    buttons[KEY_F1].text = "Walk    F1" if lab.comparing else "Return    F1"
    for k in buttons:
        var active: bool = (lab.comparing and k==lab.VIEW_KEYS[lab.preset]) or (k==KEY_C and a.crouch) or (k==KEY_R and a.raise_arm) or (k==KEY_B and a.blink_time>0) or (k==KEY_J and a.mouth_open) or (k==KEY_1+a.trial and a.selected) or (k==KEY_F1 and not lab.comparing)
        buttons[k].modulate = Color(MINT if active else "ffffff")
    readout.text = a.STATES[a.grip] if lab.comparing else "Press F1 for pose controls"
    if a.glove.visible and a.grip in [2,3,4]:
        var t = a.contact()
        readout.text += "    L %+.2f   R %+.2f mm"%[t.left_m*1000,t.right_m*1000]
    message.text = (lab.last_action if lab.last_action else "P1    /    Comparison")+ "      ·      Esc to exit"
