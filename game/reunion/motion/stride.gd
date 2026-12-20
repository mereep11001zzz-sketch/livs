extends RefCounted
## Procedural walk cycle for an imported metric skeleton, facing +Z.
## This driver never translates the world body. Each support foot is anchored
## in world space and the swing is clocked by post-collision distance.
signal landed(side: String)

const IDLE := "Idle"
const START := "Start"
const WALK := "Walk"
const STOP := "Stop"
const UP := Vector3.UP
const FWD := Vector3.BACK
const RIGHT := Vector3.RIGHT

class Leg:
	var side: String
	var sign_x: float
	var thigh: int
	var shin: int
	var foot: int
	var toe: int
	var upper: float
	var lower: float
	var span: float
	var ankle: Vector3
	var ball: Vector3
	var heel: Vector3
	var turnout: float
	# 'spot' is the projection of the flat ankle onto the floor.
	var spot := Vector3.ZERO
	var yaw := 0.0
	var pitch := 0.0
	var toe_angle := 0.0
	var lift := 0.0
	var source := Vector3.ZERO
	var from_yaw := 0.0
	var from_pitch := 0.0
	var from_toe := 0.0
	var from_lift := 0.0
	var aim := Vector3.ZERO
	var aim_yaw := 0.0
	var planted := true
	var constrained := false
	var target := Vector3.ZERO
	var foot_delta := Basis.IDENTITY
	var toe_delta := Basis.IDENTITY
	var knee_angle := 0.0

	func remember() -> void:
		source = spot
		from_yaw = yaw
		from_pitch = pitch
		from_toe = toe_angle
		from_lift = lift


var rig: Skeleton3D
var legs: Array[Leg] = []
var rest: Array[Transform3D] = []
var idx := {}
var state := IDLE
var swing := 0
var phase := 0.0
var stride_m := 0.0
var step_m := 0.0
var step_span := 0.0
var pace := 0.0
var lane := 0.0
var distance_m := 0.0
var elapsed := 0.0
var stop_elapsed := 0.0
var stop_beat := 0.0
var stop_sway := 0.0
var stop_drive := 0.0
var beat := 0.0
var sway := 0.0
var drive := 0.0
var half_steps := 0
var _pos := Vector3.ZERO
var _front := FWD
var _yaw := 0.0
var _to_local := Basis.IDENTITY
var _hips := Vector3.ZERO
var _width := 0.0
var _hip_y := 0.0
var _turning := false
var _course := FWD
var _last_plant := -10.0
var _first_stride := false
var _pivot_exit := false
# A direct reversal can go either way around the loaded foot. Choose the
# free foot's side for the half turn, while the physics root keeps its course.
var _reversal := 0.
var _reversal_heading := 0.
var _reversal_direction := 0.
var _reversal_origin := 0.
var _extra_yaw := 0.
var _tightness := 0.
var _step_around := 0.
var _arc_inside := Vector3.ZERO
var _arc_exit := Vector3.ZERO

func bind(skeleton: Skeleton3D) -> bool:
	rig = skeleton
	if rig.get_bone_count() < 21:
		return false
	for i in rig.get_bone_count():
		idx[rig.get_bone_name(i)] = i
		rest.append(rig.get_bone_global_rest(i))
	for joint in ["Hips", "Spine", "Chest", "Neck", "Head"]:
		if not idx.has(joint):
			return false
	_hips = rest[idx.Hips].origin
	_hip_y = _hips.y
	_set_frame(rig.global_basis.z)
	for side in ["L", "R"]:
		var l := Leg.new()
		l.side = side
		l.sign_x = 1.0 if side == "L" else -1.0
		for part in ["Thigh", "Shin", "Foot", "Toe", "UpperArm", "Forearm", "Hand"]:
			if not idx.has(part + "." + side):
				return false
		l.thigh = idx["Thigh." + side]
		l.shin = idx["Shin." + side]
		l.foot = idx["Foot." + side]
		l.toe = idx["Toe." + side]
		l.upper = rest[l.thigh].origin.distance_to(rest[l.shin].origin)
		l.lower = rest[l.shin].origin.distance_to(rest[l.foot].origin)
		l.span = l.upper + l.lower
		l.ankle = rest[l.foot].origin
		l.ball = rest[l.toe].origin - l.ankle
		l.turnout = atan2(l.ball.x, l.ball.z)
		l.heel = Basis(UP,l.turnout) * Vector3(0.0,-l.ankle.y,-l.ankle.y * 0.44)
		if not (l.span > 0.6 and l.span < 1.2 and l.ball.z > 0.06):
			return false
		l.spot = _neutral(l)
		l.yaw = _yaw
		legs.append(l)
	_width = absf(rest[legs[0].thigh].origin.x)
	lane = _width * 0.805
	pace = 1.4
	_set_length(pace)
	return true


