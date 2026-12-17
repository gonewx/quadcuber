"""Continuous physical-mesh envelope for the prior F65 → F0 fixed-B candidate."""
from functools import cache
from hashlib import sha256
from pathlib import Path
from itertools import product
import math
import importlib.util
import sys,json,numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
lock_rel='mechanical/experiments/three-way/stock-technic/four-arm/fixed-B-cheek-stop/report.json'
lock_path=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root/lock_rel
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    path=lock_path if rel==lock_rel else root/rel
    assert sha256(path.read_bytes()).hexdigest()==h,rel
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
base=root/'mechanical/experiments/three-way'
sc=importlib.util.spec_from_file_location('frozen_B',base/'four-arm/build.py')
B=importlib.util.module_from_spec(sc);sc.loader.exec_module(B)
C,M=B.C,B.M
nk=base/'stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(nk.read_text(),'native_check.py','exec'),kern)
box,strict=kern['bounds'],kern['crossing']
prev=json.loads(lock_path.read_text())['new']
cage=[(row['id'],row['part'],(C.mesh(row['part'])@np.asarray(row['rotation']).T)*.4+row['xyz']) for row in prev]
seat=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(seat)==311 and len(cage)==14

def arming(f):
 D={}; st=C.state_parts({a:(M.OPEN_S,{'F':f,'B':0,'L':65,'R':65}[a]) for a in M.ARMS},True)
 ct={}
 for j,p in enumerate(st):
  k=ct.get(p.arm,0); ct[p.arm]=k+1;D[p.arm,k]=p
 return D
static=arming(0); test=arming(17.31)
moving=[]; st=[]
for k,p in static.items():
 q=test[k]
 varies=not (np.allclose(p.pos,q.pos,rtol=0,atol=1e-8) and np.allclose(p.rot,q.rot,rtol=0,atol=1e-8))
 assert varies == (k[0]=='F' and bool(p.head)),(k,p.name,p.head)
 if varies:moving.append((k,p.name,p.note,C.world(p)))
 else:st.append((k,p.name,p.note,C.world(p)))
for j,p in enumerate(seat):
 k=(('KEY' if 'working_key' in p.note else 'BASE'),j);st.append((k,p.name,p.note,C.world(p)))
for n,p,g in cage:st.append((('LOCK',n),p,n,g))

Y=M.ARM_ROT['F']; axis=Y[:,0]
def roll(theta):return Y@M.rot_x(theta)@Y.T
xy=np.abs(axis)<.5

# Correct roll-axis registration is checked against the original module builder,
# including the part-specific pose matrices at an off-grid angle.
A=M.ARM_ROT['F']; PIVOT=(static['F',114].pos*.4)
for k,n,note,mesh in moving:
 p=static[k]; q=test[k];R=roll(17.31)
 assert np.allclose(C.world(q),mesh@R.T,rtol=0,atol=3e-10),k
 assert np.allclose(q.rot,R@p.rot,rtol=0,atol=3e-10)
assert tuple(axis.astype(int))==(0,0,-1)
assert len(moving)==73 and len(st)==920
assert sum(k[0]!='F'for k,*_ in st)==826
assert sum(k[0]=='KEY'for k,*_ in st)==2

assets=base/'stock-technic/turntable/correction/ldraw'
oem_external={
 '50951.dat':'8f97782a8af019882df7c439b4d6bcd703b9f1157a37e65929efc89811adf05d',
 '4-4ring7.dat':'5599c51cfd4e26ca17174bec38de75403cee7d66387d6585aa05f6aebffca40f',
 't01o0556.dat':'c783993d34a4658f4a4fdee94cff3e04e92c36403209841953017f61395420e2',
}
oem_builtin={'4-4con6.dat','4-4edge.dat','4-4cyli.dat','4-4ring8.dat'}
used=set()
@cache
def oem(n):
  name=Path(n).name.lower()
  if name in oem_external:
    f=assets/name
    assert sha256(f.read_bytes()).hexdigest()==oem_external[name],name
    lines=f.read_text(encoding='utf-8-sig').splitlines()
    used.add(name)
  else:
    k=C.resolve(n)
    assert k in oem_builtin,k
    lines=C.files[k]
    used.add(k)
  o=[]
  for row in lines:
   s=row.split()
   if not s:continue
   if s[0]=='1':
     v=np.asarray(s[2:14],float);o.extend(oem(s[14])@v[3:].reshape(3,3).T+v[:3])
   elif s[0]=='3':o.append(np.array(s[2:11],float).reshape(3,3))
   elif s[0]=='4':
     z=np.array(s[2:14],float).reshape(4,3);o.extend([z[[0,1,2]],z[[0,2,3]]])
  return np.asarray(o).reshape(-1,3,3)
