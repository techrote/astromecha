extends RefCounted
## Local, human-stepped queue. No scene, control commands, or automatic advance.
const MAX_PENDING := 8
const BODY_LEGS := ["circle","match_body","approach"]
const KINDS := ["circle","match_body","approach","match","step"]
const LABELS := {"circle":"Arc","match_body":"Match body","approach":"RCS approach","match":"World brake","step":"Planar step"}
var revision := 0
var blocked := false
var status := "Add a leg on the left"
var _next_id := 1
var _rows: Array[Dictionary] = []
var _active: Dictionary = {}

func _result(ok: bool, reason: String) -> Dictionary:
	return {"ok":ok,"reason":reason,"revision":revision}

func snapshot() -> Dictionary:
	return {"revision":revision,"blocked":blocked,"status":status,
		"rows":_rows.duplicate(true),"active":_active.duplicate(true)}

func _num(value: Variant, lo: float, hi: float) -> bool:
	return (value is float or value is int) and is_finite(float(value)) and value>=lo and value<=hi

func _valid(kind: String, data: Dictionary) -> bool:
	var allowed: Array = {"circle":["radius_m","speed_m_s","arc_deg","normal","direction"],
		"approach":["stand_off_m"],"step":["offset_m"],"match":[],"match_body":[]}.get(kind,[])
	if data.size()!=allowed.size(): return false
	for key in data:
		if not key in allowed: return false
	match kind:
		"circle":
			return _num(data.radius_m,10,400) and _num(data.speed_m_s,0.5,9) and _num(data.arc_deg,5,360) \
				and (data.normal in [Vector3.UP,Vector3.RIGHT]) and (data.direction in [-1,1]) and not data.direction is bool
		"approach":
			return _num(data.stand_off_m,12,400)
		"step":
			return data.offset_m is Vector2 and data.offset_m.is_finite() and _num(data.offset_m.length(),0.25,12)
	return true

func append(expected: int, kind: String, data: Dictionary, generation: int, target_id: int, lock_revision: int, target_label: String) -> Dictionary:
	if expected!=revision: return _result(false,"stale queue revision")
	if _rows.size()>=MAX_PENDING: return _result(false,"queue full")
	if kind not in KINDS or not _valid(kind,data): return _result(false,"invalid leg parameters")
	if generation<0 or (kind in BODY_LEGS and (target_id<=0 or lock_revision<=0)): return _result(false,"no locked reference")
	var needs_body := kind in BODY_LEGS
	var detail := ""
	match kind:
		"circle": detail="%.0f° at %.0f m / %.1f m/s" % [data.arc_deg,data.radius_m,data.speed_m_s]
		"approach": detail="%.0f m centre" % data.stand_off_m
		"step": detail="%+.1f m side, %+.1f m up" % [data.offset_m.x,data.offset_m.y]
	var row := {"id":_next_id,"kind":kind,"label":LABELS[kind],"detail":detail,"options":data.duplicate(true),
		"generation":generation,"target_id":target_id if needs_body else 0,
		"lock_revision":lock_revision if needs_body else 0,"target":target_label.left(40) if needs_body else ""}
	_next_id+=1
	_rows.append(row)
	revision+=1
	status="Leg added" if _active.is_empty() else "Pending leg added"
	return _result(true,"added")

func edit(expected: int, action: String, id: int = 0) -> Dictionary:
	if expected!=revision: return _result(false,"stale queue revision")
	if action=="clear":
		if _rows.is_empty(): return _result(false,"no pending legs")
		_rows.clear()
		revision+=1
		status="Pending legs cleared"
		return _result(true,"cleared")
	var index := -1
	for i in range(_rows.size()):
		if _rows[i].id==id: index=i; break
	if index<0: return _result(false,"pending leg not found")
	match action:
		"remove": _rows.remove_at(index)
		"up","down":
			var next := index+(-1 if action=="up" else 1)
			if next<0 or next>=_rows.size(): return _result(false,"already at that end")
			var old := _rows[index]
			_rows[index]=_rows[next]
			_rows[next]=old
		_: return _result(false,"unknown edit")
	revision+=1
	status="Pending queue edited"
	return _result(true,"edited")

func rearm(expected: int) -> Dictionary:
	if expected!=revision: return _result(false,"stale queue revision")
	if not _active.is_empty(): return _result(false,"leg running")
	if not blocked: return _result(false,"queue already ready")
	blocked=false
	revision+=1
	status="Re-armed. Continue to start a leg."
	return _result(true,"re-armed")

func inspect_next(expected: int, generation: int, target_id: int, lock_revision: int) -> Dictionary:
	if expected!=revision: return _result(false,"stale queue revision")
	if blocked: return _result(false,"queue disarmed")
	if not _active.is_empty(): return _result(false,"leg already running")
	if _rows.is_empty(): return _result(false,"no pending legs")
	var row := _rows[0]
	if row.generation!=generation: return _result(false,"stale ship generation")
	if row.kind in BODY_LEGS and (row.target_id!=target_id or row.lock_revision!=lock_revision):
		return _result(false,"stale reference lock")
	var result := _result(true,"ready")
	result["leg"]=row.duplicate(true)
	return result

func commit_start(expected: int, id: int) -> bool:
	# The rig calls this in the same synchronous operation as inspect + start.
	if expected!=revision or blocked or not _active.is_empty() or _rows.is_empty() or _rows[0].id!=id:
		return false
	_active=_rows.pop_front()
	revision+=1
	status="Running: "+str(_active.label)
	return true

func finish(outcome: String) -> Dictionary:
	if _active.is_empty(): return {}
	var row := _active
	_active={}
	if outcome=="complete":
		status="Leg done. Continue for next." if not _rows.is_empty() else "Queue complete"
	else:
		blocked=true
		status="Disarmed: "+outcome.replace("_"," ")
	revision+=1
	return row

func disarm(why: String) -> void:
	if blocked or (_rows.is_empty() and _active.is_empty()): return
	blocked=true
	revision+=1
	status="Disarmed: "+why.replace("_"," ")