func _set_frame(facing: Vector3) -> void:
	_pos = rig.global_position
	_pos.y = 0
	_front = Vector3(facing.x, 0, facing.z).normalized()
	_yaw = atan2(_front.x, _front.z)
	_to_local = Basis(UP, -_yaw)


func _set_length(speed: float) -> void:
	var effective := 0.5 * (legs[0].span + legs[1].span)
	# Leg length and actual speed fix the travel in one double step.
	step_m = effective * clampf(0.785 * pow(maxf(0.24,speed) / 1.4, 0.41),0.45,0.84)
	stride_m = 2.0 * step_m


func _neutral(l: Leg) -> Vector3:
	return _pos + rig.global_basis * Vector3(l.ankle.x,0,l.ankle.z)


func _begin(direction: Vector3, speed: float, first: bool) -> void:
	var moving_leg: Leg = legs[swing]
	moving_leg.remember()
	_course = direction
	_set_length(speed)
	_pivot_exit = not first and _turning and _first_stride
	_first_stride = first
	var angle := absf(_front.signed_angle_to(direction, UP))
	_turning = angle > 0.28
	step_span = step_m * (0.51 if first else 1.0)
	if _turning and first:
		step_span = step_m * 0.405
	elif _pivot_exit:
		step_span = step_m * 0.88
	var turn_yaw := atan2(direction.x, direction.z)
	var aim_forward := step_m * (0.36 if _turning and first else 0.46)
	var ahead := Basis(UP,turn_yaw)
	if _step_around > .30:
		step_span=speed*(.16-.039*_tightness)
		aim_forward=.105
	elif _step_around > .09:
		step_span=speed*.235
		aim_forward=.17
	moving_leg.aim_yaw = turn_yaw
	moving_leg.aim = _pos + ahead * Vector3(moving_leg.sign_x*(lane + (.051 if _turning and first else 0.0)),0,step_span + aim_forward)
	if _reversal > .24:
		moving_leg.aim = _pos + ahead*Vector3(moving_leg.sign_x*.179,0,step_span-.123)


