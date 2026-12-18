#!/usr/bin/env python3
"""Native face with corrected sign at the real old W station; no fictitious install."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='9fca0f23a914d6335c1fb17e1248ddb393cc80025a2751bda3e2200e85e89eb7'
RING='coaxial-original-42610-stop'
PIN='native-43093-candidate-pin'
def load(root):
    p=root/'qc-four-arm-11478-park-eccentric-6536'
    def sh(a):return hashlib.sha256(a.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(p/n)==h
    z=importlib.util.spec_from_file_location('native_eccentric_predecessor',p/'audit.py')
    e=importlib.util.module_from_spec(z);z.loader.exec_module(e)
    return e
def walk(a,c,z,bank):
    signs={}
    for name,angles in (('opening',np.arange(9.95,6.249,-.05)),('closing',np.arange(10.05,14.751,.05))):
        w=[]
        for t in angles:
            t=round(float(t),5)
            w=a.observe(c,z,bank[t],{},limit=4)
            if w:signs[name]=dict(at_first_sample_deg=t,strict_triangles=w);break
        else:signs[name]=None
    return signs
def check(E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T,R,W,G,N,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G|N|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T,-.4*Y)
    ans={}
    for side in(-1,1):
        label=f'{side:+}:'
        host=f'keeper-tower{side:+}'
        fits=fit|{PIN:{RING,host}}
        cache={}
        for th in np.arange(6.25,14.751,.05):
            th=round(float(th),5)
            g=J.guard(a,o,c,m,d,(th,th))
            cache[th]={k:v for k,v in g.items()if k.startswith(label)}
        opposite=J.guard(a,o,c,m,d,(10.,10.))
        background=frame|{k:p for k,p in opposite.items()if not k.startswith(label)}
        s1={RING:a.shape(m,'42610',[side*24,d+48,16.]),
            PIN:a.shape(m,'43093',[side*24,d+48,12.],np.column_stack([-Z,X,-Y]))}
        r1={RING:s1[RING]}
        plane=walk(a,c,r1,cache)
        mounted=a.observe(c,s1,background|cache[10.]|s1,fits,limit=7)
        assert mounted and plane['opening'] and plane['closing']is None
        # Non-physical projection trials only: laterally move the native rim, *without*
        # its drive pin. The off-centre positions do not align to an old hole.
        us=[]
        for u in np.arange(0.,3.201,.2):
            u=round(float(u),5)
            new=o.moved(r1,u*side*X)
            old=a.observe(c,new,background|cache[10.],{},limit=5)
            both=walk(a,c,new,cache)
            us.append(dict(outward_U_mm=u,grid_joint_valid_only_at_zero=u==0.,
                 actual_host_unrelated_interference=old,true_target_relative_without_host_exceptions=both))
        w_trials=[]
        for w0 in np.arange(12.,24.001,.5):
            w0=round(float(w0),5);r=o.moved(r1,(w0-16.)*Z)
            old=a.observe(c,r,background|cache[10.],{},limit=5)
            w_trials.append(dict(W_body_centre=w0,true_original_mount_only_at_W16=w0==16.,
                 held_10deg_actual_host_obstructions=old))
        underlying=frame[label+'front-cantilever']
        ans[str(side)]=dict(
          original_certified_old_index_and_hold_angle=10.,
          candidate_native_throat_axis=s1[PIN]['xyz'].tolist(),
          candidate_rim_mesh_bbox_UVW=s1[RING]['bb'].tolist(),
          untouched_front_cantilever_stock=underlying['stock'],
          untouched_front_cantilever_bbox_UVW=underlying['bb'].tolist(),
          isolated_bad_mount_but_correct_opening_sign=plane,
          native_same_position_at_10deg_service_rejected=mounted,
          importantly_retention_and_travel_not_claimed_for_static_reject=True,
          finite_virtual_outward_motion_no_actual_connector=us,
          finite_virtual_W_depth_fixed_sign_no_actual_connector=w_trials)
    return ans
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path);z=p.parse_args()
    E=load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,H,R5=B.setup(z.root,z.base,z.stock)
    o0={str(h):check(E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; desired opening-side functional contact only in isolation, physically rejected against preserved front cantilever',
      prior_parent=PARENT,absent_6536_body_used_only_as_replay_dependency_not_geometry=True,no_lower_rail=True,
      proof_only_native_parts_and_original_replay_sources=H,frames=o0),indent=2,sort_keys=True))
if __name__=='__main__':main()
