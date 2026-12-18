"""Screen an unchanged fixed-U lower cup for native straight fastener paths."""
from pathlib import Path
from functools import lru_cache
import hashlib,itertools,json,subprocess,sys
import numpy as np
repo=Path(sys.argv[1]); extract=Path(sys.argv[2])
assert hashlib.sha256(extract.read_bytes()).hexdigest()=='6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510'
mpd=(repo/'mechanical/inputs/baseline-machine-899.mpd').read_bytes()
assert hashlib.sha256(mpd).hexdigest()=='5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56'
files={}
for sec in mpd.decode().replace('\\','/').split('0 FILE ')[1:]:
    n,body=sec.split('\n',1);files[n.lower()]=body
@lru_cache(None)
def holes(pid):
    h=[]
    for line in files[pid].splitlines():
        a=line.split()
        if len(a)!=15 or a[0]!='1':continue
        v=np.array(a[2:5],float);M=np.array(a[5:14],float).reshape(3,3)
        if a[-1] in ('peghole.dat','beamhole.dat'):
            # peghole at a face, axis inward. Pair opposite ends with center four mm inward.
            d=M[:,1]; d/=np.linalg.norm(d)
            if a[-1]=='peghole.dat':v=v+10*d
            h.append((v,d))
    seen={}
    for v,d in h:
        j=int(np.argmax(abs(d)))
        if abs(d[j])>.999:
            seen[tuple(v),j]=(v,np.eye(3)[j])
    return list(seen.values())
assert len(holes('40490.dat'))==9 and len(holes('32278.dat'))==15
def mat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
d=json.loads(subprocess.check_output(['node',str(extract),str(repo),'0']))
rings=[]; stat=[]
for p in d['inherited']:
    if p['part'] not in ('40490.dat','32278.dat'):continue
    if p['group']=='lower_candidate_slider_not_reaction_mount':dest=rings
    elif p['group']=='original_palm_static':dest=stat
    else:continue
    q=mat(p['quaternion'])
    for v,w in holes(p['part']):
        dest.append((p['id'],np.around(np.asarray(p['center'])+(q@v)*.4,6),np.around(q@w,6)))
limit=32 # original 4L long axle length; this is already generous for short existing pins.
direct=[]; best=[]; parallel=[]
for a,x,n in rings:
    c=[]
    for b,y,m in stat:
        if abs(n@m)<.999:continue
        do=y-x
        center_sep=abs(float(do@n))
        side=np.linalg.norm(do-(do@n)*n)
        parallel.append((round(float(side),6),round(center_sep,6),a,b,x.tolist(),y.tolist(),n.tolist()))
        if side<1e-6:
            r=dict(cage=a,cage_hole=x.tolist(),frame=b,frame_hole=y.tolist(),axis=n.tolist(),
              center_separation_mm=round(center_sep,6),minimum_axle_mm_for_two_8mm_full_bores=round(center_sep+8,6))
            if center_sep+8<=limit:direct.append(r)
            c.append(r)
    if c:best.append(min(c,key=lambda r:r['minimum_axle_mm_for_two_8mm_full_bores']))
# Source-derived rigid geometry across whole direction families, not an approximate box intersection.
nearest={}
for j in range(3):
    group=[row for row in parallel if abs(row[-1][j])>.999]
    if not group: continue
    a=min(group)
    off,ax,cage,frame,A,B,n=a
    nearest[str(j)]=dict(lateral_offset_mm=off,axial_offset_mm=ax,cage=cage,frame=frame,cage_hole=A,frame_hole=B,axis=n)
assert len(rings)==72 and len(stat)==336
assert not best and not direct and all(v['lateral_offset_mm']>0 for v in nearest.values())
# Compare only simple stock 40490/32278 holds, not claiming no other hole family or offset linkage.
print(json.dumps(dict(scope='Same original nominal fixed-U pose, four columns retained. No new actuation, lift, support, torque, or assembly claim.',
    native_lower_rim_hole_count=len(rings),native_fixed_rail_hole_count=len(stat),
    exact_collinear_4L_full_bore_possible=direct,
    nearest_parallel_by_axis=nearest,near_collinear_anchors=sorted(best,key=lambda x:x['minimum_axle_mm_for_two_8mm_full_bores'])[:16]),indent=2))
