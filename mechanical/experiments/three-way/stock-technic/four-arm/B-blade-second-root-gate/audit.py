"""B outward keeper second-hole root: true small pressure block, no positive fixed return."""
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
def orient_z(k):
 return (k[0],k[1],k[2][:,:,[0,2,1]],k[3][[0,2,1]],k[4][[0,2,1]])
def bearing(a,b,z):
 r=pressure(orient_z(a),orient_z(b),z)
 x,z,y=r['witness_mm'];r['witness_mm']=[x,y,z]
 return r
L=M.orient('+y','-z','-x')
RA=M.orient('+z','+y','-x');RB=M.orient('+z','-y','+x')
blade=body('original-positive-evidence-32056','32056',[-80.,8.,-96.],L)
old_root=next(p for p in old if p[0]=='far32526')
receiver=body('outside-6536-ports-toward-plus-Y','6536',[-96.,8.,-102.],RA)
receiver_free=body('outside-6536-ports-toward-minus-Y','6536',[-96.,8.,-102.],RB)
align=body('same-6536-moved-to-real-X-bore','6536',[-96.,8.,-96.],RA)
# This is the other OEM 32056 endpoint, not the earlier intermediate X-88 mount.
assert np.allclose(np.array([-80.,8.,-96.])+L@np.array([0.,0.,16.]),[-96.,8.,-96.])
def slit(t,o):
 a=[]
 for x in t:
  p=list(x)
  for k,lo,hi in o:
   if p:p=polygon_clip(p,k,lo,False)
   if p:p=polygon_clip(p,k,hi)
  a.extend(p)
 return np.asarray(a)
local=slit(old_root[2],[(0,-98.4,-93.6),(1,5.6,10.4)])
assert np.isclose(local[:,2].min(),-83.6)
def ray_cross(t,p,v):
 a=t[:,0];u=t[:,1]-a;w=t[:,2]-a
 f=np.cross(v,w);det=(u*f).sum(1);q=p-a;g=np.cross(q,u);m=abs(det)>1e-10
 b=np.divide((q*f).sum(1),det,out=np.zeros_like(det),where=m)
 c=np.divide((v*g).sum(1),det,out=np.zeros_like(det),where=m)
 d=np.divide((w*g).sum(1),det,out=np.zeros_like(det),where=m)
 return np.unique(np.round(d[m&(b>=-1e-10)&(c>=-1e-10)&(b+c<=1.+1e-10)&(d>1e-9)],8)).tolist()
def first_faces(bg,p,v):
 p=np.array(p);v=np.array(v);ax=int(np.flatnonzero(v)[0]);ans=[]
 for q in bg:
  if any(not q[3][i]-1e-9<=p[i]<=q[4][i]+1e-9 for i in range(3)if i!=ax):continue
  h=ray_cross(q[2],p,v)
  if h:ans.append(dict(other=q[0],part=q[1],distance_mm=h[0],point_mm=(p+h[0]*v).round(8).tolist()))
 return sorted(ans,key=lambda q:q['distance_mm'])
