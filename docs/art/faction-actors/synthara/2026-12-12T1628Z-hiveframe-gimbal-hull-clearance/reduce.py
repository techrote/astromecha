import json,collections
d=json.load(open('result.json')); rs=d.pop('pose_contacts')
c=collections.Counter((a,b) for q in rs for a,b,_ in q['new'])
d.update(poses_with_any_contact=len(rs),new_pairs_pose_count=sum(bool(q['new']) for q in rs),distinct_new_pairs=len(c),new_in_neutral_flower_and_fold=sum(bool(q['new']) for q in rs if q['flower']==q['fold']==0),new_yaw_only_at_neutral=sum(bool(q['new']) for q in rs if q['flower']==q['fold']==q['pitch']==0),new_pitch_only_at_neutral=sum(bool(q['new']) for q in rs if q['flower']==q['fold']==q['yaw']==0),frequent_new_pairs=c.most_common(8),earliest_novel=next(q for q in rs if q['new']))
open('summary.json','w').write(json.dumps(d,indent=2)+'\n')
print(json.dumps(d))
