"""Second fixed-U return route: choose lower rim middle holes, not the occupied corners."""
import io,json,runpy,sys
from contextlib import redirect_stdout
import numpy as np
with redirect_stdout(io.StringIO()):
    grid=runpy.run_path(sys.argv[3])
rings=grid['rings']; stat=grid['stat']; data=grid['d']
# Hold only broad shape for one candidate at each site; no actuator or torque inference.
lower={r['id']:np.array(r['positions']).reshape(-1,3) for r in data['inherited'] if r['group']=='lower_candidate_slider_not_reaction_mount'}
fixed={r['id']:np.array(r['positions']).reshape(-1,3) for r in data['inherited'] if r['group']=='original_palm_static'}
candidates=[]
for a,x,n in rings:
    if abs(x[0])==32 and abs(x[2])==32:continue
    for b,y,m in stat:
        if abs(n@m)<.999:continue
        d=y-x
        offset=d.copy();offset[np.argmax(abs(n))]=0
        od=np.linalg.norm(offset); ad=abs(d@n)
        # Only 8 mm OEM row centers and intervals up to five pitches; not arbitrary custom anchor.
        if not (od>0 and od<=40 and ad<=32 and np.allclose(offset/8,np.rint(offset/8))):continue
        # Two-plane link requires two spans: straight short OEM centerline projection at each level.
        # Select pieces only if lateral offset is along one world axis; don't use diagonal legs.
        indices=np.flatnonzero(np.abs(offset)>1e-6)
        if len(indices)!=1:continue
        j=indices[0]
        for level in {-32.,-40.}:
            mid=(x+y)/2; mid[1]=level
            radius=np.array([3.6,4,3.6]); radius[j]=od/2+3.6
            A=mid-radius;B=mid+radius
            neg=[]
            for name,V in {**fixed,**lower}.items():
                if name in [a,b]:continue
                lo,hi=V.min(0),V.max(0)
                gap=max((lo-B).max(),(A-hi).max())
                if gap< -1e-6:neg.append(name)
            candidates.append(dict(level_Y=level,site=a,root=b,from_mm=x.tolist(),to_mm=y.tolist(),lateral_mm=float(od),
                  axial_mm=float(ad),beam_pitch_count=int(od/8)+1,static_other_envelope_overlaps=neg,swept_cup_checked=False))
candidates.sort(key=lambda r:(len(r['static_other_envelope_overlaps']),r['lateral_mm'],r['site'],r['root'],r['level_Y']))
print(json.dumps(dict(scope='Static candidate geometry only; no claim that longer spans remove existing corner failures or can transmit load.',
  assessed=len(candidates),without_other_fixed_prim_and_lower_aabb_overlap=sum(not r['static_other_envelope_overlaps'] for r in candidates),
  best=candidates[:12]),indent=2))
