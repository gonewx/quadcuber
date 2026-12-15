"""Native-hole/mesh spot checks for the four-arm mounting and manual tray interface."""
from collections import Counter
from functools import lru_cache
import json
import numpy as np
from build import C,M,ROLE,DIR,TRAVEL,frame_parts,pivot_parts,index_parts,lever

def xyz(v):return [round(float(x),7) for x in v]
def pname(n):return n.lower().replace(chr(92),'/')

@lru_cache(None)
def holes(name):
 out=[]
 for l in C.files[C.resolve(name)]:
  tokens=l.split()
  if not tokens or tokens[0]!='1':continue
  a=np.array(tokens[2:14],float);R=a[3:].reshape(3,3);t=a[:3]*.4
  n=pname(' '.join(tokens[14:])); u=R[:,1]
  u=u/max(np.linalg.norm(u),1e-12)
  if n in ('peghole.dat','npeghole.dat'):out.append((t+4*u,u))
  elif n in ('beamhole.dat','connhole.dat'):out.append((t,u))
  elif n in C.files:
   out.extend((R@v+t,R@d) for v,d in holes(n))
 return out

def at_axis(parts,center,axis,lo,hi):
 names={}
 for p in parts:
  a=tuple(v for i,v in enumerate(center) if i!=axis)
  hits=[]
  for v,d in holes(p.name):
   q=p.rot@v+p.pos*.4;direction=p.rot@d
   if abs(abs(direction[axis])-1)>1e-7 or not np.allclose(np.delete(q,axis),a,atol=1e-7):continue
   if lo-1e-7<=q[axis]<=hi+1e-7:hits.append(tuple(xyz(q)))
  if hits:names[p.note]=sorted(set(hits))
 return names

def y_hits(mesh,x,z):
 v=mesh[:,:,[0,2]]; w=np.array([x,z])-v[:,0]; p=v[:,1]-v[:,0]; q=v[:,2]-v[:,0]
 den=p[:,0]*q[:,1]-p[:,1]*q[:,0];nz=np.abs(den)>1e-10
 def div(a):return np.divide(a,den,where=nz,out=np.full(den.shape,-9.))
 u=div(w[:,0]*q[:,1]-w[:,1]*q[:,0]);t=div(p[:,0]*w[:,1]-p[:,1]*w[:,0])
 ok=nz&(u>=-1e-9)&(t>=-1e-9)&(u+t<=1+1e-9)
 ys=mesh[:,0,1]+u*(mesh[:,1,1]-mesh[:,0,1])+t*(mesh[:,2,1]-mesh[:,0,1])
 return ys[ok]

def bound(p):
 v=C.world(p).reshape(-1,3)
 return np.array([v.min(0),v.max(0)])

core={p.note:p for p in C.core_parts() if ROLE[p.note]!='lever'}
base=frame_parts()
mount=pivot_parts()
engaged=[]
for p in mount:
 if not p.note.startswith('mount post '):continue
 hits=at_axis(base,p.pos*.4,1,104,132)
 layers={y for vals in hits.values() for _,y,_ in vals}
 assert {112.0,128.0}<=layers and len(layers)==len(hits),(p.note,hits)
 engaged.append(dict(part=p.note,host_holes_mm=hits))
assert len(engaged)==4
for p in [k for k in mount if k.note.startswith('split pivot ')]:
 mid=p.pos*.4
 hits=at_axis(mount,mid,2,mid[2]-16,mid[2]+16)
 assert set(hits)==({'post crossblock N-72-80','mount bridge N-80'} if mid[2]<0 else {'post crossblock P-72-80','mount bridge P-80'}),(p.note,hits)

keys={}
for p in index_parts():
 x,y,z=p.pos*.4
 lim=(-5,13) if x>0 else (-13,5)
 hosts=at_axis(list(core.values()),[x,y,z],2,*lim)
 tag=p.note[0]
 assert set(hosts)=={tag+'_inner9L',tag+'_rear_nativeL'},(p.note,hosts)
 assert {ROLE[n] for n in hosts}=={'fixed','moving'}
 keys[p.note]=dict(through=hosts,withdraw_mm=24,insertion='physical alignment required, never drive into a side-loaded hole')

lower={}
for arm,x,z in [('R',80,-8),('L',-80,8)]:
 hit_fixed=y_hits(C.world(core[arm+'_end112']),x,z).min()
 moving=y_hits(C.world(core[arm+'_front_nativeL']),x,z).max()
 gap=hit_fixed-moving
 assert abs(gap-TRAVEL)<1e-7
 lower[arm]=dict(contact_xz_mm=[x,z],stationary_y_down_mm=float(hit_fixed),stroke_mm=float(gap))

followers={}
for tag,z in [('R',-8),('L',8)]:
 tri=C.world(core[tag+'_bridge_chord64'])
 flange_z=z+(3.5 if z<0 else -3.5)
 gaps=[]
 for d in np.linspace(0,TRAVEL,205):
  y=71.2+d;x=64-np.sqrt(64**2-(y-80)**2)
  chord=float(y_hits(tri,x,flange_z).max())+d
  nose=next(p for p in lever(float(d)) if p.note==f'nose bush {z}')
  contour=float(y_hits(C.world(nose),x,flange_z).min())
  gaps.append(contour-chord)
 assert max(abs(v) for v in gaps)<1e-7
 followers[tag]=dict(stroke_positions=len(gaps),contact_flange_z_mm=flange_z,min_mm=float(min(gaps)),max_mm=float(max(gaps)))

# Separately distinguish intentional through-hole fits from broadphase collisions.
old_stat=list(core.values())+base+[p for p in C.state_parts({}) if not p.head]
hits={}
exempt={a['part']+'/'+h for a in engaged for h in a['host_holes_mm']}
old_bounds=np.array([bound(p) for p in old_stat])
moving_which=np.array([ROLE.get(p.note)=='moving' for p in old_stat])
for trial in np.linspace(0,TRAVEL,205):
 b=old_bounds.copy();b[moving_which,:,1]+=trial
 for p in lever(float(trial))+mount:
  l,h=bound(p); penetration=np.min(np.minimum(h,b[:,1,:])-np.maximum(l,b[:,0,:]),axis=1)
  for q,val in zip(old_stat,penetration):
   key=p.note+'/'+(q.note or q.name)
   if key not in exempt and val>1e-4:hits[key]=max(hits.get(key,0),float(val))
assert not hits,hits
moving_min=min(float(bound(p)[0,1]) for d in np.linspace(0,TRAVEL,205) for p in lever(float(d))+mount)
head_max=max(float(np.hypot(C.world(p)[...,1],C.world(p)[...,2]).max()) for s in np.linspace(0,M.OPEN_S,101) for p in C.module(float(s),0) if p.head)
assert moving_min-head_max>4.4
print(json.dumps(dict(model_scope='Native geometry nominal, not hardware; the complete face-turn and whole-cube swept contacts are not certified.',
 four_mount_posts=engaged,coaxial_pivot_axles=2,indexed_upper_travel=keys,lower_rail_stops=lower,roller_trace=followers,
 cleared_obstruction_subset={'tray_samples':205,'jaw_open_samples':101,'mode':'same upper-tray F/B collision zone, actuator versus any-roll head bound',
 'excluded_axis_checked_frame_fits':sorted(exempt),'new_non_host_broadphase_overlaps':hits,'separation_mm':moving_min-head_max},
 physical_pass=False),ensure_ascii=False,indent=2))