OM=oem('50951.dat')
assert used==set(oem_external)|oem_builtin
def with_stock_tire(rows):
 out=[]
 for k,n,note,t in rows:
  if n=='50945_nominal.dat':
   p=static[k]; out.append((k,'50951.dat',note,(OM@p.rot.T+p.pos)*.4))
  else:out.append((k,n,note,t))
 return out
stock_move,stock_stationary=with_stock_tire(moving),with_stock_tire(st)
assert sum(row[1]=='50951.dat' for row in stock_move+stock_stationary)==8

def ident(k,n):
 return dict(group=k[0],original_index0_or_id=k[1],native=n)
def target(a,b):
 return a['moving']['group']=='F' and a['moving']['original_index0_or_id']==b[0] and a['fixed']['group']=='BASE' and a['fixed']['original_index0_or_id']==b[1]
def boxes_at(a,b,H,S):
 theta=(a+b)*.5
 M0=roll(theta)
 data=[]
 staticL=np.array([box(t)[0]for _,_,_,t in S])
 staticH=np.array([box(t)[1]for _,_,_,t in S])
 grouping=sorted(set(k[0] for k,_,_,_ in S)-{'F'})
 groups={c:[]for c in grouping}; ext=[]; hard=[]; own=set()
 all_index=np.array([j for j,(k,_,_,_) in enumerate(S) if k[0]!='F'])
 hard_index=np.array([j for j,(k,n,_,_) in enumerate(S) if k[0]!='F'and n not in ('50945_nominal.dat','50951.dat')])
 bygroup={k:np.array([j for j,(k2,n,_,_) in enumerate(S)if k2[0]==k])for k in grouping}
 for k,n,nt,t in H:
   l,h=box(t@M0.T); radius=float(np.linalg.norm(t[...,xy],axis=-1).max())
   md=2*radius*math.sin(math.radians((b-a)/4.0))
   D=md*xy
   g=np.maximum(staticL-h-D,l-D-staticH)
   # Proved gap for entire underlying continuous interval, not sample clearance.
   d=np.linalg.norm(np.maximum(g,0),axis=1)
   def row(j):
    s,np_,_,_=S[j]
    return dict(lower_bound_mm=float(d[j]),moving=ident(k,n),fixed=ident(s,np_),
                xyz_axis_gap_mm=g[j].tolist(),interval_angle_deg=[a,b],angular_mid_to_end_bound_mm=md)
   ji=all_index[np.argmin(d[all_index])]; ext.append(row(ji))
   if n not in ('50945_nominal.dat','50951.dat'):
    jh=hard_index[np.argmin(d[hard_index])]; hard.append(row(jh))
   for G in grouping:
    I=bygroup[G];J=I[np.argmin(d[I])];groups[G].append(row(J))
   for j,z in enumerate(d):
    if z<=1e-9 and S[j][0][0]=='F':
     x,np_,_,_=S[j]
     own.add((k[1],n,x[1],np_))
 return dict(interval_angle_deg=[a,b],external=sm(ext),hard_hard_non_tire=sm(hard),
          external_by_group={k:sm(v) for k,v in groups.items()}),own

def sm(L):
 return min(L,key=lambda r:(r['lower_bound_mm'],r['moving']['original_index0_or_id'],r['fixed']['group'],str(r['fixed']['original_index0_or_id'])))
def batch(H,S):
 out=[];c=set()
 for a in range(0,65,5):
  row,o=boxes_at(a,a+5,H,S)
  out.append(row);c|=o
 return out,c
old,own= batch(moving,st)
native,own_native=batch(stock_move,stock_stationary)
assert own_native==own
def record_intervals(rows,x):
 w=sm([r[x]for r in rows]); z=w['lower_bound_mm']
 assert z>0
 return dict(lowest=w,ties=[r['interval_angle_deg'] for r in rows if abs(r[x]['lower_bound_mm']-z)<1e-9])
