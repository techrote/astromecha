"""Offline review of recorded native event displacement versus observed cursor.
Does not control the application or infer browser event times from tick count.
"""
import json,math,statistics,bisect,sys
from pathlib import Path
p=Path(sys.argv[1]);r=json.loads((p/'run.json').read_text())
batches=r.get('instrumented_batches') or []
samples=[s for b in batches for s in b['payload'].get('samples',[])]
inputs=[s for b in batches for s in b['payload'].get('inputs',[])]
sequences=[e['sequence'] for e in inputs]
settings=(r.get('initial_state') or {}).get('settings') or {}
sensitivity=float(settings.get('mouse_sensitivity',1.0));ysign=-1 if settings.get('invert_y') else 1
rows=[];excluded={}
def skip(key):excluded[key]=excluded.get(key,0)+1
for a,b in zip(samples,samples[1:]):
 if a['tick']<(r.get('initial_state') or {}).get('physics_tick',0):skip('before_ordinary_pilot_armed_state');continue
 if a.get('generation')!=b.get('generation') or a.get('viewport')!=b.get('viewport'):skip('generation_or_viewport_change');continue
 left=bisect.bisect_right(sequences,a['latest_input_sequence']);right=bisect.bisect_right(sequences,b['latest_input_sequence'])
 ev=inputs[left:right];motion=[e for e in ev if e.get('class')=='InputEventMouseMotion']
 if not motion:continue
 if any(e.get('mouse_captured') is False or e.get('input_armed') is False or e.get('menu') is True for e in motion):skip('unadmitted_motion_event');continue
 if any(s.get('camera_freelook') or s.get('retained_world_target') or s.get('menu') or not s.get('armed',True) or (s.get('alignment') or {}).get('active') for s in (a,b)):skip('orbit_alignment_or_menu');continue
 if any(e.get('class')=='InputEventKey' and e.get('pressed') for e in ev):skip('key_transition');continue
 old=[a['viewport'][i]/2*(1+a['aim_cursor'][i]) for i in (0,1)]
 got=[b['viewport'][i]/2*(1+b['aim_cursor'][i]) for i in (0,1)]
 movement=[sum(e['relative'][i] for e in motion)*sensitivity*(ysign if i else 1) for i in (0,1)]
 expected=old.copy()
 for e in motion:
  for i in (0,1):expected[i]=max(.04*a['viewport'][i],min(.96*a['viewport'][i],expected[i]+e['relative'][i]*sensitivity*(ysign if i else 1)))
 error=math.dist(expected,got)
 rows.append({'tick':b['tick'],'mode':b['mode'],'events':len(motion),'requested_engine_relative_px':movement,'observed_cursor_delta_viewport_px':[got[i]-old[i] for i in (0,1)],'expected_after_clamp':expected,'actual':got,'error_viewport_px':error})
def stats(v):
 v=sorted(v)
 return {'n':len(v),'median':statistics.median(v),'p95':v[math.ceil(.95*len(v))-1],'max':v[-1]} if v else {'n':0}
report={'source':r.get('source'),'scenario':r['scenario'],'settings_at_initial':{'mouse_sensitivity':sensitivity,'invert_y':ysign<0},'eligible_event_windows':len(rows),'excluded':excluded,'error_viewport_px':stats(x['error_viewport_px'] for x in rows),'failures_gt_0_02_px':[x for x in rows if x['error_viewport_px']>.02],'mode_coverage':sorted(set(x['mode'] for x in rows)),'rows':rows,'limits':['Engine accepted event.relative versus subsequent requested cursor state, in Godot viewport pixels; not browser CSS displacement or encoded video pixel coordinates.','Windows containing keys, orbit, retained-world alignment, menus or generation/viewport changes excluded; no assumption those are ordinary free aim.','Current event-level capture/armed/menu flags exclude motion that arrives before pointer capture; historical specimens lacking these fields rely on the coarser initial-state and sample admission filters.','Settings taken from initial observed state; unsuitable if scenario changes mouse sensitivity/inversion.']}
(p/'input-displacement-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('rows','source')},indent=2))