pos_press=bearing(receiver,blade,-98.)
neg_press=bearing(receiver_free,blade,-98.)
assert abs(pos_press['area_mm2']-24.82718427210258)<1e-8 and abs(neg_press['area_mm2']-pos_press['area_mm2'])<1e-8
assert receiver[4][2]==receiver_free[4][2]==blade[3][2]==-98.
# The incoming thin plate is always separated from the one old broad candidate.
blade_x_side=strip(blade[2],0,old_root[3][0],old_root[4][0])
old_z_side=strip(old_root[2],2,blade[3][2],blade[4][2])
assert np.isclose(old_z_side[:,1].min()-blade_x_side[:,1].max(),.8)
axes=[]
for o in (0.,M.OPEN_S):
 bg=F+[p[0]for p in obs(o,0.)]+old+[shaft]
 rhs=first_faces(bg,[-96.,8.,-130.],[0.,0.,1.])
 lhs=first_faces(bg,[-96.,8.,-68.],[0.,0.,-1.])
 assert rhs[0]['other']==old_root[0] and rhs[0]['point_mm']==[-96.,8.,-83.6]
 assert lhs[0]['other']==old_root[0] and lhs[0]['point_mm']==[-96.,8.,-76.4]
 assert rhs[1]['other']=='return-axis8' and rhs[1]['point_mm'][2]==-82.4
 bare=[]
 for z in (-91.6,-91.55):
  a=body('plain axial feeler 32062','32062',[-96.,8.,z],RA)
  bare.append(dict(Z_center_mm=z,strict=hit(a,bg+[blade])))
 assert not bare[0]['strict'] and bare[1]['strict'][0]['other']==old_root[0]
 if o==M.OPEN_S:bgopen=bg
 bare_rev=first_faces(bg,[-112.,0.,-102.],[1.,0.,0.])
 assert not [p for p in bare_rev if p['distance_mm']<=32.]

 near_hit=hit(receiver,bg+[blade])
 free_hit=hit(receiver_free,bg+[blade])
 at_hole=hit(align,bg+[blade])
 assert len(near_hit)==1 and near_hit[0]['other']==old_root[0] and not free_hit
 assert {p['other']for p in at_hole}=={old_root[0],blade[0]}
 # A real old X-axis registration probe fits the previously identified near hole;
 # unlike the 6536 secondary socket when held coaxial to the 32056 blade.
 x_probe=body('original-X-root gauge 3705','3705',[-88.,16.,-96.],I)
 assert not hit(x_probe,bg)
 bmin,bmax=blade[3]-[0.,32.,0.],blade[4]
 assert [p[0]for p in bg if gap(bmin,bmax,p)<1e-8]==[old_root[0]]
 axes.append(dict(B_opening_native_LDU=o,negative_Z_origin_first_two_original_hard_faces=rhs[:2],
   positive_Z_origin_first_original_hard_face=lhs[0],axial_probes=bare,
   unused_y0_side_X_axis_no_body_along_32mm=True,
   plus_Y_clock_desired_location_conflict=near_hit,minus_Y_clock_floating_contact_only=free_hit,
   forced_to_old_real_axis_plus6_Z_conflicts=at_hole))
escape=[]
for d,label in (([0.,1.,0.],'+Y'),([0.,0.,1.],'+Z')):
 plan=np.array(d);clear=[]
 for s in np.arange(0.,32.25,.25):
  target=body('loose blade egress','32056',np.array([-80.,8.,-96.])+s*plan,L)
  h=hit(target,bgopen)
  if h:break
  clear.append(float(s))
 assert h and ((label=='+Y' and s==1.) or (label=='+Z' and s==1.25))
 escape.append(dict(direction=label,last_no_strict_sample_mm=clear[-1],first_strict_sample_mm=float(s),actual_hits=h))
out=dict(status='HOLD: THE BLADE SECOND END HAS AN AXIAL ACCESS POCKET AND A WIDE BACKING PATCH; NO COAXIAL OLD ROOT IS AVAILABLE TO FIX THE SHORT BLOCK',
 scope='Same high-tray B0 candidate and R/L/F +50. B closed/open snapshots. No new brace, original axis, blade pose and all old fixed roots remain unchanged.',
 selected_32056_true_other_endpoint_Z_axis_XY_mm=[-96.,8.],
 tested_other_mount_ignored_XY_mm=[-88.,8.],
 Z_axial_pocket_on_work_side=dict(blade_inside_face_Z_mm=-94.,actual_first_old_wall_center_ray_Z_mm=-83.6,
  material_XY_strip_first_Z_mm=float(local[:,2].min()),gap_to_wall_mm=10.4,
  old_part_short_after_wall='return-axis8 23948 crossing X at Z-82.4 exterior profile, not a coaxial Z root'),
 real_original_32526_nearest_X_mount_YZ_mm=[16.,-96.],
 fixed_outer_face_Z_mm=-98.,in_front_of_far_shaft_preserved=True,
 proposed_coaxial_short_6536=dict(center_XYZ_mm=[-96.,8.,-102.],wider_backing_patch_pos_clock=pos_press,
   wider_backing_patch_neg_clock=neg_press,nearest_new_X_root_pos_clock_YZ_mm=[16.,-102.],
   nearest_new_X_root_neg_clock_YZ_mm=[0.,-102.],
   original_nearest_X_mount_offset_with_pos_clock_mm=6.,
   note='Positive clock binds far32526 at the required bearing plane. Negative clock has the same nominal pressure plane but is floating; its X mounting path has no old receiving solid. Translating the positive clock +6mm registers the existing X bore only by entering the blade and old root.'),
 native_open_closed_axes=axes,
 existing_loose_blade_release=dict(outward_negative_Y_continuous_mm=32.,conservative_separation_mm=.8,
  opposite_and_axial_direction_witnesses_sampled=escape),
 interpretation='One pressure patch without a rooted adapter cannot provide any certified load return. Off-center force from the original shaft would further need independently proven moment restraint. No current condition, no hard axially captive root or end-to-end assembly path.')
print(json.dumps(out,indent=2,allow_nan=False))