basehard=record_intervals(old,'hard_hard_non_tire')
assert target(basehard['lowest'],(143,254))
assert abs(basehard['lowest']['lower_bound_mm']-2.15287538855)<1e-8
assert abs(record_intervals(native,'hard_hard_non_tire')['lowest']['lower_bound_mm']-basehard['lowest']['lower_bound_mm'])<1e-8
def xy_weights(m,a):
 v=a[:,1,:]-a[:,0,:];w=a[:,2,:]-a[:,0,:];d=m-a[:,0,:]
 det=v[:,0]*w[:,1]-v[:,1]*w[:,0]
 good=np.abs(det)>1e-9
 u=np.divide(d[:,0]*w[:,1]-d[:,1]*w[:,0],det,out=np.zeros_like(det),where=good)
 vv=np.divide(v[:,0]*d[:,1]-v[:,1]*d[:,0],det,out=np.zeros_like(det),where=good)
 return np.where(good&(u>1e-8)&(vv>1e-8)&(1-u-vv>1e-8))[0]
def vertex_plane(H,S,mid,native_id,stationary_id):
 F=next(t for k,n,nt,t in H if k==('F',native_id))
 G=next(t for k,n,nt,t in S if k==('BASE',stationary_id))
 fl,fh=box(F);gl,gh=box(G)
 fmin=F.reshape(-1,3)[F.reshape(-1,3)[:,2]<=fl[2]+1e-10]
 ghh=G[(np.abs(G[:,:,2]-gh[2])<1e-9).all(1)]
 work=None
 for a in np.linspace(0,65,651):
  for q in fmin@roll(a).T:
    if len(MM:=xy_weights(q[:2],ghh[:,:,:2])):
     work=dict(roll_deg=float(a),rotated_moving_real_vertex_world_mm=q.tolist(),
         fixed_triangle_world_mm=ghh[MM[0]].tolist(),
         fixed_projection_world_mm=[*q[:2].tolist(),float(gh[2])],
         separation_mm=float(q[2]-gh[2]),axially_constant_for_this_part_pair_mm=float(fl[2]-gh[2]))
     break
  if work is not None:break
 assert work is not None
 assert abs(work['separation_mm']-work['axially_constant_for_this_part_pair_mm'])<1e-9
 if mid is not None:assert abs(mid-work['separation_mm'])<1e-9
 return work,F,G
closest_old=record_intervals(old,'external')
closest_stock=record_intervals(native,'external')
assert target(closest_old['lowest'],(144,254)) and target(closest_stock['lowest'],(144,254))
assert abs(closest_old['lowest']['lower_bound_mm']-.754439132212)<1e-8
assert abs(closest_stock['lowest']['lower_bound_mm']-.1547278371)<1e-7
p_old,f_old,base254=vertex_plane(moving,st,closest_old['lowest']['lower_bound_mm'],144,254)
p_stock,f_stock,_=vertex_plane(stock_move,stock_stationary,closest_stock['lowest']['lower_bound_mm'],144,254)
p_hard,f_hard,_=vertex_plane(moving,st,basehard['lowest']['lower_bound_mm'],143,254)
def pose_touch(part,rr,delta):
    a=part@roll(rr).T+[0.,0.,delta]
    return strict(a,base254)
q1=pose_touch(f_old,15.,-.76);q2=pose_touch(f_stock,11.25,-.25);q3=pose_touch(f_hard,15.,-2.20)
assert q1 is not None and q2 is not None
def sensitivity(f,check):
 max_tan=float(np.linalg.norm(f.reshape(-1,3)-PIVOT,axis=1).max())
 g=check['axially_constant_for_this_part_pair_mm']
 axial=[dict(absolute_relative_translation_Z_mm=u,residual_pair_separation_lower_bound_mm=g-u)
        for u in (0,.05,.10,.15,.16,.25,.50,.75,1.0)]
 tilt=[dict(relative_translation_norm_mm=u,F_relative_arbitrary_tilt_deg=d,
            loss_bound_mm=float(u+2*max_tan*math.sin(math.radians(d)/2.0)),
            residual_pair_separation_lower_bound_mm=float(g-u-2*max_tan*math.sin(math.radians(d)/2.0)))
       for u,d in ((0,.1),(.05,.05),(.1,.1),(.1,.25),(.25,.25),(.5,.5),(1,1))]
 return dict(max_OEM_mesh_radius_about_F_axis_anchor_mm=max_tan,axial= axial,translation_plus_arbitrary_tilt=tilt,
       official_or_installed_LEGO_tolerances_are_not_inferred=True,
       notes='for only this limiting pair and a rigid isolated relative displacement, bounded by L+2R sin(tilt/2). Pure F roll about the same world Z axis does not use Z margin. Other pairs under shifts, flex, jaw motion and force not approved.')
