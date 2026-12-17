#!/usr/bin/env python3
"""Strict necessary geometric gates; no pose added to the robot or its controls."""
import functools,hashlib,json,math,pathlib,runpy,subprocess,sys
import numpy as np
D=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(sys.argv[1])
BAS='mechanical/experiments/three-way/'
pins={
 BAS+'stock-technic/turntable/correction/native_check.py':'85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
 BAS+'stock-technic/four-arm/phase-spring/16mm-keeper-charged.mpd':'98452857922508686cc7ba0cf9af4b7f919ceea421c24dc2f95e60acb1a3baae',
 BAS+'in-hand/model.js':'839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86',
 BAS+'viewer/meshes.js':'26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063'}
for f,k in pins.items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==k,f
N=runpy.run_path(str(root/next(iter(pins))))
ctx=json.loads(subprocess.check_output(['node',str(D/'extract-palm-stock.cjs'),str(root)]))
assert ctx['count']==54 and len(ctx['inherited'])==198 and ctx['pose']['center-palm-slide']==0
P={p['id']:p for p in ctx['inherited']}
G={k:np.array(p['positions']).reshape(-1,3,3) for k,p in P.items()}
M=root/(BAS+'viewer/meshes.js')
cache=json.loads(M.read_text().split('=',1)[1].strip().rstrip(';'))
def stock(k):return np.array(cache[k]['positions']).reshape(-1,3,3)
def pts(a):return np.asarray(a).round(8).tolist()
E=np.eye(3)
H=lambda a:np.array(N['bounds'](a))
m=(root/(BAS+'in-hand/model.js')).read_text()
assert "const pos=axis==='x'?[52*side,0,0]:[0,0,52*side];" in m
assert "group(id+'-dial',id+'-slide');" in m
assert "hinge(id+'-slide',id+'-slide',X,0,48" in m
assert "group('lower','palm',[0,0,0],qz(90));" in m
assert "group('upper','palm',[0,0,0],qz(90));" in m
J={j['id']:j for j in ctx['joints']}
R0={}
for j in ('x-n-slide','x-p-slide','x-roll','x-passive','z-n-slide','z-p-slide','lower-slide','upper-slide','center-palm-slide'):
 a=J[j];R0[j]={'type':a['type'],'local_axis':a['axis'],'range':[a['min'],a['max']]}
for j in ('x-n-slide','x-p-slide'):
 assert (J[j]['min'],J[j]['max'],J[j]['axis'])==(0,48,[1,0,0])
def rayY(g,x,z,yl,yh):
 A=g[:,:,[0,2]];u=A[:,1]-A[:,0];v=A[:,2]-A[:,0];w=np.array([x,z])-A[:,0]
 cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 d=cross(u,v);ok=np.abs(d)>1.e-10
 a=np.divide(cross(w,v),d,out=np.zeros_like(d),where=ok)
 b=np.divide(cross(u,w),d,out=np.zeros_like(d),where=ok)
 h=g[:,0,1]+a*(g[:,1,1]-g[:,0,1])+b*(g[:,2,1]-g[:,0,1])
 hits=ok&(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.+1e-8)&(h>=yl-1.e-8)&(h<=yh+1e-8)
 return pts([x,h[hits].min(),z]) if hits.any() else None
norm=lambda s:s.strip().replace('\\','/').lower()
table={};name=None
for line in (root/list(pins)[1]).read_text().splitlines():
 if line.startswith('0 FILE '):name=norm(line[7:]);table[name]=[]
 elif line.startswith('0 NOFILE'):name=None
 elif name:table[name].append(line)
assert table['50451.dat'][0]=='0 Technic Axle 16'
@functools.lru_cache(None)
def mpd_part(n):
 out=[]
 for line in table[n]:
  q=line.split()
  if not q:continue
  if q[0]=='1':
   out.extend(mpd_part(norm(' '.join(q[14:])))@np.array(q[5:14],float).reshape(3,3).T+np.array(q[2:5],float))
  elif q[0] in ('3','4'):
   t=np.array(q[2:],float).reshape(-1,3)
   out.append(t[[0,1,2]])
   if q[0]=='4':out.append(t[[0,2,3]])
 return np.asarray(out).reshape(-1,3,3)
