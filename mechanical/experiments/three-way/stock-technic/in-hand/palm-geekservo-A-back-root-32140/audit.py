#!/usr/bin/env python3
"""Single rotary gear A alternative: back-side tape-free shaft-shear root, no W24."""
import functools,hashlib,json,math,pathlib,runpy,sys,zipfile
import numpy as np
p=pathlib.Path(sys.argv[1]);b='mechanical/experiments/three-way/stock-technic/'
lib=b+'four-arm/axial/ldraw/'
files={'generated/mechanical/models/FB0-held.mpd':'ab3e86fbcc83fba6a4389795fb5d851b249f7ffec6d83e22e119ba564451e81e',
 b+'turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 b+'turntable/correction/build_geekservo_drive_coupon.py':'0aa9b9fca395ee98dd5fd4bee609eba01029d4b1c96b32e71ebf9e776ce02782',
 b+'turntable/correction/build_geekservo_slot_study.py':'c76863100e1f6f8853ca824ae958d7eec10a2b46e89d107611e2a95009f97833',
 lib+'64781.zip':'26dd0f05a5b9a4336833ec6796740137a5e3095da12435e9722889c7abec0ff7',
 lib+'55013.zip':'b159c91089abaaee23b603f8593d5dbc7e1ee56f4a656a739352b5f87d36a13f',
 lib+'94925.zip':'6ef499040006252e8bfdf2359143be3d9a44d7d2d0e833803abb2eecef544e70'}
for f,h in files.items():assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h,f
N=runpy.run_path(str(p/list(files)[1]))
doc=(p/list(files)[2]).read_text()
assert "'shaft_Cross_nominal_male_length_mm':5.6" in doc
slot=(p/(b+'turntable/correction/build_geekservo_slot_study.py')).read_text()
assert "rail=put(f'GEK-support-fore-aft-{si}',32316,(x(40),72,-92),d.I)" in slot
assert "for y,z,target in ((60,-100,fore),(64,-84,f))" in slot
assert "c=np.array([0,48,-92])" in slot
nm=lambda s:s.strip().replace('\\','/').lower()
tab={};k=None
for l in (p/next(iter(files))).read_text().splitlines():
 if l.startswith('0 FILE '):k=nm(l[7:]);tab[k]=[]
 elif l.startswith('0 NOFILE'):k=None
 elif k:tab[k].append(l)
raw={'base':tab}
for id in ('64781','94925','55013'):
 with zipfile.ZipFile(p/(lib+id+'.zip')) as z:
  t={}
  for f in z.namelist():
   if f.endswith('.dat'):
    s=nm(f).split('/',1)[1]
    t[s]=z.read(f).decode('latin1').splitlines()
  raw[id]=t
@functools.lru_cache(None)
def mesh(name,db):
 out=[]
 for l in raw[db][name]:
  a=l.split()
  if not a:continue
  if a[0]=='1':
   V=np.array(a[5:14],float).reshape(3,3)
   out.extend(mesh(nm(' '.join(a[14:])),db)@V.T+np.array(a[2:5],float))
  elif a[0] in ('3','4'):
   v=np.array(a[2:],float).reshape(-1,3)
   out.append(v[[0,1,2]])
   if a[0]=='4':out.append(v[[0,2,3]])
 return np.array(out).reshape(-1,3,3)
def part(k,src='base'):return mesh(k+'.dat',src)*[.4,-.4,-.4]
C=part('3648b')
K=part('64781','64781')
D=part('94925','94925')
assert raw['94925']['94925.dat'][0]=='0 Technic Gear 16 Tooth Reinforced'
assert len(C)>900 and len(K)>1000
E=np.eye(3)
pts=lambda a:np.asarray(a).round(8).tolist()
def bb(a):return np.array(N['bounds'](a))
def cross(a,b):return N['crossing'](a,b) if N['gap'](a,b)<=1.e-9 else None
def RAngle(a):
 t=math.radians(a);c,s=math.cos(t),math.sin(t)
 return np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
