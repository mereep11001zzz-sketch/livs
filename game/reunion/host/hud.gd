extends CanvasLayer
## All presentation is read from the same identity and event log as the save.
## The build stamp stays visible even when the director hides the HUD.

const Build = preload("res://build.gd")
const IVORY = Color("fff8e7")
const SOFT = Color("cadbd5")
const ACCENT = Color("f5c273")
const INK = Color("112b2d")
const PANEL = Color("102b2ce8")
const LINE = Color("e7edd742")
const SCREEN = Vector2(1280, 720)
const EVENTS = {
	"meet":"出会った", "part":"離れた", "depart":"道の先へ出発した",
	"arrive":"青い布のそばに着いた", "reunite":"再会した"
}

var history := false
var _game
var _canvas := Control.new()
var _stamp := Control.new()
var _sans := SystemFont.new()
var _bold := SystemFont.new()
var _serif := SystemFont.new()
var _title := SystemFont.new()
var _ttl := 0
var _message := ""
var _offset := 0
var _journal_shift := Vector2.ZERO
var _buttons := {}
var _hover := ""
var _refresh := true
var _top := GradientTexture2D.new()
var _bottom := GradientTexture2D.new()


func setup(game) -> void:
	_game = game
	_sans.font_names = PackedStringArray(["Noto Sans JP", "Yu Gothic UI", "Meiryo", "sans-serif"])
	_sans.font_weight = 500
	_bold.font_names = _sans.font_names
	_bold.font_weight = 700
	_serif.font_names = PackedStringArray(["Yu Mincho", "Noto Serif JP", "serif"])
	_serif.font_weight = 600
	_title.font_names = PackedStringArray(["Georgia", "Times New Roman", "serif"])
	_top = _shade_texture(Color("0a2225b8"))
	_bottom = _shade_texture(Color("081e21f2"))
	_bottom.fill_from = Vector2(0,1)
	_bottom.fill_to = Vector2(0,0)
	_canvas.size = SCREEN
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw)
	add_child(_canvas)
	var mark := CanvasLayer.new()
	_game.add_child(mark)
	mark.layer = 10
	_stamp.size = SCREEN
	_stamp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stamp.draw.connect(_draw_stamp)
	mark.add_child(_stamp)


func _shade_texture(tone: Color) -> GradientTexture2D:
	var texture := GradientTexture2D.new()
	texture.gradient = Gradient.new()
	texture.gradient.colors = PackedColorArray([tone, Color(tone, 0.0)])
	texture.fill_from = Vector2(0, 0)
	texture.fill_to = Vector2(0, 1)
	texture.width = 8
	texture.height = 192
	return texture


func _draw_stamp() -> void:
	var text := "LIVS    " + Build.ID + ("    /    代理" if _game.dummy else "")
	var size := _width(text, _sans, 13) + 28
	var rect := Rect2(1256-size, 22, size, 28)
	_stamp.draw_rect(rect, Color("102b2dcc"))
	_stamp.draw_string(_sans, rect.position + Vector2(14,19), text,
		HORIZONTAL_ALIGNMENT_LEFT, -1, 13, IVORY)


func _width(text: String, font: Font, size: int) -> float:
	return ceilf(font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x)


func _text(p: Vector2, text: String, size := 16, colour := IVORY,
		font: Font = null, centre := false, shadow := false) -> void:
	var use := font if font else _sans
	if centre:
		p.x -= _width(text, use, size) * 0.5
	p = p.round()
	if shadow:
		_canvas.draw_string(use, p + Vector2(1,2), text, HORIZONTAL_ALIGNMENT_LEFT,
			-1, size, Color("11201fba"))
	_canvas.draw_string(use, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, colour)


func _line(a: Vector2, b: Vector2, colour := LINE, thick := 1.0) -> void:
	_canvas.draw_line(a, b, colour, thick, true)