shaft=mpd_part('50451.dat')*[.4,-.4,-.4]@np.array([E[1],E[2],E[0]])
assert pts(H(shaft))==[[-2.4,-63.8,-2.4],[2.4,63.8,2.4]]
def rotX(g,deg,h=0.):
 a=math.radians(deg);s=math.sin(a);c=math.cos(a)
 return g@np.array([[1,0,0],[0,c,s],[0,-s,c]])+h*E[1]
def collision(a,b):
 return N['crossing'](a,b) if N['gap'](a,b)<=1.e-8 else None
def findhits(a,gs):
 return {k:w for k,b in gs.items() if (w:=collision(a,b)) is not None}
def rayZ(g,x,y,l,h):
 w=rayY(g@np.array([E[0],E[2],E[1]]),x,y,l,h)
 return [w[0],w[2],w[1]] if w else None
def zside(k):return 1 if k.startswith('z-p-') else -1
def stator(k):return k.endswith(('turntable-base','motor','pinion'))
def radial_lo(b,indices):
 a=b[:,indices]
 return float(np.linalg.norm(np.maximum(0.,np.maximum(a[0],-a[1]))))
def bbg(a,b):
 return float(np.maximum(a[0]-b[1],b[0]-a[1]).max())
fix={k:g for k,g in G.items() if P[k]['group'] in ('original_palm_static','original_center_unchanged')}
assert len([k for k,g in fix.items() if k.startswith('center-cap-') and H(g)[1,1]==-28.])==4
Z={k:g for k,g in G.items() if k.startswith(('z-p-','z-n-'))}
X={k:g for k,g in G.items() if k.startswith(('x-p-','x-n-'))}
assert len(Z)==50
# Same original signed 0..48 axial extent and full swept transverse cap as last
# frozen source. Do not resample/alter the existing +/-Z mechanism.
def swept(M,axis,uv):
 out={}
 for k,g in M.items():
  b=H(g);d=-48.*(1 if k[2]=='p' else -1)
  b[:,axis]+=[min(0.,d),max(0.,d)]
  rad=None if stator(k) else np.linalg.norm(g[...,uv],axis=-1).max()
  out[k]=(b,rad)
 return out
zsw=swept(Z,2,[0,1]);xsw=swept(X,0,[1,2])
assert round(max(r for b,r in zsw.values() if r is not None),8)==48.85542173
def bound(g,sw,axis,uv,approach=False):
 # incoming Z, 16 mm from outside. Z radial min unchanged; include the
 # whole incoming segment when comparing the non-rotating old parts.
 box=H(g)
 if approach:box[1,2]+=16.
 vals=[]
 for k,(b,r) in sw.items():
  sep=bbg(box,b) if r is None else max(box[0,axis]-b[1,axis],b[0,axis]-box[1,axis],radial_lo(box,uv)-r)
  vals.append((float(sep),k))
 return min(vals)