vc=16.
# Same fixed plane/clocks as the preceding freeze. No new axes/actuators.
# Face at W0 is a drawing/gauge datum, never an instantiated servo case.
S=part('44294')@np.array([E[2],E[1],-E[0]])
H=part('43857')@np.array([E[0],-E[2],E[1]])
Bbear={'B_43857_rear':H+[0,20,-4],'B_43857_front':H+[0,20,36]}
# Existing 5L source supports stay: their remaining W0 and W16 are real holes.
# Two consecutive round points of the *same* 32140, longitudinal W,
# close the reaction without passing through the old W24/rack plane.
br=part('40490')@np.array([E[2],E[1],-E[0]])+[0.,-4.,16.]
leg={};r5={};pin={};ax={};old={}
oldshaft=part('32073')@np.array([E[1],-E[0],E[2]])
rawstop=part('55013','55013')@np.array([E[1],-E[0],E[2]])
rawpin=part('2780')@np.array([E[1],-E[0],E[2]])
for s in (-1.,1.):
 a=int(s)
 leg[a]=part('32140')@np.array([-s*E[0],s*E[1],-E[2]])+[s*40,-12.,-8.]
 r5[a]=part('32316')+[s*40,24.,0.]
 # V-axis bolt/pin in shear for the gear's +W load. One root axle
 # cannot hold a 32140; both root holes are checked and occupied.
 pin[a]=rawpin+[s*32,-8.,16.]
 for w in (0,16):ax[a,w]=rawstop+[s*40,-3.2,w]
 # Existing rear frame still occupies its two old cross-port stations.
 for w,vin in ((-8.,12.),(8.,16.)):
  old[a,w]=oldshaft+[s*40,(24.+vin)/2,w]
assert np.allclose(bb(br)[:,2],[12.4,19.6])
assert all(np.allclose(bb(v)[:,2],[-11.6,19.6]) for v in leg.values())
assert np.allclose(bb(K+[0,1.6,24])[:,2],[20.,28.])
assert np.allclose(bb(C+[0,16,24])[:,2],[20.15,27.85])
S16={f'fixed_32140_{s:+}':g for s,g in leg.items()}|{'40490_cap':br}
S16|={f'root_55013_{s:+}_{w}':g for (s,w),g in ax.items()}
S16|={f'cap_2780_{s:+}':v for s,v in pin.items()}
S16|={f'known_cage_32316_{s:+}':v for s,v in r5.items()}
S16|={f'old_retained_32073_{s:+}_{int(w)}':v for (s,w),v in old.items()}
oldbar=part('40490')@np.array([E[1],E[2],E[0]])
S16.update({f'old_shell_reaction_40490_V_{v:+}':oldbar+[0.,v,-16.] for v in (-12.,12.)})
new={k:g for k,g in S16.items() if not k.startswith(('old','known'))}
assert max(bb(g)[1,2] for g in new.values())<=19.60000001
def v_ray(g,u,w):
 a=g[:,:,[0,2]]
 side1=a[:,1]-a[:,0];side2=a[:,2]-a[:,0];target=np.array([u,w])-a[:,0]
 cc=lambda l,r:l[:,0]*r[:,1]-l[:,1]*r[:,0]
 det=cc(side1,side2);ok=abs(det)>1e-10
 t=np.divide(cc(target,side2),det,where=ok,out=np.zeros_like(det))
 k=np.divide(cc(side1,target),det,where=ok,out=np.zeros_like(det))
 yes=(ok&(t>=-1e-8)&(k>=-1e-8)&(t+k<=1+1e-8))
 v=g[:,0,1]+t*(g[:,1,1]-g[:,0,1])+k*(g[:,2,1]-g[:,0,1])
 return np.unique(v[yes].round(8)).tolist()
openings={}
for a in (-1,1):
 for u,w,model,rawg in [
   (a*40,0,'old_32316',r5[a]),(a*40,16,'old_32316',r5[a]),
   (a*40,0,'new_32140',leg[a]),(a*40,16,'new_32140',leg[a]),
   (a*32,16,'new_32140',leg[a]),(a*32,16,'new_40490',br)]:
  free=v_ray(rawg,u,w);face=v_ray(rawg,u+3.4,w)
  assert not free and face,(a,u,w,model,free,face)
  openings[f'{a}/{u}/{w}/{model}']={'axis_ray':free,'adjacent_actual_solid_ray_V_mm':face}
