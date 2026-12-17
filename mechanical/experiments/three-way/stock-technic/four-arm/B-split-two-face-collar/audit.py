"""One split B transverse shaft collar cage: inserted blade, failed solid carrier mate."""
from pathlib import Path
from hashlib import sha256
import importlib.util,json,sys
import numpy as np
here=Path(__file__).resolve().parent
root=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else here.parents[5]
for l in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
 h,p=l.split('  ',1);assert sha256((root/p).read_bytes()).hexdigest()==h,p
assert {p.name for p in (root/'mechanical/parts').glob('*.dat')}=={'23948.dat','60483.dat','60483s01.dat','6538s01.dat'}
three=Path('mechanical/experiments/three-way')
spec=importlib.util.spec_from_file_location('old_high_tray',root/three/'four-arm/build.py')
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B);C=B.C
path=root/three/'stock-technic/turntable/correction/native_check.py'
ns={};exec(compile(path.read_text(),path.name,'exec'),ns)
strict=ns['crossing']
H=B.frame_parts()+B.pivot_parts()+[p for p in C.core_parts(0) if B.ROLE[p.note]!='lever']+B.lever(0)+B.index_parts()
assert len(H)==311
def with_bounds(p):
 t=C.world(p);return (p.note,p.name,t,t.min((0,1)),t.max((0,1)))
F=[with_bounds(p)for p in H]
def hit(g,bg):
 n,pa,t,lo,hi=g;hs=[]
 for j,k,q,a,b in bg:
  if np.any(lo>b+1e-8) or np.any(a>hi+1e-8):continue
  w=strict(t,q)
  if w is not None:hs.append(dict(other=j,part=k,true_strict_point_mm=np.asarray(w).tolist()))
 return hs
def xyarea(p):
 return .5*sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(p,list(p[1:])+[p[0]]))
def fclip(p,q):
 if xyarea(q)<0:q=q[::-1]
 p=list(p)
 for a,b in zip(q,list(q[1:])+[q[0]]):
  now=[];d=b-a
  for x,y in zip(p,p[1:]+p[:1]):
   v=d[0]*(x[1]-a[1])-d[1]*(x[0]-a[0]);w=d[0]*(y[1]-a[1])-d[1]*(y[0]-a[0])
   if v>=-1e-8:now.append(x)
   if (v < -1e-8 and w >1e-8) or (w < -1e-8 and v >1e-8):now.append(x+(y-x)*v/(v-w))
  p=now
  if not p:break
 return p
def pressure(g1,g2,y):
 def face(g):
  t=g[2]
  return t[(abs(t[:,:,1]-y)<1e-7).all(1)][:,:,[0,2]]
 aa,bb=map(face,(g1,g2))
 if not (len(aa) and len(bb)):
  return dict(area_mm2=0.,area_triangle_pairs=0,witness_mm=None)
 lo,hi=bb.min(1),bb.max(1)
 total=0.;count=0;point=None
 for a in aa:
  for b in bb[(a.min(0)<=hi+1e-8).all(1)&(lo<=a.max(0)+1e-8).all(1)]:
   c=fclip(a,b)
   if len(c)<3:continue
   v=abs(xyarea(c))
   if v<=1e-8:continue
   total+=v;count+=1
   if point is None:
    x,z=np.mean(c,axis=0).tolist();point=[x,y,z]
 return dict(area_mm2=total,area_triangle_pairs=count,witness_mm=point)
def gap(lo,hi,other):
 return float(np.linalg.norm(np.maximum(np.maximum(other[3]-hi,lo-other[4]),0.)))
assert len(sys.argv) in (2,3),'usage: audit.py /explicit/legal/24316.dat [frozen-repo-root]'
asset=Path(sys.argv[1]).resolve()
assert sha256(asset.read_bytes()).hexdigest()=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
assert '24316.dat' not in C.files
C.files['24316.dat']=asset.read_text().splitlines()
M=B.M;I=np.eye(3)
def body(n,part,p,r=I):
 return with_bounds(B.native(part+'.dat',p,r,n))
