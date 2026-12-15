"""Nominal mesh-vertex broadphase test; overlapping boxes are candidates."""
import json
from collections import Counter
import numpy as np
from build import C,M,ROLE,DIR,TRAVEL,frame_parts,lever,pivot_parts

def bounds(p):
 v=C.world(p).reshape(-1,3)
 return np.array([v.min(0),v.max(0)])

def overlap(p,bs):
 l,h=bounds(p)
 return np.min(np.minimum(h,bs[:,1,:])-np.maximum(l,bs[:,0,:]),axis=1)

core=C.core_parts()
static=[p for p in core if ROLE[p.note]=='fixed']+frame_parts()+[p for p in C.state_parts({}) if not p.head]
tray=[p for p in core if ROLE[p.note]=='moving']
fixed=np.array([bounds(p) for p in static]);moving=np.array([bounds(p) for p in tray]);paw=static+tray
old=[p for p in core if ROLE[p.note]=='lever']
fb=[p for p in C.state_parts({a:(M.OPEN_S,0) for a in M.ARMS}) if p.head and p.arm in ('F','B')]
fb_bounds=np.array([bounds(k) for k in fb])
base_hits=[(p.note,q.arm,q.name) for p in old for q,d in zip(fb,overlap(p,fb_bounds)) if d>1e-4]
counts=Counter();worst={};lows=[]
for drop in np.linspace(0,TRAVEL,205):
 b=np.concatenate([fixed,moving+np.array([0,drop,0])])
 for p in lever(float(drop))+pivot_parts():
  lows.append((float(bounds(p)[0,1]),float(drop),p.note))
  for q,d in zip(paw,overlap(p,b)):
   if d>1e-4:
    key=f'{p.note}/{q.note or q.name}';counts[key]+=1;worst[key]=max(worst.get(key,0.),float(d))
upper=max(float(np.hypot(C.world(p)[...,1],C.world(p)[...,2]).max()) for s in np.linspace(0,M.OPEN_S,101) for p in C.module(float(s),0) if p.head)
low=min(lows)
scene=json.loads((DIR/'viewer-proposal.js').read_text().removeprefix('QUADCUBER_3D.register(').rstrip().removesuffix(');'))
ids={n['id'] for n in scene['nodes']};js={j['id'] for j in scene['joints']}
assert len(ids)==len(scene['nodes']);assert all(n.get('parent') is None or n['parent'] in ids for n in scene['nodes'])
for a in scene['actions']:
 f=a['frames'];assert f[0]['tMs']==0 and all(x['tMs']<y['tMs'] for x,y in zip(f,f[1:]))
 assert all(set(x['pose'])==js for x in f)
 assert all(not(x['cube'].get('moves') and x['cube'].get('turn')) for x in f)
assert base_hits and low[0]-upper>0
print(json.dumps(dict(scope='Nominal mesh vertex bounds, sampled; broadphase overlap does not prove penetration or safe assembly.',
 tray_samples=205,jaw_open_samples=101,old_fb0_broadphase_pairs=base_hits,new_support_broadphase_counts=counts,new_support_worst_min_axis_overlap_mm=worst,max_revolving_head_radius_mm=upper,lowest_actuator_Y_down=low,gap_mm=low[0]-upper,part_count=sum('partId' in n for n in scene['nodes']),action_ids=[a['id'] for a in scene['actions']],physical_pass=False),ensure_ascii=False,indent=2))