pinZ=stock('6558')@np.array([E[2],E[1],-E[0]])
short=stock('32316')@np.array([E[1],E[2],E[0]])
tower=stock('32278')@np.array([E[0],E[2],-E[1]])
T={}
feed=(16.,12.,8.,4.,0.)
for s in (-1,1):
 rows=[]
 for typ,x,ys,xshort in [('wrist-column',48.*s,range(-84,29,8),64.*s),
                         ('wrist-extension',48.*s-8.,range(-36,29,8),-64. if s<0 else 56.)]:
  owner=typ+str(48*s)+'-48'
  assert P[owner]['group']=='original_palm_static'
  other={k:g for k,g in fix.items() if k!=owner}
  for y in ys:
   if rayZ(G[owner],x,y,44.,52.) is not None:continue
   witness=rayZ(G[owner],x+3.4,y,44.,52.)
   assert witness
   a=pinZ+[x,y,52.]
   body=short+[xshort,y,56.]
   assert rayZ(body,x,y,52.,60.) is None
   assert rayZ(body,72.*s,y,52.,60.) is None
   h={}
   f={}
   for d in feed:
    p=findhits(a+d*E[2],other)
    q=findhits(body+d*E[2],other)
    if p:h[str(d)]=p
    if q:f[str(d)]=q
   gz0,kz0=bound(a,zsw,2,[0,1],True);gz1,kz1=bound(body,zsw,2,[0,1],True)
   gx0,kx0=bound(a,xsw,0,[1,2],True);gx1,kx1=bound(body,xsw,0,[1,2],True)
   got_yellow=min(gz0,gz1,gx0,gx1)<=1e-8
   status='STATIC_NATIVE_INTERFERENCE' if h or f else ('NOT_CLEARED_BY_FULL_SWEEP_BOUND' if got_yellow else
                 ('OUTSIDE_SINGLE_32278_TOWER_TO_Y52' if y< -60 else 'NO_NAMED_CROSS_HIT_AND_POSITIVE_MOTION_EXCLUSION'))
   rows.append({'y':y,'x':x,'owner_existing':owner,'witness':witness,'status':status,
       'strict_pin_against_other_original_static_along_Z_entry_mm':h,
       'strict_short_32316_against_other_original_static_along_Z_entry_mm':f,
       'pin_vs_original_only_bore_expected_mesh_intersection_not_physical_insertion':collision(a,G[owner]),
       'original_Z_full_q_all_roll_conservative_pin_and_short':[[round(gz0,8),kz0],[round(gz1,8),kz1]],
       'original_X_full_q_all_roll_conservative_pin_and_short':[[round(gx0,8),kx0],[round(gx1,8),kx1]]})
 assert len(rows)==24
 T[str(s)]=rows
# Existing first root -36 stays unchanged. Rank only replacement holes in
# the same signed original front wrist-column and use the shortest proved
# symmetric independent separation; do not mix extension planes.
S={}
for s in (-1,1):
 p=[o for o in T[str(s)] if o['owner_existing'].startswith('wrist-column') and
      o['y']!= -36 and o['status']=='NO_NAMED_CROSS_HIT_AND_POSITIVE_MOTION_EXCLUSION']
 S[str(s)]=[o['y'] for o in sorted(p,key=lambda o:(abs(o['y']+36),o['y']))]
common=set(S['-1'])&set(S['1'])
assert common
chosen=min(common,key=lambda y:(abs(y+36),y))
assert common=={-60} and chosen==-60
# True 32278 tower must actually reach both seated lower roots and a +52
# upper stop. Root row choice may still need a real mounting fit.
ct=(chosen+52.)/2.;ct0=4.+8.*round((ct-4.)/8.)
tower_ports={}
for s in (-1,1):
 t=tower+[s*72.,ct0,64.]
 for y in (chosen,-36.,52.):
  assert rayZ(t,s*72.,y,60.,68.) is None
  assert rayZ(t,s*72.+3.4,y,60.,68.)
 tower_ports[str(s)]={'native_32278_tower_bounds':pts(H(t)),'Z_ports':[[-72. if s<0 else 72.,y,64.] for y in (chosen,-36.,52.)],
  'existing_static_pose_strict_hits':findhits(t,fix),
  'Z_all_roll_bound_and_original_X_motion':[[round(bound(t,zsw,2,[0,1])[0],8),bound(t,zsw,2,[0,1])[1]],
       [round(bound(t,xsw,0,[1,2])[0],8),bound(t,xsw,0,[1,2])[1]]]}