func _plate(rect: Rect2, fill := PANEL, border := LINE) -> void:
	_canvas.draw_rect(rect, fill)
	_canvas.draw_rect(rect, border, false, 1.0)


func _button(name: String, area: Rect2, key: String, label: String, info: String) -> void:
	_buttons[name] = area
	var hover := _hover == name
	_plate(area, IVORY if hover else PANEL, IVORY if hover else Color("f8f1cda1"))
	var center := area.get_center()
	var badge_width := maxf(29, _width(key, _bold, 14) + 14)
	var start := Vector2(area.position.x + 20, center.y - 15)
	_canvas.draw_rect(Rect2(start, Vector2(badge_width, 30)), INK if hover else ACCENT)
	_text(start + Vector2(badge_width/2,20), key, 14, IVORY if hover else INK, _bold, true)
	_text(start + Vector2(badge_width+17,22), label, 19, INK if hover else IVORY, _bold)
	var right := area.end.x - 20 - _width(info, _sans, 15)
	_text(Vector2(right, center.y+5), info, 15, INK if hover else SOFT)


func _draw() -> void:
	_buttons.clear()
	if _game.started:
		_play()
	else:
		_menu()
	if history:
		_journal()
	if _ttl > 0:
		var w := _width(_message, _bold, 17) + 42
		var y := 92 if _game.started else 173
		_plate(Rect2(640-w/2, y-29, w, 43), PANEL, Color("eac4748f"))
		_text(Vector2(640,y), _message, 17, IVORY, _bold, true)


func _menu() -> void:
	_canvas.draw_texture_rect(_top, Rect2(0,0,1280,194), false)
	_canvas.draw_texture_rect(_bottom, Rect2(0,529,1280,191), false)
	_text(Vector2(640,83), "L I V S", 59, IVORY, _title, true, true)
	_line(Vector2(439,65), Vector2(515,65), Color("fdf2d0ad"))
	_line(Vector2(765,65), Vector2(841,65), Color("fdf2d0ad"))
	if _game.store.was_loaded:
		var summary := "記録を復元しました    " + clock_text(_game.world.tick)
		_text(Vector2(640,122), summary, 20, IVORY, _bold, true, true)
		_button("M01", Rect2(269,579,216,62), "1", "男性", "M01")
		_button("resume", Rect2(504,579,272,62), "Enter", "続きから", _game.world.active)
		_button("F01", Rect2(795,579,216,62), "2", "女性", "F01")
		var count: int = _game.world.events.size()
		_text(Vector2(640,684), "H   履歴を見る  ·  %s 件　　　　Esc   終了" % count,
			15, IVORY, _sans, true, true)
	else:
		_text(Vector2(640,121), "角を曲がって、また会う", 21, IVORY, _serif, true, true)
		_button("M01", Rect2(270,585,246,61), "1", "男性", "M01")
		_button("F01", Rect2(764,585,246,61), "2", "女性", "F01")
		_text(Vector2(640,683), "操作するリヴを選んでください", 17, IVORY, _bold, true, true)


func _play() -> void:
	var w = _game.world
	var peer: String = w.peer()
	var status: Dictionary = w.livs[peer]
	var gap: float = w.position(w.active).distance_to(w.position(peer))
	_plate(Rect2(24,22,265,80))
	_canvas.draw_rect(Rect2(24,22,4,80), ACCENT)
	_text(Vector2(44,53), w.active, 23, IVORY, _bold)
	_text(Vector2(112,52), "操作中", 14, SOFT)
	_text(Vector2(204,53), clock_text(w.tick), 17, ACCENT, _bold)
	_line(Vector2(44,63), Vector2(270,63))
	_text(Vector2(44,87), peer + "    " + _state(status, w.tick), 14, IVORY)
	var dist := "%.1f m" % gap
	_text(Vector2(269-_width(dist,_sans,14),87), dist, 14, SOFT)
	if not history:
		var area := Rect2(1104,60,152,35)
		_buttons["history"] = area
		_plate(area, PANEL if _hover != "history" else INK)
		_text(Vector2(area.get_center().x,84), "H   履歴  ·  %d 件" % w.events.size(),
			14, IVORY, _sans, true)
	if not history:
		_objective(w, peer, status)
	_canvas.draw_texture_rect(_bottom, Rect2(0,611,1280,109), false)
	var audio := "消音" if _game.sound else "足音オン"
	var help := "WASD  移動　　 右ドラッグ  視点　　 ホイール  距離　　 Tab  交替　　 M  %s　　 F10  保存　　 Esc  保存して終了" % audio
	_text(Vector2(640,693), help, 15, IVORY, _sans, true, true)


