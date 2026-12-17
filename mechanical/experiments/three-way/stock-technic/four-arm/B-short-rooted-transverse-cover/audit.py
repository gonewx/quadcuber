"""One near B lock cross-axle short rooted cover: impossible assembly."""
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
R=M.orient('+y','+x','-z')
cover=body('short-cover-32526','32526',[-80.,8.,-64.],R)
def obs(opening,angle):
 n={};a=[]
 for p in C.state_parts({arm:(opening if arm=='B' else M.OPEN_S,angle if arm=='B' else 50.)for arm in M.ARMS},True):
  i=n.get(p.arm,0);n[p.arm]=i+1;w=with_bounds(p)
  a.append(((p.arm+str(i),*w[1:]),p.arm=='B' and p.head))
 assert len(a)+len(F)==979
 return a
H=[q[0]for q in obs(M.OPEN_S,0.)]
bg=F+H+old
assert not hit(cover,bg)
seated_negative=hit(cover,bg+[shaft])
assert len(seated_negative)==1 and seated_negative[0]['other']==shaft[0]
assert max(abs(x-y) for x,y in zip(seated_negative[0]['true_strict_point_mm'],[-77.1458,25.3777,-92.674]))<2e-4
gates=[]
for y,z in ((8.,-80.),(16.,-96.)):
 axle=body('root-gauge','3705',[-88.,y,z])
 raw=hit(axle,bg+[cover,shaft])
 assert not raw
 gates.append(dict(old_far_32526_center_XYZ_mm=[-96.,y,z],cover_32526_center_XYZ_mm=[-80.,y,z],
                   common_3705_probe_X_interval_mm=[axle[3][0],axle[4][0]],native_seat_strict_hits=raw,
                   old_remote_end_caught_or_root_load_measured=False))
def orient_z(k):
 return (k[0],k[1],k[2][:,:,[0,2,1]],k[3][[0,2,1]],k[4][[0,2,1]])
seat=pressure(orient_z(shaft),orient_z(far),-92.)
if seat['witness_mm']:
 x,z,y=seat['witness_mm'];seat['witness_mm']=[x,y,z]
assert seat['area_mm2']>0.
p=body('plus_Z_0p05_24316','24316',[-80.,24.,-80.75],SH)
over=hit(p,[far,near,cover]);assert {x['other']for x in over}=={far[0],near[0],cover[0]}
clear=[]
for d in np.linspace(0.,24.,97):
 t=body('cover-fed-from-negative-Z','32526',[-80.,8.,-88.+float(d)],R)
 h=hit(t,bg+[shaft])
 if h:break
 clear.append(float(d))
assert d==2.25 and clear[-1]==2. and h[0]['other']=='return-axis8'
signs=[]
for o in (0.,M.OPEN_S):
 for a in (-.1,0.,.1):
  rotary=[p for p,hflag in obs(o,a) if hflag]
  by_side={row:hit(next(q for q in ref if q[0]==row),rotary)for row in ('shoe--24','shoe-24')}
  assert [k for k,v in by_side.items()if v]==(['shoe--24']if a<0 else ['shoe-24']if a>0 else [])
  signs.append(dict(B_jaw_opening_native_LDU=o,B_requested_static_displacement_degrees=a,original_true_shoes_vs_old_rotating_B=by_side))
def ray(tri,p,v):
 a=tri[:,0];u=tri[:,1]-a;w=tri[:,2]-a
 hv=np.cross(v,w);den=(u*hv).sum(1);m=abs(den)>1e-10
 a0=p-a;g0=np.cross(a0,u)
 b=np.divide((a0*hv).sum(1),den,out=np.zeros_like(den),where=m)
 c=np.divide((v*g0).sum(1),den,out=np.zeros_like(den),where=m)
 t=np.divide((w*g0).sum(1),den,out=np.zeros_like(den),where=m)
 v=t[m&(b>=-1e-10)&(c>=-1e-10)&(b+c<=1.+1e-10)&(t>1e-9)]
 return float(min(v))if len(v)else None
def read_face(start,normal):
 p=np.array(start);v=np.array(normal);axis=int(np.flatnonzero(v)[0]);others=[a for a in range(3)if a!=axis]
 hits=[]
 for o in bg+[shaft]:
  if any(not (o[3][i]-1e-9<=p[i]<=o[4][i]+1e-9)for i in others):continue
  d=ray(o[2],p,v)
  if d is not None:hits.append((d,o[0],o[1],(p+d*v).round(7).tolist()))
 return min(hits)
reads=[read_face([-80.,24.,-140.],[0.,0.,1.]),read_face([-80.,24.,-38.],[0.,0.,-1.])]
assert all(r[1]==shaft[0]for r in reads) and [a[3][2]for a in reads]==[-92.8,-69.]
out=dict(status='HOLD: BOTH ORIGINAL B0 HARD STOP SIGNS REMAIN; THE ONE TWO-ROOT STOCK CAP CANNOT FIT WITH THE SEATED TRANSVERSE AXLE',
 scope='One +50 R/L/F reference unit, original high tray and keys left in place. No load, real visibility/hand path, actuator, or remote work. Same existing transverse shaft orientation and length; no new bottom frame.',
 frozen_work_report=str(up),fixture_parts=979,frozen_work_candidates=14,
 native_asset_hash_24316=sha256(asset.read_bytes()).hexdigest(),
 seat=dict(transverse_24316_outer_Z_interval_mm=[shaft[3][2],shaft[4][2]],positive_stop_plane_mm=-92.,
   near6536_Z_port_outer_plane_mm=near[4][2],tip_recess_mm=near[4][2]-shaft[4][2],
   proved_true_zero_gap_flange_area_at_Z_minus92_mm2=seat['area_mm2'],flange_area_point_XYZ_mm=seat['witness_mm'],
   plus_Z_0p05_existing_far_support_hit=[x for x in over if x['other']==far[0]],
   separate_two_seat_key_overlap_nominal_mm=[8.,7.],minimum_conditional_near_engagement_mm=2.,
   needed_negative_stop_before_Z_mm=-97.8),
 nominal_shaft_face_rays=dict(start_xyz=[[-80.,24.,-140.],[-80.,24.,-38.]],normal_xyz=[[0,0,1],[0,0,-1]],first_surface_hits=reads,
   caveat='Visible axis point is not a rigid stop, reachable tool width, or camera. +Z-side visible shaft end is recessed and not a shoulder.'),
 proposed_cover=dict(origin_mm=[-80.,8.,-64.],rotation=R.tolist(),true_two_root_probe=gates,
    alone_without_shaft_strict_hit=False,final_with_seated_shaft=seated_negative,
    real_side_insert_start_mm=[-80.,8.,-88.],step_mm=.25,last_sample_without_strict_touch_mm=clear[-1],first_hit_at_move_mm=float(d),
    first_hit=h,retreat_or_different_approach_cannot_fix_interfering_end_pose=True),
 original_b0_bare_sign_tests=signs,
 decision='The actual positive stop and original two shoe signs are independent observations. This cap cannot reach its correct seat while preserving the transverse shaft and fixed return. The small keyed-root gauges do not supply their own axial keepers; no prototype/operating release.')
print(json.dumps(out,indent=2,allow_nan=False))