up=three/'stock-technic/four-arm/fixed-B-cheek-stop/report.json'
frozen=json.loads((root/up).read_text())
ref=[with_bounds(B.native(r['part'],r['xyz'],r['rotation'],r['id']))for r in frozen['new']]
assert len(ref)==14
# Frozen outside-latch configuration: no reinstatement of folding wing's original second pin.
fix=[p for p in ref if p[0]!='rail-24-80']
Z=M.orient('+z','+y','-x')
Q=M.rot_z(np.pi)@Z
cases=[('stator','64179',[-60.,0.,-96.],M.orient('+z','+x','+y'))]
for y in (-8.,8.):
 cases.extend([(f'return-axis{y:g}','23948',[-76.,y,-80.],I),(f'spacer{y:g}','3713',[-48.,y,-80.],M.orient('+y','+z','+x')),
               (f'short-spacer{y:g}','32123a',[-54.,y,-80.],M.orient('+y','+z','+x'))])
cases.extend([
 ('near32526','32526',[-88.,-16.,-80.],M.orient('+z','+x')),
 ('far32526','32526',[-96.,-16.,-80.],M.orient('-z','-x')),
 ('near2780','2780',[-84.,16.,-72.],I),
 ('far6558','6558',[-88.,16.,-88.],I),
 ('near6536','6536',[-80.,24.,-72.],Q),
 ('far6536','6536',[-80.,24.,-88.],Q)])
old=[body(*a)for a in cases]+fix
far=next(q for q in old if q[0]=='far6536')
near=next(q for q in old if q[0]=='near6536')
SH=M.orient('-z','+y','+x')
shaft=body('seated-transverse-24316','24316',[-80.,24.,-80.8],SH)
def obs(opening,angle):
 n={};a=[]
 for p in C.state_parts({arm:(opening if arm=='B' else M.OPEN_S,angle if arm=='B' else 50.)for arm in M.ARMS},True):
  i=n.get(p.arm,0);n[p.arm]=i+1;w=with_bounds(p)
  a.append(((p.arm+str(i),*w[1:]),p.arm=='B' and p.head))
 assert len(a)+len(F)==979
 return a
L=M.orient('+y','-z','-x')
A=M.orient('+y','+x','-z')
AZ=M.orient('+z','+y','-x')
blade=body('split-blade-32056','32056',[-80.,8.,-96.],L)
carrier=body('split-carrier-39793','39793',[-88.,16.,-96.],A)
xpin=body('candidate-root-pin-2780','2780',[-92.,16.,-96.],I)
zpin=body('candidate-blade-pin-2780','2780',[-88.,8.,-96.],AZ)
old_root=next(p for p in old if p[0]=='far32526')
old_shroud=body('previous-one-piece-32526','32526',[-80.,8.,-64.],M.orient('+y','+x','-z'))
assert hit(old_shroud,[shaft]) and not hit(blade,[shaft])
def polygon_clip(t,i,k,keep_low=True):
 ans=[]
 for p,n in zip(t,list(t[1:])+[t[0]]):
  a=p[i]-k;b=n[i]-k
  if not keep_low:a,b=-a,-b
  if a<=0:ans.append(p)
  if a*b<0:ans.append(p+(n-p)*a/(a-b))
 return ans
def strip(t,i,k,l):
 a=[]
 for u in t:
  p=polygon_clip(u,i,k,False)
  if p:a.extend(polygon_clip(p,i,l))
 return np.asarray(a)
# Intersect swept slab of the blade with old root's X bounds and root with
# blade's invariant Z bounds. Outside these strips the solid boxes cannot meet.
blade_strip=strip(blade[2],0,old_root[3][0],old_root[4][0])
original_strip=strip(old_root[2],2,blade[3][2],blade[4][2])
bladeY=blade_strip[:,1].max();oldY=original_strip[:,1].min()
assert np.isclose(bladeY,11.6) and np.isclose(oldY,12.4)
assert abs(oldY-bladeY-.8)<1e-8
def orient_z(k):
 return (k[0],k[1],k[2][:,:,[0,2,1]],k[3][[0,2,1]],k[4][[0,2,1]])
def bearing(a,b,z):
 r=pressure(orient_z(a),orient_z(b),z)
 x,z,y=r['witness_mm'];r['witness_mm']=[x,y,z]
 return r
def moved_holder(d):
 return body('shaft shifted for face test','24316',[-80.,24.,-80.8-d],SH)