func _walk(dt: float, movement: Vector3) -> void:
	var speed := movement.length() / maxf(dt,0.00001)
	var direction := movement.normalized()
	var origin := _pos
	if state == IDLE or state == STOP:
		if state == IDLE or (legs[0].planted and legs[1].planted):
			swing = 0 if direction.dot(rig.global_basis.x) >= 0.0 else 1
		else:
			swing = 0 if legs[0].spot.distance_to(_pos) > legs[1].spot.distance_to(_pos) else 1
		phase = 0.0
		state = START
		pace = speed
		_pos = origin - movement
		_begin(direction,pace,true)
		_pos = origin
	pace = lerpf(pace,speed,0.16)
	# A sharp change of course shortens the pending step. Never teleport a
	# supporting foot to the next contact at a direction change.
	if _course.dot(direction) < 0.75:
		var carried_beat := beat
		if phase > 0.905 and legs[swing].lift < .007:
			swing = 1 - swing
		phase = 0.0
		var previous := _course
		_step_around = 0.
		_begin(direction, pace, true)
		var pivot: Leg = legs[1-swing]
		var soon: Leg = legs[swing]
		var old_x := UP.cross(previous).normalized()
		var new_x := UP.cross(direction).normalized()
		var small_turn := smoothstep(.06,.66,previous.dot(direction))
		_tightness = smoothstep(.13,.68,-previous.dot(direction)) if previous.dot(direction)>-.99 else 0.
		var stance_side := (pivot.spot-_pos).dot(new_x)*pivot.sign_x
		if previous.dot(direction) < -.99998 and _front.dot(previous) > .99:
			# A short first placement and a shorter transfer avoid switching
			# pressure while the feet overlap in the body's turning frame.
			_reversal = .50
			_reversal_direction = soon.sign_x
			_reversal_origin = atan2(previous.x,previous.z)
			_step_around = .56
			var incoming := (pivot.spot-_pos+movement).dot(previous)
			step_span = speed*clampf(.194-.25*incoming,.135,.232)
			var margin := clampf(.226+incoming*.08,.195,.25)
			soon.aim = _pos - movement + direction*(step_span+margin) + new_x*soon.sign_x*.112
			soon.aim_yaw = _reversal_origin + _reversal_direction*2.060
			_arc_inside = previous*(incoming*.65)
			_arc_exit = previous*(incoming*.21)
		elif stance_side < step_m*.19 and soon.sign_x*direction.dot(old_x)<0:
			_step_around = .56
			step_span = speed * (.163-.029*_tightness)
			var angle_gap := previous.signed_angle_to(direction,UP)
			var age := (pivot.spot-_pos).dot(previous)
			soon.aim = pivot.spot + old_x*soon.sign_x*(.117+.026*smoothstep(.206,.292,age)+.021*_tightness) + previous*(.198-.043*_tightness)
			soon.aim_yaw = atan2(previous.x,previous.z)+angle_gap*(.39-.12*_tightness)
			var beyond := clampf(.085+age*.70,.023,.302)
			_arc_inside = previous*beyond-direction*(.166-.061*_tightness)
			_arc_exit = previous*(beyond*(.62+.19*_tightness))-direction*(.147+.038*_tightness)
		elif stance_side < -.087 + .108*small_turn and soon.sign_x*direction.dot(old_x)>0:
			_step_around = .56
			step_span = speed*.148
			soon.aim = _pos - movement + direction*(step_span+.113) + new_x*soon.sign_x*(lane+.056)
			_arc_inside = previous*(stance_side*.52)-direction*.105 + new_x*soon.sign_x*.106*small_turn
			_arc_exit = previous*(stance_side*.27)-direction*.041
		beat = carried_beat
		state = START
	var dist := movement.length()
	distance_m += dist
	phase += dist / step_span
	var u := minf(phase,1.0)
	var a: Leg = legs[swing]
	var b: Leg = legs[1-swing]
	var release := 0.0 if _first_stride or _step_around>.15 else (0.025 if _pivot_exit else 0.077)
	var fly := clampf((u-release)/(1.0-release),0.0,1.0)
	var t := smoothstep(0.0, 1.0, fly)
	var reach := sin(PI*fly)
	var heel_strike := -0.165
	# Replan a future contact as the player steers. Lock the endpoint
	# before landing and leave the opposite (loaded) foot in place.
	if u < 0.84 and direction.dot(_course) < 0.99995:
		_course = direction
		a.aim_yaw = atan2(direction.x, direction.z)
		a.aim = _pos + Basis(UP, a.aim_yaw) * Vector3(a.sign_x * lane,0,(1.0-u)*step_span+step_m*0.458)
	a.spot = a.source.lerp(a.aim,t)
	var arc := wrapf(a.aim_yaw-a.from_yaw,-PI,PI)
	if absf(arc)>PI-.001:
		arc = signf(wrapf(_yaw-a.from_yaw,-PI,PI))*PI
	a.yaw = a.from_yaw + arc*t
	a.lift = a.from_lift*(1.0-t) + maxf(0.0,a.span*(0.038 if _first_stride else 0.057)-.66*a.from_lift) * pow(maxf(0,reach),1.3)
	var release_pitch := a.from_pitch
	if not _first_stride:
		release_pitch = lerpf(a.from_pitch,.25 if _step_around > .24 else 0.51,smoothstep(0,maxf(.11,release),u))
	var toe_peak := minf(0.45, 0.16+a.from_pitch*.44) if _first_stride else 0.59
	if _step_around > .24:
		toe_peak = minf(toe_peak,.32)
	a.pitch = lerpf(release_pitch, toe_peak, smoothstep(0,0.22,fly))
	a.pitch = lerpf(a.pitch, heel_strike, smoothstep(0.19,0.93,fly))
	a.toe_angle = minf(a.pitch,0.31*smoothstep(0.04,0.38,fly))
	a.planted = u <= release
	b.planted = true
	b.lift = 0
	if _first_stride:
		b.pitch = lerpf(b.pitch,0.0,0.36) if u < 0.64 else 0.21*smoothstep(0.64,1.0,u)
	else:
		b.pitch = heel_strike*(1.0-smoothstep(0,.24,u)) + 0.35*smoothstep(.66,1.07,u)
	b.toe_angle = minf(0,b.pitch)
	drive = move_toward(drive,1.0,dt*5.8)
	var m := u if not _first_stride else .5+.5*u
	var goal_beat := a.sign_x*cos(PI*m)
	beat = move_toward(beat,goal_beat,dt*9.0)
	sway = move_toward(sway,-a.sign_x*sin(PI*u),dt*10.0)
	if phase >= 1.0:
		a.planted = true
		a.lift = 0
		if elapsed - _last_plant > 0.125:
			landed.emit(a.side)
			_last_plant = elapsed
		half_steps += 1
		var leftover := (phase-1.0)*step_span
		swing = 1-swing
		_pos = origin - direction*leftover
		_begin(direction,pace,false)
		_pos = origin
		phase = leftover / step_span
		state = WALK


