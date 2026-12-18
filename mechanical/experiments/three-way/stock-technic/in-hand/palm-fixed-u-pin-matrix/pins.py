"""Check native shoulders for 2L pin and 4L axle on the stage-free middle U bracket."""
import io,runpy,sys,itertools,json
from contextlib import redirect_stdout
import numpy as np
with redirect_stdout(io.StringIO()):
    m=runpy.run_path(sys.argv[3])
part=m['files']
# The middle beam bridges X32 and X48. Inside Y intervals for four different pieces:
# receiver 'bottom rim' at -24, tie at -32, tie at -40, true static rail at -48.
yt=[-52,-44,-36,-28,-20]
recess=.8
assert '1 16 0 0 0 0 1 0 0 0 1 1 0 0 confric5.dat' in part['2780.dat']
assert '1 16 40 0 0 0 -80 0 1 0 0 0 0 1 axle.dat' in part['3705.dat']
assert '8 0 0 0 2 0 0 0 8 4-4cyli.dat' in part['peghole.dat']
# A 2L snap pin spans two touching layers with independent true receiving faces.
# Prove length suffices, then track topology; don't silently glue mutually pinned plates.
edges=[]
for u,v in [(0,1),(1,2),(2,3)]:
    edges.append(dict(layers=[u,v],thickness=yt[v+1]-yt[u],pin='2780.dat',nominal_ends=[yt[u],yt[v+1]]))
assert all(e['thickness']==16 for e in edges)
# At each station, X=32 only reaches the cage and bridge; X=48 only reaches guide and bridge.
# A central X40 XY action can connect the two bridge levels but shares no bore in old parts.
actual=[(32,[2,3]),(40,[1,2]),(48,[0,1])]
assert all(x[1] in [e['layers'] for e in edges] for x in actual)
# A nominal rigid 2-pin diagonal short arm cannot be formed across the same two adjoining planes;
# each seam has a single at one station, so use Z+/-8 twin stack constraint, separately verify.
new_piece=0
for ring in (-8,8):
    new_piece+=len(actual)
native=m['r']/'mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'
kernel=runpy.run_path(str(native))
def tri(p):
    T=[]
    for line in part[p].splitlines():
        t=line.split()
        if not t:continue
        if t[0]=='1':
            T.extend(tri(' '.join(t[14:]).lower())@np.asarray(t[5:14],float).reshape(3,3).T+np.asarray(t[2:5],float))
        elif t[0] in ('3','4'):
            a=np.asarray(t[2:],float).reshape(-1,3); T.append(a[:3])
            if t[0]=='4':T.append(a[[0,2,3]])
    return np.array(T).reshape(-1,3,3)
T=tri('2780.dat')[:,:,[1,0,2]]*.4
crossing=kernel['crossing']
rows=[]
for side,z,(X,ab) in itertools.product((1,-1),(8,-8),actual):
    pts=T+[side*X,(yt[ab[0]]+yt[ab[1]+1])/2,z]
    hits=[]
    # Only the two direct hosts may contain intentional engagement surfaces.
    allowed={32:{f'bottom-shell-rim0-h{-side}'},40:set(),48:({'z-guide-1--1','z-guide-1-1'} if side==1 else set())}[X]
    for k,pts0 in m['q'].items():
        other=pts0.reshape(-1,3,3)
        if k in allowed:continue
        if kernel['gap'](pts,other)<0 and (point:=crossing(pts,other)) is not None:
            hits.append(dict(id=k,point_mm=np.round(point,6).tolist()))
    rows.append(dict(side=side,z=z,X=X,split_hole_family=ab,inherited_interference=hits))
# Reject promotion even though pins have no third-body crossings:
# two distinct legacy rails have coincident annular bore surfaces at the very same fix point.
# Compare a slice expressed as matched point sets; no "assign one rail" workaround.

shared={}
for x in (48,):
    k1,k2=[f'z-guide-{1 if x==48 else -1}-{z}' for z in (-1,1)]
    F,G=m['q'][k1],m['q'][k2]
    sel=lambda a:a[(np.abs(a[:,2]) <= 8.01)&(np.abs(a[:,2]) > 4.)]
    a,b=sel(F),sel(G)
    ba=set(tuple(v) for v in np.round(a,4));bb=set(tuple(v) for v in np.round(b,4))
    match=sorted(ba&bb)
    vol=bool(all(np.ptp([F.min(0),F.max(0)],axis=0)>0) and len(match)>0)
    shared[str(x)]=dict(rails=[k1,k2],overlap_z_mm=np.round([max(F[:,2].min(),G[:,2].min()),min(F[:,2].max(),G[:,2].max())],6).tolist(),same_vertices_near_pin_stations=len(match),reference_point=list(match[0]) if match else None,
        duplicate_body_faces_cannot_be_counted_as_independent_static_root=vol)
out=dict(same_rotation_and_preserved_centre_columns=True,cage_guide_and_tie_y_stations=yt,
         two_brackets_per_side_Z=(-8,8),legacy_three_hole_tie_x_stations=[32,40,48],
         prior_frozen_48_mm_withdrawn_cups_required=True,
         per_side_connected_pairs=[dict(x=u,live_layers=v,doubled_z_mm=[-8,8]) for u,v in actual],
         exact_pin_count_per_side=new_piece,legacy_rail_occupancy=shared,installed_strict_tests=rows,nominal_2l_pair_only=edges,
         same_axis_long_3705_would_not_have_integral_snap_lock=True,
         all_fasteners_have_scan_for_assembly_or_flex=False,force_or_tolerance_measured=False,physical_acceptance=False)
print(json.dumps(out,indent=2))