def stage(q):
 t=(24-q)*360/(24*3.2)
 return {'A_94925':D@RAngle(9.75+t)+[0,0,4],
         'B_94925':D@RAngle(-t)+[0,16,4],
         'C_3648b':C@RAngle(-t)+[0,16,24],
         'K_64781':K+[q-24,1.6,24],
         'B_44294':S@RAngle(-t)+[0,16,16],**Bbear}
pairfit=[]
for a in (-1,1):
 for w in (0,16):pairfit.extend([(f'root_55013_{a:+}_{w}',f'known_cage_32316_{a:+}'),(f'root_55013_{a:+}_{w}',f'fixed_32140_{a:+}')])
 pairfit.extend([(f'cap_2780_{a:+}',f'fixed_32140_{a:+}'),(f'cap_2780_{a:+}','40490_cap')])
pairfit={frozenset(x) for x in pairfit}
out={};mates={}
from itertools import combinations
for (i,g),(j,h) in combinations(S16.items(),2):
 if i not in new and j not in new:continue
 if (r:=cross(g,h)) is not None:
  (mates if frozenset([i,j]) in pairfit else out)[i+' x '+j]=r
sweep={}
for q in np.arange(0.,48.001,.25):
 st=stage(float(q))
 c={i+' x '+j:x for i,g in new.items() for j,h in st.items() if (x:=cross(g,h))}
 if c:sweep[str(q)]=c
# Insertion of radial braces after keeping the original cage and all
# gears/logical rack in place. Transverse pin meshes of intended joints
# deliberately tested separately, as standard split lips are elastic.
def insertion(g,d,os,K):
 for o in os:
  n=g+d*float(o)
  r={k:v for k,F in K.items() if (v:=cross(n,F))}
  if r:return {'translation':round(float(o),8),'strict':r}
 return None
assembly={}
for q in (0.,24.,48.):
 st=stage(q)
 fix={**st,**{k:v for k,v in S16.items() if k.startswith(('old','known'))}}
 f1=insertion(leg[-1],E[1],np.arange(-24.,.001,.125),fix)
 if f1 is None:fix['fixed_32140_-1']=leg[-1]
 f2=insertion(leg[1],E[1],np.arange(-24.,.001,.125),fix)
 if f2 is None:fix['fixed_32140_+1']=leg[1]
 f3=insertion(br,E[1],np.arange(24.,-.001,-.125),fix)
 assembly[str(q)]={'overlap_before_adding_rods':{'left_32140_from_below':f1,'right_32140_from_below':f2,
       'bare_40490_from_Vplus_keep_both_32140':f3},'samples_per_path':193}
# Same single CAD candidate, alternate reversible assembly sequence. Place bare
# gate below, before the side arms. Keep old hardware and B axis/rack unchanged.
# Distinguish geometric component path and elastic bore-mouth intersection.
alt={}
for q in (0.,24.,48.):
 obs={**stage(q),**{k:v for k,v in S16.items() if k.startswith(('old','known'))}}
 b=insertion(br,E[1],np.arange(-24.,.001,.125),obs)
 obs['bare_cap_already_present']=br
 a1=insertion(leg[-1],E[1],np.arange(-24.,.001,.125),obs)
 obs['left_32140_already_present']=leg[-1]
 a2=insertion(leg[1],E[1],np.arange(-24.,.001,.125),obs)
 obs['right_32140_already_present']=leg[1]
 ordlist={'cap_first_from_Vminus':b,'left_32140_next_from_Vminus':a1,'right_32140_next_from_Vminus':a2}
 for a in (-1,1):
  for w in (0,16):
   name=f'root_55013_{a:+}_{w}'
   probe={k:v for k,v in obs.items() if k not in (f'known_cage_32316_{a:+}',('left' if a==-1 else 'right')+'_32140_already_present')}
   bind={k:v for k,v in obs.items() if k not in probe}
   # Fully clear start: nose V29, past 32316 outer V28.
   ordlist[name]={'unexpected_strict':insertion(ax[a,w],E[1],np.arange(64.,-.001,-.25),probe),
                  'nominal_agreed_hole_native_surface':insertion(ax[a,w],E[1],np.arange(64.,-.001,-.25),bind)}
   obs[name]=ax[a,w]
 for a in (-1,1):
  name=f'cap_2780_{a:+}'
  rem={'bare_cap_already_present',('left' if a==-1 else 'right')+'_32140_already_present'}
  ordlist[name]={'unexpected_strict':insertion(pin[a],E[1],np.arange(24.,-.001,-.125),{k:v for k,v in obs.items() if k not in rem}),
                 'elastic_nominal_expected_surface':insertion(pin[a],E[1],np.arange(24.,-.001,-.125),{k:v for k,v in obs.items() if k in rem})}
  obs[name]=pin[a]
 alt[str(q)]=ordlist