func _settle(dt: float) -> void:
	if state == IDLE:
		beat = 0
		sway = 0
		drive = 0
		for l in legs:
			l.spot = _neutral(l)
			l.yaw = _yaw
			l.pitch = 0
			l.toe_angle = 0
			l.lift = 0
			l.planted = true
		return
	if state != STOP:
		state = STOP
		stop_elapsed = 0.0
		stop_beat = beat
		stop_drive = drive
		stop_sway = sway
		# If both feet are down, the trailing foot returns first.
		if legs[swing].planted and not legs[1-swing].planted:
			swing = 1-swing
		for l in legs:
			l.remember()
	stop_elapsed += dt
	var settle := 1.0 - smoothstep(0,.51,stop_elapsed)
	beat = stop_beat * settle
	sway = stop_sway * settle
	drive = stop_drive * settle
	for j in 2:
		var l: Leg = legs[(swing+j)%2]
		var u := clampf((stop_elapsed-0.233*j)/.232,0,1)
		var t := smoothstep(0,1,u)
		var target := _neutral(l)
		var gap := l.source.distance_to(target)
		var was_up := not l.planted
		l.spot = l.source.lerp(target,t)
		l.yaw = lerp_angle(l.from_yaw,_yaw,t)
		l.lift = (1-t)*l.from_lift + minf(.042,.128*gap) * sin(u*PI)
		l.pitch = lerpf(l.from_pitch,0,t)
		l.toe_angle = lerpf(l.from_toe,0,t)
		l.planted = u <= 0.0 or u >= 1.0
		if was_up and u >= 1.0 and gap > .065 and elapsed - _last_plant > .12:
			landed.emit(l.side)
			_last_plant = elapsed
	if stop_elapsed >= .52:
		state = IDLE
		phase = 0