inner= bearing(shaft,far,-92.)
outer= bearing(moved_holder(1.2),blade,-94.)
assert abs(inner['area_mm2']-18.4192560687368)<1e-8
assert abs(outer['area_mm2']-17.13925604283577)<1e-8
assert not hit(moved_holder(1.2),[blade])
inner_hit=hit(moved_holder(-.05),[far]);outer_hit=hit(moved_holder(1.25),[blade])
assert inner_hit and outer_hit
radius=float(np.linalg.norm(shaft[2].reshape(-1,3)[:,:2]-[-80.,24.],axis=1).max())
assert 3.2000<radius<3.2002
blade_motion=[]
lo=blade[3]-[0.,32.,0.];hi=blade[4]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old
 assert not hit(blade,bg+[shaft])
 a=[b[0]for b in bg+[shaft] if gap(lo,hi,b)<1e-8]
 assert a==['far32526']
 blade_motion.append(dict(opening_native_LDU=o,from_mm=[-80.,-24.,-96.],to_mm=[-80.,8.,-96.],
                          swept_aabb_mm=[lo.tolist(),hi.tolist()],only_broad_candidate=a,
                          native_clipped_minimum_separation_Y_mm=oldY-bladeY))
bg=F+[p[0]for p in obs(M.OPEN_S,0.)]+old
failed=hit(blade,[carrier]);assert len(failed)==1
x,y,z=failed[0]['true_strict_point_mm']
rad_to_fastener=float(np.hypot(x+88.,y-8.))
assert rad_to_fastener>4.
adapter_old=hit(carrier,bg+[shaft]);assert {(p['other'],p['part'])for p in adapter_old}=={('far6558','6558.dat')}
joint_x=hit(xpin,bg+[blade,carrier,shaft]);joint_z=hit(zpin,bg+[blade,carrier,shaft])
assert {p['other']for p in joint_x}=={'far32526','split-carrier-39793'}
assert {p['other']for p in joint_z}=={'split-blade-32056','split-carrier-39793'}
sign=[]
for angle,shoe in ((-.1,'shoe--24'),(.1,'shoe-24')):
 for o in (0.,M.OPEN_S):
  r=[p for p,m in obs(o,angle)if m]
  w=hit(next(p for p in ref if p[0]==shoe),r)
  assert len(w)==1 and w[0]['other']=='B100' and not hit(blade,r)
  sign.append(dict(old_B_opening_native_LDU=o,old_B_angle_deg=angle,old_stopping_shoe=shoe,old_hard_hit=w,loose_blade_hits_old_B=[]))
out=dict(status='HOLD: THE SAME MOLDED COLLAR HAS TWO REAL OPPOSING FACES AND THE NEW LOOSE BLADE ENTERS; THE ROOTED SPLIT CAGE CANNOT ASSEMBLE',
 source_scope='Original existing transverse 24316 far orientation, B0 and R/L/F +50, original high tray/keys and both working shoes. No original component moved to force a fit.',
 existing_collar=dict(local_Z_faces_mm=[-92.8,-92.],radial_max_mm=radius,existing_inner_reaction_patch_Z_minus92=inner,
   plus_Z_0p05_original_far_stop_strict=inner_hit),
 genuine_new_loose_axial_blade=dict(XYZ_mm=[-80.,8.,-96.],part='32056.dat',model_rotation=L.tolist(),
   opposite_axial_Z_plane_mm=-94.,initial_shoulder_clearance_mm=1.2,
   outer_reaction_patch_at_1p2_withdraw_mm=outer,strict_hit_at_1p25=outer_hit,
   conditional_sleeve_axial_overlaps_at_1p2_mm=[8.,5.8],
   conservative_near_sleeve_overlap_using_1p25_witness_mm=5.75,
   side_in_paths_with_original_shaft=blade_motion,old_32526_original_static_conflict_retained=hit(old_shroud,[shaft])),
 carrier_and_fastening=dict(carrier_part='39793.dat',carrier_XYZ_mm=[-88.,16.,-96.],rotation=A.tolist(),
   new_root_X_2780_XYZ_mm=[-92.,16.,-96.],new_leaf_Z_2780_XYZ_mm=[-88.,8.,-96.],
   pin_mate_geometry_X=joint_x,pin_mate_geometry_Z=joint_z,
   stored_old_far6558_intersections_not_needed_for_refusal=adapter_old,
   solid_body_to_body_strict_conflict=failed,conflict_radial_distance_from_Z_leaf_pin_mm=rad_to_fastener,
   no_fastener_load_or_positive_capture_credited=True),
 B_original_working_shoes_preserved=sign,
 decision='The proposed two-piece cage is a terminal-pose hard contradiction at a structural interface, regardless of insertion order. The direct −Y access and outer bearing face apply to the unattached blade only. No material load or real jaw-motion clearance claimed.')
print(json.dumps(out,indent=2,allow_nan=False))
