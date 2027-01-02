"""Small pure numerical controls; real campaign evidence is separate."""
import math
def direction_angle(a,b):
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    if na==0 or nb==0:return None
    return math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))/na/nb))))
def quaternion_angle(a,b):
    # Shortest rotation; q and -q encode the same orientation.
    na=math.sqrt(sum(x*x for x in a));nb=math.sqrt(sum(x*x for x in b))
    if na==0 or nb==0:return None
    return math.degrees(2*math.acos(max(0,min(1,abs(sum(x*y for x,y in zip(a,b))/na/nb)))))
def locked_motion(events,start,end):
    selected=[x for x in events if x["type"]=="mousemove" and x.get("trusted") and x.get("locked") and start<=x["ms"]<=end]
    return [sum(x.get(k) or 0 for x in selected) for k in ("dx","dy")]
def distance(a,b):
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