func _prepare_foot(l: Leg) -> void:
	# Rock the whole foot over the heel, then rotate about the ball with
	# independent toe extension. Pitch is positive when the heel rises.
	var local := _to_local * (l.spot-_pos)
	var r := wrapf(l.yaw - _yaw,-PI,PI)
	var old := local
	var side := l.sign_x * local.x
	# During an abrupt pivot, protect the knees from crossing the midline.
	if not l.planted:
		var free := smoothstep(.002,.018,l.lift)
		r = lerpf(r,clampf(r,-.78,.78),free)
		var flare := .051*smoothstep(.24,.86,absf(r))
		if _step_around > 0.:
			var anchor: Leg = legs[1-swing]
			var home := _to_local * (anchor.spot-_pos)
			local.x = lerpf(local.x, l.sign_x * maxf(side,home.x*l.sign_x+.246),smoothstep(.002,.033,l.lift))
		else:
			local.x = lerpf(local.x,l.sign_x*(clampf(side,.033,.356)+flare),free)
	local.z = clampf(local.z, -0.72*l.span, 0.65*l.span)
	l.constrained = local.distance_to(old) > .0005 or absf(r) > 1.10
	r = clampf(r,-2.61,2.61)
	var yaw := Basis(UP,r)
	var roll_axis := Basis(UP,l.turnout)
	l.foot_delta = yaw * roll_axis * Basis(RIGHT,l.pitch) * roll_axis.inverse()
	l.toe_delta = yaw * roll_axis * Basis(RIGHT,l.toe_angle) * roll_axis.inverse()
	var pivot := l.heel if l.pitch < 0 else l.ball
	l.target = local + UP*(l.ankle.y+l.lift) + yaw*pivot - l.foot_delta*pivot


func _orient(i: int, delta: Basis) -> void:
	var basis := delta * rest[i].basis
	var parent := rig.get_bone_parent(i)
	if parent >= 0:
		basis = rig.get_bone_global_pose(parent).basis.inverse() * basis
	rig.set_bone_pose_rotation(i,basis.orthonormalized().get_rotation_quaternion())


func _armature(dt: float) -> void:
	var idle := 1.0-drive
	var breath := sin(elapsed*1.87) * idle
	var rotation := beat*drive
	var lean := sway*drive
	var pelvis := Basis(UP, rotation*.095)*Basis(FWD,lean*.031)
	var pivot := _hips + Vector3(lean*.023,0,.007*drive)
	if _step_around > 0.:
		_step_around = maxf(0., _step_around-dt)
		var t := .56-_step_around
		t += .27*_tightness*minf(t,.337)*(1.-smoothstep(.337,.545,t))
		var lag := _arc_inside*smoothstep(-.032,.17,t)
		lag = lag.lerp(_arc_exit,smoothstep(.17,.32,t))
		lag *= 1.-smoothstep(.32,.56,t)
		pivot += _to_local*lag
	else:
		_tightness = 0.
	var target_y := _hips.y - drive*(.010+.034*beat*beat) - .0013*idle - .00082*breath
	var max_y := _hips.y + 0.002
	for l in legs:
		_prepare_foot(l)
		var offset := pelvis * (rest[l.thigh].origin-_hips)
		var reach := l.target - (pivot+offset)
		var limit := l.span * (1.0 - 0.0012*drive)
		var vertical := sqrt(maxf(0,limit*limit-reach.x*reach.x-reach.z*reach.z))
		max_y = minf(max_y,l.target.y + vertical - offset.y)
	# Always allow the hips to descend for a newly loaded leg. Recovery
	# follows the arc of the next step instead of extending past reach.
	_hip_y = minf(max_y, move_toward(_hip_y,target_y,dt * 0.51))
	pivot.y = _hip_y
	rig.set_bone_pose_position(idx.Hips,pivot)
	_orient(idx.Hips,pelvis)
	var chest := Basis(UP,-rotation*.084) * Basis(FWD,-lean*.024) * Basis(RIGHT,.045*drive+.006*breath)
	_orient(idx.Spine,Basis(UP,rotation*.012)*Basis(RIGHT,.026*drive))
	_orient(idx.Chest,chest)
	_orient(idx.Neck,Basis(UP,-rotation*.03)*Basis(RIGHT,.022*drive+.004*breath))
	_orient(idx.Head,Basis(UP,-rotation*.012+idle*.017*sin(elapsed*1.17))*Basis(RIGHT,.003*breath-.008*drive))
	for l in legs:
		_leg(l)
		var s := l.sign_x
		var arm := idx["UpperArm."+l.side] as int
		var elbow := idx["Forearm."+l.side] as int
		var hand := idx["Hand."+l.side] as int
		var wave := rotation*s
		var flex := (.155 + .090*wave) * drive
		var base := -wave*.281 + .045*drive + .007*breath
		var roll := s*(.026*drive + .018*absf(wave) + (.081+.036*_tightness)*smoothstep(.149,.303,s*(l.target.x-_tightness*pivot.x)))
		var arms := Basis(UP,-rotation*.067)*Basis(FWD,roll)
		_orient(arm, arms*Basis(RIGHT,base))
		_orient(elbow, arms*Basis(RIGHT,base-flex))
		_orient(hand, arms*Basis(RIGHT,base-flex*.77))