func _state(liv: Dictionary, tick: int) -> String:
	match liv.plan:
		"scheduled":
			return "出発まで %d 秒" % maxi(0,ceili((liv.due-tick)/60.0))
		"walking":
			return "道の先へ移動中"
		"arrived":
			return "到着済み"
	return "待機中"


func _objective(w, peer: String, status: Dictionary) -> void:
	var player: Vector2 = w.position(w.active)
	var target: Vector2 = w.position(peer)
	var prompt := ""
	var arrow := true
	var complete := false
	if w.events.is_empty():
		if player.x > 2.2 and target.y > -3.3:
			target = Vector2(0,-6)
		prompt = peer + " に近づく"
	elif w.nearby and w.events.back().kind == "reunite" and (status.plan == "arrived" or w.livs[w.active].plan == "arrived"):
		prompt = "再会しました　 H でふたりの履歴を確認"
		arrow = false
		complete = true
	elif status.plan == "idle" and w.nearby:
		prompt = "黄色い布の手前で、右の道へ"
		target = Vector2(0,-6)
	elif status.plan == "scheduled" or status.plan == "walking":
		if player.x > 5.9 and player.y < -3.3:
			arrow = false
			prompt = "ここで少し待つ　 " + peer + " の予定が進んでいます"
		elif player.y < -4.25:
			target = Vector2(7.5,-6)
			prompt = "角を曲がり、相手が見えなくなるまで進む"
		else:
			prompt = "黄色い布の手前で、右の道へ"
			target = Vector2(0,-6)
	else:
		prompt = "青い布のそばで " + peer + " と再会する" if status.plan == "arrived" else peer + " に近づく"
		if player.x > 2.20 and target.y > -3.3:
			target = Vector2(0, -6)
		elif target.x > 2.20 and player.y > -3.3:
			target = Vector2(0, -6)
	var width := _width(prompt, _bold, 17) + (77 if arrow else 44)
	var left := 24.0
	var peer_foot: Vector3 = _game.bodies[peer].position
	if not _game.camera.is_position_behind(peer_foot):
		var foot: Vector2 = _game.camera.unproject_position(peer_foot)
		if foot.y > 587 and foot.x < width + 71 and foot.x > -45:
			left = 1256 - width
	_plate(Rect2(left,608,width,47))
	if arrow:
		var axis := (target-player).normalized().rotated(_game.orbit.yaw)
		if axis.is_zero_approx():
			axis = Vector2.UP
		var origin := Vector2(left+26,632)
		var side := axis.orthogonal() * 6.5
		_canvas.draw_colored_polygon(PackedVector2Array([origin + axis*11, origin - axis*7 + side,
			origin - axis*4, origin - axis*7 - side]), ACCENT)
	_text(Vector2(left + (57 if arrow else 21),639), prompt, 17, ACCENT if complete else IVORY, _bold)