# Single real 6536 transfer near the original moving 18939: its round Y bore
# takes the genuine Z8 mount; offset the cross Z output outwards by an OEM 8 mm
# along X rather than pretending a transverse bridge can slide freely.
trans={}
for s in (-1,1):
 tag='x-n-' if s<0 else 'x-p-'
 Q=np.array([s*E[2],s*E[0],E[1]])
 assert np.linalg.det(Q)==1.
 base=G[tag+'turntable-base']
 out=stock('6536')@Q+[s*104.,24.,8.]
 assert rayY(base,s*96.,8.,12.,20.) is None and rayY(base,s*96.+2.7,8.,12.,20.)
 assert rayY(out,s*96.,8.,20.,28.) is None and rayY(out,s*96.+3.4,8.,20.,28.)
 assert rayZ(out,s*104.,24.,4.,12.) is None and rayZ(out,s*104.+3.4,24.,4.,12.)
 cases={}
 for q in (48.,0.):
  dx=(q-48.)*s
  for deg in (0.,-.125,.125,-15.,15.,-45.,45.,-90.,90.):
   scene={k:(g if stator(k) else rotX(g,deg))+[dx,0.,0.] for k,g in X.items() if k.startswith(tag)}
   cases[str((q,deg))]=findhits(out+[dx,0.,0.],scene)
 enters={}
 for lift in (20.,16.,12.,8.,4.,2.,.5,0.):
  enters[str(lift)]=findhits(out+lift*E[1],{k:g for k,g in X.items() if k.startswith(tag)})
 assert not enters['12.0']
 assert enters['8.0'][tag+'turntable-ring']==[s*103.9562,28.4,5.1956]
 for q in (48.,0.):
  both=cases[str((q,0.))]
  assert tag+'turntable-base' in both and tag+'turntable-ring' in both
 trans[str(s)]={'existing_real_18939_port_world_q48':[s*96.,16.,8.],
   'proposed_real_6536_output_Z_hole_at_q48':[s*104.,24.,8.],
   'minimum_remaining_shift_to_external_XY_guide_at_Z72_mm':64.,
   'mouth_translates_48mm_along_X_with_old_18939':True,
   'nominal_mesh_outcomes_same_side_old_X_only':cases,
   'sampled_Z_key_body_top_insertion_old_X_q48':enters}
print(json.dumps({'status':'HOLD_LOCAL_SECOND_ROOT_SCREEN_AND_18939_MINIMAL_OUTWARD_PORT_ONLY',
  'trusted_pins':pins,'old_posts_unchanged':True,'added_actuators':0,'powered_moves':0,'layer_commits':0,
  'closed_search_boundary':{'front_positive_Z_only':True,'axes':'nominal true through-Z OEM holes',
       '15_each_wrist_Y_minus84_to_28':True,'9_each_wrist_extension_Y_minus36_to_28':True,
       'keep_original_wrist_cross_pins':True,'prismatic_old_Z_q_0_to_48_and_full_roll_unchanged':True,
       'only_direct_6558_and_stock_32316_plus_original_32278_tower_up_to_Y52':True,
       'X_and_Z_sweeps_conservative_nonpositive_not_called_hard_collision':True,
       'native_sampled_static_entry_and_expected_own_bore_snaps_not_credited_installed':True},
  'both_side_root_scan':T,'shortest_native_screen_feasible_y_per_side_ranked':S,
  'new_second_true_y_on_same_original_wrist_each_side':chosen,
  'same_original_first_root_kept_y':-36.,
  'new_native_32278_tower_named_holes_conditional_only':tower_ports,
  'original_18939_Z8_direct_stock_6536_orthogonal_clockout_seed':trans,
  'still_requires_hard_axial_retention_and_a_coupled_stock_mechanical_input_with_existing_actuators':True,
  'candidate_bare_root_bracket_native_parts_no_stock_assertion':{'32316':4,'32278':2,'6558':8},
  'separate_rejected_new_6536_per_hand_for_bearing_seed_not_installed':2,
  'spares_unverified_and_none_used':True,
  'scope':'No geometric pass for a finished powered mechanism; first root contact, second root independent local geometry, swept clearance estimate and driven interface are different acceptance stages. Candidate can be rejected without any claim of global impossibility.'},sort_keys=True,indent=2))