# Same-arm gear motion is not generated by the pose builder. These exact raw
# intersections only describe the CAD frozen tooth phase/ring interface.
own_note=[]
for f,s,a in [(114,27,0.),(114,33,0.),(162,62,.5),(162,86,.5),(105,23,62.5),(105,28,62.5)]:
 _,n,nt,p=next(x for x in moving if x[0]==('F',f))
 _,j,jt,o=next(x for x in st if x[0]==('F',s))
 w=strict(p@roll(a).T,o)
 own_note.append(dict(moving=ident(('F',f),n),fixed=ident(('F',s),j),
  roll_deg=a,strict_witness_mm=w,
  scope='old F same-arm frozen arrangement only; meshing, compliant drive or load not verified'))
assert own_note[0]['strict_witness_mm'] is not None
assert own_note[1]['strict_witness_mm'] is not None
report=dict(
 disposition='EXTERNAL NOMINAL CONTINUOUS SEPARATION; WHOLE-ASSEMBLY AND PHYSICAL RELEASE HOLD',
 baseline='9b1bc6115f4940d5227bad8dd282f9b5c32c9e27 plus separately pinned work lock report',
 outside_model='same F open as before, active F 65->0, high locked original tray & keys; R/L open65 and B open0 static; no cube calculation here',
 angular_method='At each 5-degree interval, all vertices lie in midpoint XY AABB expanded by 2r*sin(2.5deg/2); Z exactly fixed. Bounding-box distances are conservative Euclidean lower bounds for surfaces/solids at all times; actual native vertex projection gives matching upper bound on limiting pair in that variant.',
 F_axis_world=axis.tolist(),example_F_own_turntable_axis_center_world_mm=PIVOT.tolist(),
 counts=dict(rotating_F=len(moving),outside_still=sum(k[0]!='F'for k,*_ in st),F_own_stator=len(st)-826,
  unique_external_instance_pairs=len(moving)*826,interval_pair_bounds_per_variant=13*len(moving)*826,
  original_high_two_keys=2,real_mesh_variant_substituted_stock_tire_instances=8),
 historical_tire_proxy=dict(global_external=closest_old,tight_pair_exact_native_projection=p_old,
  hypothesized_axial_minus_point=dict(roll_deg=15.,translation_Z_mm=-.76,strict_intersection_world_mm=q1),
  sensitivity=sensitivity(f_old,p_old),intervals=old),
 same_pose_original_OEM_50951=dict(global_external=closest_stock,tight_pair_exact_native_projection=p_stock,
  hypothesized_axial_minus_point=dict(roll_deg=11.25,translation_Z_mm=-.25,strict_intersection_world_mm=q2),
  sensitivity=sensitivity(f_stock,p_stock),intervals=native,
  used_oem_ldraw_file_hashes=oem_external,base_mpd_reference_primitives=sorted(oem_builtin),
  original_non_modified_bbox_mm=[x.tolist()for x in box(OM*.4)],
  meaning='all eight original OEM model meshes placed at the same rotation/center as frozen proxy, not measured installed tire, not released fit or new cube clearance'),
 hard_non_tire_external=dict(global_external=basehard,tight_pair_exact_native_projection=p_hard,
  isolated_probe=dict(roll_deg=15.,translation_Z_mm=-2.20,strict_intersection_world_mm=q3)),
 F_own_pairs_not_excluded_or_certified=dict(count=len(own),pairs=sorted(own),raw_selected_snapshot_diagnostics=own_note,
  meaning='matching bores, ring-to-ring and actual synchronized 3648b phase require separate proof; old builder keeps gear pose fixed, raw CAD intersection is NOT automatic physical obstruction'),
 excludes_previous_true_cube_result='previous ideal 56mm cube check 2.313501 mm is not recomputed or transferred to stock-tire overlay, not machine clearance',
 physical_HOLD='actual signed linear/tilt offsets unknown; LEGO play, loose pins, flex, preload, true installed tire, shaft fit, drive phase and actual work locks/dual high keys not verified',
 external_assets_copied=False,hardware_commands=0,physical_layer_commits=0
)
print(json.dumps(report,indent=2,allow_nan=False))