# Isolation: on each 55013 and seated bridge, +V partly withdraws until the
# actual nose passes the 32140 upper face; shape clearance flag records
# e.g. a nominal cross/round fringe. This is not permission to disassemble.
ret={}
keep={**stage(24.),**S16}
for (a,w),g in ax.items():
 n=f'root_55013_{a:+}_{w}'
 relevant={k:v for k,v in keep.items() if k!=n}
 obj={k:v for k,v in relevant.items() if frozenset([k,n]) not in pairfit}
 fit={k:v for k,v in relevant.items() if frozenset([k,n]) in pairfit}
 r0=bb(g)[0,1]
 ret[n]={'tip_and_head_V_mm':pts(bb(g)[:,1]),'32140_clear_face_y_mm':-8.,
    'necessary_extraction_before_bridge_side_freed_mm':round(float(-8-r0),8),
    'first_external_hard_stop_positive_V_to_28_mm':insertion(g,E[1],np.arange(0.,28.001,.125),obj),
    'first_separate_nominal_hole_surface_positive_V':insertion(g,E[1],np.arange(0.,28.001,.125),fit),
    'opposite_V_head_hard_stop':insertion(g,E[1],np.arange(-.0,-2.001,-.025),fit)}
# Real bridge face W12.4. Sample one entire pitch, without mistaking a
# CAD challenge for the owner's fitted position, load, or manufacturing gap.
hold={}
for theta in np.linspace(0.,22.5,41):
 g=D@RAngle(float(theta))+[0.,0.,4.]
 hold[str(theta)]=insertion(g,E[2],np.arange(4.4,5.601,.025),{'40490_cap':br})
# Actual nominal W support challenge onto transverse pins, separate from
# below/above service. Report native expected mate intersections at rest too.
load_probe={}
for d in (0.,.025,.05,.125,.25,.5,.8):
 g=br+[0.,0.,d]
 load_probe[str(d)]={str(a):cross(g,pin[a]) for a in (-1,1)}
R={'physicalAcceptance':False,'same_palm_four_columns_released':False,'hardware_was_powered':False,
   'model_input_pinned_sources':files,'source_rail_original': 'GEK-support-fore-aft, unchanged OEM 32316, U±40 V24',
   'mount_from_existing_true_backside_cage_holes_V_axis':[0.,16.],
   'other_old_cage_joints_held_W':[-8.,8.],'native_true_bore_centre_and_outer_solid_ray':openings,
   'native_moving_stock_height_not_modified':True,'candidate_all_added_parts_maxW_mm':round(max(bb(g)[1,2] for g in new.values()),8),
   'native_continuous_rack_axial_separation_mm':.4,'native_continuous_24T_axial_separation_mm':.55,
   'candidate_native_bbox_UVW':{k:pts(bb(g)) for k,g in S16.items()},
   'running_193_finite_states_nonmate_strict':sweep,
   'closed_static_nonmate_strict':out,'separate_nominal_joint_strict':mates,
   'bare_components_separate_service_before_any_new_pins':assembly,
   'alternative_cap_first_from_Vminus_captured_later_reversible_bare_assembly':alt,
   'A_forward_W_stop_by_41_tooth_pitch_angle_samples':hold,'A_bridge_cap_v_pin_local_W_probe':load_probe,
   'root_55013_axis_service_vs_head_reaction_independent':ret,
   'same_palm_integration_and_installed_customer_housing_not_verified':True}
print(json.dumps(R,indent=2,sort_keys=True,default=lambda o:o.item()))
