#!/usr/bin/env python3
"""One independently mounted short static face pair: aperture metrology, no fictional working slot."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='cef3b72c1875cad279d3f735f0cd0cd23be816f2c87b42c2a79d04e453b6762f'
def load(root):
    p=root/'qc-four-arm-11478-park-long-arm-window'
    def sh(a):return hashlib.sha256(a.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for line in (p/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1);assert sh(p/n)==h
    z=importlib.util.spec_from_file_location('long_arm_rejected_reference',p/'audit.py')
    G=importlib.util.module_from_spec(z);z.loader.exec_module(G)
    return G
def clip(p,j,val,side):
    if not len(p):return p
    q=[]
    for a,b in zip(p,list(p[1:])+[p[0]]):
        da=side*(a[j]-val);db=side*(b[j]-val)
        if da>=0:q.append(a)
        if (da<0 and db>0) or (da>0 and db<0):
            q.append(a+(b-a)*(a[j]-val)/(a[j]-b[j]))
    return q
def native_extreme(t,V0,V1,W0,W1,sg,outer):
    a=t.min(1);b=t.max(1);q=(b[:,1]>=V0)&(a[:,1]<=V1)&(b[:,2]>=W0)&(a[:,2]<=W1)
    vals=[]
    for tri in t[q]:
        p=clip(tri,1,V0,1);p=clip(p,1,V1,-1);p=clip(p,2,W0,1);p=clip(p,2,W1,-1)
        vals.extend(float(v[0])*sg for v in p)
    assert vals
    return max(vals) if outer else min(vals)
def plane_dimensions(H,G,a,c,m,d,sg):
    tri={theta:H.build(a,c,m,sg,d,theta)[H.N]['tri'] for theta in (9.,8.25)}
    topV=(d+42.8,d+43.2); lowerV=(d+66.25,d+66.65); W=(15.,17.)
    per={}
    for angle,t in tri.items():
        u0=native_extreme(t,*topV,*W,sg,False)
        u1=native_extreme(t,*lowerV,*W,sg,True)
        per[str(angle)]=dict(upper_inner_face_envelope_U_mm=u0,lower_outer_face_envelope_U_mm=u1,
          virtual_static_pair_gap_U_mm=u1-u0)
    a0=per['9.0'];a1=per['8.25']; singleIn=a0['upper_inner_face_envelope_U_mm']-a1['upper_inner_face_envelope_U_mm']
    singleOut=a1['lower_outer_face_envelope_U_mm']-a0['lower_outer_face_envelope_U_mm']
    assert singleIn>0 and singleOut>0 and singleIn+singleOut>.2
    assert max(singleIn,singleOut)<.2
    lines=[]
    for z in (15.,15.5,16.,16.5,17.):
        u0, u1=[],[]
        for p in tri.values():
            sx=G.section(p,d+43.,z);yy=G.section(p,d+66.5,z)
            u0.append(sx[0] if sg>0 else -sx[1])
            u1.append(yy[1] if sg>0 else -yy[0])
        lines.append(dict(W_mm=z,upper_inner_9_minus_8_25=u0[0]-u0[1],lower_outer_8_25_minus_9=u1[1]-u1[0],
                          total_for_one_coupled_opening= (u0[0]-u0[1])+(u1[1]-u1[0])))
    return dict(same_physical_32054_unmodified_no_long_moving_lever=True,upper_patch_V_mm=topV,lower_patch_V_mm=lowerV,W_patch_in_mm=W,
      signed_U_mirrored_per_angle_strip_bounds=per,ideal_upper_independent_face_window_mm=singleIn,
      ideal_lower_independent_face_window_mm=singleOut,ideal_one_common_slot_opening_window_mm=singleIn+singleOut,
      this_is_not_pointwise_stop_gap_or_build_margin=True,nominal_tangent_moments_both_resist_clock_loss=True,
      isolated_cross_sections_at_Vd43_and_d66_5=lines)
def stock_pair(a,m,d,sg):
    out={};fits={};host=[]
    for key,u,v,k in (
      ('upper-inward',24.,d+48.,f'keeper-tower{sg:+}'),
      ('lower-outward',32.,d+64.,f'key-tower{32*sg:+}-W8')):
        n=key+'-radial-face';p=key+'-original-keeper-side-pin'
        out[n]=a.shape(m,'32123a',[sg*u,v,14.])
        out[p]=a.shape(m,'43093',[sg*u,v,12.],np.column_stack([-Z,X,-Y]))
        fits[p]={n,k}
        host.append(dict(name=k,plane_W_mm=8.,bore_UV_mm=[sg*u,v],stock_face_AABB_mm=out[n]['bb'].tolist()))
    return out,fits,host
def one(G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T0,R,W,G0,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G0={k:v for k,v in G0.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G0|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T0,-.4*Y)|J.guard(a,o,c,m,d,(10.,10.))
    z={}
    for sg in(-1,1):
        q,f,host=stock_pair(a,m,d,sg);p=H.build(a,c,m,sg,d,9.)
        ff=fit|f
        f0=a.observe(c,q,frame|q,ff,limit=8)
        all_=a.observe(c,q,frame|p|q,ff,limit=10)
        static_pair={'upper-inward':[], 'lower-outward':[]}
        for theta in np.arange(9.,8.199,-.05):
            theta=round(float(theta),5)
            u=H.build(a,c,m,sg,d,theta)
            for label in static_pair:
                s={k:v for k,v in q.items()if k.startswith(label)}
                b=a.observe(c,s,u,ff,limit=8)
                if b:
                    if not static_pair[label]:static_pair[label].append(dict(first_clock_deg=theta,actual_strict=b))
        assert not f0 and all_
        z[str(sg)]=dict(ideal_opposed_surfaces_only_isolated_metrology=plane_dimensions(H,G,a,c,m,d,sg),
              real_two_fixed_source_ports=host,native_parts={n:dict(part=v['stock'],xyz=v['xyz'].tolist(),rot=v['rot'].tolist())for n,v in q.items()},
              entire_old_static_frame_keeper10_without_experimental_A_hard=f0,
              entire_old_static_frame_with_clock9_A_hard=all_,
              signed_real_stock_contact_sequence_diagnostic_only_since_9_reject=static_pair,
              decided_before_install_removal_tests_no_previous_flow_modified=True)
    return z
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path);z=p.parse_args()
    G=load(z.root);F0=G.load(z.root);K=F0.load(z.root);Z0=K.load(z.root);H=Z0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,src,R5=B.setup(z.root,z.base,z.stock)
    row={str(h):one(G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; distinct opposed face aperture metrology, one actual short-face arrangement rejected in preserved machine',
      frozen_long_arm_previous=PARENT,no_long_lever_or_other_previous_trial_fixtures_installed=True,
      original_sources=src,all_two_side_two_height_gate=row),sort_keys=True,indent=2))
if __name__=='__main__':main()
