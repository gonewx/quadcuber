"""Exact axis capsule distance on all critical native pin/shaft pairs.

Even when the parts are so far apart no voxel or triangle test is
invoked, report whether their occupied finite stock axis footprints are
definitely separated. Do not use this for a mating shaft/bore fit.
"""
import argparse,itertools
import numpy as np
import s1_g24_r2 as G
from s1_g24_r2_motion import kind,pose
from s1_g24_r2_solid_axes import AXLE_FILES,index_frames
from bare_s1_full import save_atomic
from s1_3749_32054_isolation import local
H=G.H

def axis(name,T):
    lo=T.min((0,1));hi=T.max((0,1));d=hi-lo
    a=int(np.argmax(d))
    if d[a]<=1.6*sorted(d)[-2]:return None
    # These assembled SKU axes are aligned with one of U/V/W except
    # the original coaxial spinner rotating about its own U axis.
    V=T.reshape(-1,3)
    O=(lo+hi)*.5
    X=O.copy();Y=O.copy();X[a]=lo[a];Y[a]=hi[a]
    uv=np.eye(3)[a];cross=V-O-(V-O)[:,[a]]*uv
    return dict(id=name,C=O,K=a,U=uv,a=X,b=Y,r=float(np.linalg.norm(cross,axis=1).max()),lo=lo,hi=hi)
def minimum(A,B):
    a,aa,b,bb=A['a'],A['b'],B['a'],B['b']
    u=aa-a;v=bb-b
    delta=[(float(np.linalg.norm(x-y)),x,y) for x in (a,aa) for y in (b,bb)]
    for x in (a,aa):
        p=b+v*np.clip(((x-b)@v)/(v@v),0.,1.)
        delta.append((float(np.linalg.norm(x-p)),x,p))
    for y in (b,bb):
        p=a+u*np.clip(((y-a)@u)/(u@u),0.,1.)
        delta.append((float(np.linalg.norm(y-p)),p,y))
    if A['K']!=B['K']:
        t,k=np.linalg.lstsq(np.c_[u,-v],b-a,rcond=None)[0]
        if 0<=t<=1 and 0<=k<=1:
            p=a+u*t;q=b+v*k
            delta.append((float(np.linalg.norm(p-q)),p,q))
    vi=min(delta,key=lambda x:x[0])
    r=vi[0]-A['r']-B['r']
    g=float(np.max(np.maximum(A['lo']-B['hi'],B['lo']-A['hi'])))
    return r,g,vi
def audit(out,base,arms):
    G.ready(base)
    o=dict(no_release=True,scope=__doc__,reference=G.REF,arms={})
    for arm in arms:
      R,Q=G.local_body(arm,16.,0.,'inner-splice',False);data=R+Q;cats=[kind(i,arm) for i,n,t in data]
      rows=[]
      for f,s,p,l in index_frames(arm):
        A=[]
        for i,n,t,*extra in pose(data,cats,arm,s,p,tuple(l)):
           if n not in AXLE_FILES:continue
           q=axis(i,t)
           if q:A.append(q)
        pairs=[]
        for x,y in itertools.combinations(A,2):
            if 'G24' not in x['id'] and 'G24' not in y['id']:continue
            r,g,vi=minimum(x,y)
            if x['K']==y['K']:
                d=float(np.linalg.norm(np.cross(x['C']-y['C'],x['U'])))
                if d<1.e-7:rel='coaxial'
                else:rel='parallel'
            else:rel='orthogonal'
            if rel=='parallel' and max(r,g)>10.:continue
            pairs.append(dict(ids=[x['id'],y['id']],axis_relation=rel,closest_axis_distance_mm=vi[0],
                              closest_axis_centers=[vi[1].tolist(),vi[2].tolist()],stock_axis_radius_bounds_mm=[x['r'],y['r']],
                              capsule_lower_mm=r,native_AABB_lower_mm=g,
                              certified_pair_axis_envelope_separation_lower_mm=max(r,g)))
        bad=[b for b in pairs if b['certified_pair_axis_envelope_separation_lower_mm']<=0.]
        ort=[b for b in pairs if b['axis_relation']=='orthogonal']
        cc=[b for b in pairs if b['axis_relation']=='coaxial']
        summary=dict(stage=f,s=s,phi=p,lock=l,checked_axis_pairs=len(pairs),
            exact_gap_ge_zero=len(pairs)-len(bad),unresolved_paired_bounds=bad,
            closest_certified_orthogonal=min(ort,key=lambda x:x['certified_pair_axis_envelope_separation_lower_mm']) if ort else None,
            closest_certified_coaxial=min(cc,key=lambda x:x['certified_pair_axis_envelope_separation_lower_mm']) if cc else None)
        rows.append(summary)
      o['arms'][arm]=rows;save_atomic(out,o)
      print(arm,'min orthogonal',min(q['closest_certified_orthogonal']['certified_pair_axis_envelope_separation_lower_mm'] for q in rows if q['closest_certified_orthogonal']),
          'min collinear',min(q['closest_certified_coaxial']['certified_pair_axis_envelope_separation_lower_mm'] for q in rows if q['closest_certified_coaxial']),
          'overbounds',[[(u['ids'],u['capsule_lower_mm'],u['native_AABB_lower_mm']) for u in q['unresolved_paired_bounds']] for q in rows if q['unresolved_paired_bounds']],flush=True)
    return o
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=G.Path,default=G.BASE)
    p.add_argument('--arms',default='RLFB')
    p.add_argument('-o','--output',type=G.Path,default=H/'s1-g24-r2-axis-occupancy.json')
    a=p.parse_args();audit(a.output,a.base,a.arms)