func _leg(l: Leg) -> void:
	var hip := rig.get_bone_global_pose(l.thigh).origin
	var diff := l.target-hip
	var dist := clampf(diff.length(),absf(l.upper-l.lower)+.00001,l.span-.000001)
	var dir := diff.normalized()
	# Pole points forward, with the mild natural turnout of this foot.
	var forward := Vector3(l.sign_x * 0.117, 0, 1)
	var pole := (forward-dir*dir.dot(forward)).normalized()
	var along := (l.upper*l.upper - l.lower*l.lower + dist*dist) / (2.0*dist)
	var arc := sqrt(maxf(0.0,l.upper*l.upper-along*along))
	var knee := hip + along*dir + arc*pole
	var upper := (knee-hip).normalized()
	var lower := (l.target-knee).normalized()
	l.knee_angle = rad_to_deg(atan2(upper.cross(lower).x,upper.dot(lower)))
	var high := (rest[l.shin].origin-rest[l.thigh].origin).normalized()
	var low := (rest[l.foot].origin-rest[l.shin].origin).normalized()
	_orient(l.thigh,Basis(Quaternion(high,upper)))
	_orient(l.shin,Basis(Quaternion(low,lower)))
	_orient(l.foot,l.foot_delta)
	_orient(l.toe,l.toe_delta)


func advance(dt: float, travel: Vector3, facing: Vector3, grounded: bool) -> void:
	_set_frame(facing)
	elapsed += dt
	var flat := Vector3(travel.x,0,travel.z)
	if grounded and flat.length_squared() > 0.000001:
		_walk(dt,flat)
	else:
		_settle(dt)
	if _reversal > 0. and _course.dot(Basis(UP,_reversal_origin).z) > -.999:
		_reversal = 0.
	if _reversal > 0.:
		_reversal = maxf(0.,_reversal-dt)
		_reversal_heading = _reversal_origin + _reversal_direction*(.5-_reversal)*TAU
		_extra_yaw = wrapf(_reversal_heading-_yaw,-PI,PI)
	elif absf(_extra_yaw) > .000001:
		_reversal_heading = rotate_toward(_reversal_heading,_yaw,TAU*dt)
		_extra_yaw = wrapf(_reversal_heading-_yaw,-PI,PI)
	if absf(_extra_yaw) > .000001:
		_yaw = _reversal_heading
		_front = Basis(UP,_yaw).z
		_to_local = Basis(UP,-_yaw)
	_armature(dt)
	if absf(_extra_yaw) > .000001:
		var turn := Basis(UP,_extra_yaw)
		rig.set_bone_pose_position(idx.Hips, turn*rig.get_bone_pose_position(idx.Hips))
		rig.set_bone_pose_rotation(idx.Hips,turn.get_rotation_quaternion()*rig.get_bone_pose_rotation(idx.Hips))