func _journal() -> void:
	var w = _game.world
	var events: Array = w.events
	_canvas.draw_set_transform(_journal_shift)
	var area := Rect2(861,62,395,487)
	_plate(area, Color("0b2526f7"), Color("ebd8a38c"))
	_text(Vector2(887,107), "ふたりの履歴", 23, IVORY, _serif)
	_buttons["history"] = Rect2(Vector2(1137,76) + _journal_shift, Vector2(103,44))
	_text(Vector2(1149,105), "H   閉じる", 15, SOFT)
	_line(Vector2(887,127),Vector2(1230,127),LINE)
	for i in 2:
		var id := "M01" if i == 0 else "F01"
		var resident: Dictionary = w.livs[id]
		var y := 158 + 31*i
		_text(Vector2(887,y), id, 16, ACCENT, _bold)
		var paused: bool = id == w.active and resident.plan in ["scheduled", "walking"]
		var report := "予定を保留中" if paused else _state(resident,w.tick)
		_text(Vector2(957,y), report, 15, ACCENT if resident.plan == "arrived" else IVORY)
		if id == w.active:
			_text(Vector2(1155, y), "操作中", 14, SOFT)
	_line(Vector2(887,208),Vector2(1230,208),LINE)
	if events.is_empty():
		_text(Vector2(887,247), "相手に近づくと記録が始まります", 16, IVORY)
	else:
		for i in 6:
			var index := events.size() - 1 - _offset - i
			if index < 0:
				break
			var e: Dictionary = events[index]
			var y := 248 + i * 42
			_text(Vector2(887,y), clock_text(e.tick), 14, SOFT)
			_canvas.draw_circle(Vector2(950,y-6), 4 if e.kind == "arrive" else 2.5, ACCENT)
			_text(Vector2(965,y), _event_text(e), 15, ACCENT if e.kind == "arrive" else IVORY)
	_line(Vector2(887,490),Vector2(1230,490),LINE)
	var foot := "全 %s 件" % events.size()
	if events.size() > 6:
		foot += "　　ホイールで前後の記録を見る"
	_text(Vector2(887,523),foot,14,SOFT)
	_canvas.draw_set_transform(Vector2.ZERO)


func _event_text(event: Dictionary) -> String:
	var verb: String = EVENTS[event.kind]
	if event.kind in ["meet", "reunite", "part"]:
		return "M01 と F01 が " + verb
	return event.actor + " が " + verb


func clock_text(tick: int) -> String:
	var hour := floori(tick / 216000.0)
	var mm := floori(tick / 3600.0) % 60
	var ss := floori(tick / 60.0) % 60
	return "%d:%02d:%02d" % [hour,mm,ss] if hour else "%02d:%02d" % [mm,ss]


func select_liv(_id: String) -> void:
	_refresh = true


func toast(message: String, steps := 150) -> void:
	_message = message
	_ttl = steps
	_refresh = true


func announce(event: Dictionary) -> void:
	toast(_event_text(event),138)


func update_state() -> void:
	var pointer := _canvas.get_local_mouse_position()
	var next := _hit(pointer)
	if next != _hover:
		_hover = next
		_refresh = true
	if _ttl > 0:
		_ttl -= 1
		if not _ttl:
			_refresh = true
	if _refresh or (_game.started and _game.world.tick % 4 == 0):
		_canvas.queue_redraw()
		_refresh = false


func page(amount: int) -> void:
	_offset = clampi(_offset + amount, 0, maxi(0, _game.world.events.size() - 6))
	_refresh = true


func toggle_history() -> void:
	history = not history
	_journal_shift = Vector2.ZERO
	if history:
		# Keep the other Liv visible through the reunion and while reviewing it.
		var other: Vector3 = _game.bodies[_game.world.peer()].global_position + Vector3.UP
		if not _game.camera.is_position_behind(other) and _game.camera.unproject_position(other).x > 640:
			_journal_shift = Vector2(-837, 48 if _game.started else 0)
	_offset = 0
	_refresh = true


func _hit(p: Vector2) -> String:
	for name in _buttons:
		if _buttons[name].has_point(p):
			return name
	return ""


func click(p: Vector2) -> void:
	var button := _hit(p)
	match button:
		"M01", "F01":
			_game.select_liv(button)
		"resume":
			_game.select_liv(_game.world.active)
		"history":
			toggle_history()
