#!/usr/bin/env python3
"""Original lower paired roots plus true OEM shoulder: continuous opening-clock reject."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='5ef28af82a85b9bc3b28bf04a9f90061b5f288eb38a80aef78d9f774322b39c0'
def load(root):
    p=root/'qc-four-arm-11478-park-tower16-stop'
    def sh(a):return hashlib.sha256(a.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(p/n)==h
    s=importlib.util.spec_from_file_location('prior_distinct_32316_tower_negative',p/'audit.py')
    n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
    return n
def make(a,o,s,m,d):
    V=np.column_stack([Y,-X,Z]);S=np.column_stack([-Y,X,Z])
    c={'lower_pair_32524':a.shape(m,'32524',[0.,120.,16.],s.BM),
       'upper_pair_32524':a.shape(m,'32524',[0.,112.,16.],s.BM)}
    f={};p0=d+68.
    for sg in(-1,1):
        t=f'{sg:+}:'
        rootpin=t+'fixed_vertical_6558';cap=t+'sole_24316_top_stop'
        c[rootpin]=a.shape(m,'6558',[16.*sg,120.,16.],V)
        c[cap]=a.shape(m,'24316',[24.*sg,p0+11.2,16.],S)
        f[rootpin]={'lower_pair_32524','upper_pair_32524',f'under-eye-U{16*sg:+}'}
        f[cap]={'lower_pair_32524','upper_pair_32524'}
        if d==20.:
            P=((t+'native_top_bearing','3713',92.,o.SP),(t+'native_middle_bearing','3713',100.,o.SP),
               (t+'native_lower_spacer','32123a',106.,o.SP))
        else:
            assert d==32.
            P=((t+'native_top_bearing','3713',104.,o.SP),)
        for n,part,v,rot in P:
            c[n]=a.shape(m,part,[24.*sg,v,16.],rot)
            f[cap].add(n)
    return c,f
def v_max_entire_rotated_mesh(parts,sg,d,lo,hi):
    """Exact V projection over a continuous angular interval from native vertices."""
    q0=np.deg2rad(lo);q1=np.deg2rad(hi);pivot=np.array([32.*sg,d+56.,16.])
    rows={}
    for k,p in parts.items():
        X=(p['tri'].reshape(-1,3)-pivot)
        a=sg*X[:,0]; b=X[:,1]
        sample0=a*np.sin(q0)+b*np.cos(q0)
        sample1=a*np.sin(q1)+b*np.cos(q1)
        poss=[float(sample0.max()),float(sample1.max())]
        t=np.arctan2(a,b)
        for n in(-2,-1,0,1,2):
            t0=t+n*np.pi;q=(t0>=q0)&(t0<=q1)
            if np.any(q):poss.append(float((a[q]*np.sin(t0[q])+b[q]*np.cos(t0[q])).max()))
        rows[k]=pivot[1]+max(poss)
    return rows
def one(K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,Tray,R,W,G,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    old=R|G|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(Tray,-.4*Y)|J.guard(a,o,c,m,d,(10.,10.))
    c0,f=make(a,o,s,m,d)
    A9m={k+'_neg':v for k,v in H.build(a,c,m,-1,d,9.).items()}
    A9p={k+'_pos':v for k,v in H.build(a,c,m,1,d,9.).items()}
    FF=fit|f
    for side,tag in [(-1,'neg'),(1,'pos')]:
        FF[H.K+'_'+tag]={H.P+'_'+tag,f'key-tower{side*32:+}-W8'}
        FF[H.N+'_'+tag]={H.P+'_'+tag}
    static=a.observe(c,c0,old|A9m|A9p|c0,FF,limit=14)
    assert not static
    low=min(float(q['bb'][0,1])for q in c0.values())
    o0={}
    for sg in(-1,1):
        tag=f'{sg:+}:'
        ref=H.build(a,c,m,sg,d,0.)
        ranges=v_max_entire_rotated_mesh(ref,sg,d,8.25,9.)
        topglob=max(ranges.values())
        hits=[]
        for phi in np.arange(9.,-.001,-.05):
            phi=round(float(phi),5)
            phased=H.build(a,c,m,sg,d,phi)
            r=a.observe(c,c0,phased,{},limit=5)
            if r:
                hits.append(dict(first_sample_deg=phi,strict_triangles=r))
                break
        assert low>topglob and hits and hits[0]['first_sample_deg']<8.25
        cap=c0[tag+'sole_24316_top_stop'];skt=c0[tag+'native_top_bearing']
        q025=a.local_face(c,cap['tri'],skt['tri'],d+68.)
        assert q025>0
        o0[str(sg)]=dict(support_clock_gate_interval=[8.25,9.],
            continuous_rotating_A_native_max_per_part_V_mm=ranges,
            all_parts_B_min_V_mm=low,proved_separating_V_slab_margin_mm=low-topglob,
            separate_native_first_hard_below_gate=hits,stock_24316_true_planar_stop_shoulder_patch_mm2=q025,
            ldraw_stock_pin_nose_native_V_axis_location=cap['xyz'].tolist(),
            nominal_planar_V_window_for_clear_at9_and_any_capture_by8_25=[max(v_max_entire_rotated_mesh(ref,sg,d,9.,9.).values()),topglob],
            stock_pin_body_end_in_lower_V_direction_mm=float(cap['bb'][1,1]),
            all_parts_A_kept_no_old_tower_pin_borrow=True)
    isolated={}
    if d==20.:
        # Diagnose the early 62462 draft at the nominal inner shoulder: native
        # entry recess is as wide as the flange. It is NOT assembled in this build.
        alt=a.shape(m,'62462',[24.,d+76.,16.],np.column_stack([Y,-X,Z]))
        cap0=c0['+1:sole_24316_top_stop']
        trial2=o.moved({'+1:sole_24316_top_stop':cap0},.8*Y)['+1:sole_24316_top_stop']
        isolated=dict(nominal_sink_by_native_counterbore_mm=.8,actual_entry_plane_area_mm2=a.local_face(c,cap0['tri'],alt['tri'],d+68.),
           fully_seated_inner_plane_area_mm2=a.local_face(c,trial2['tri'],alt['tri'],d+68.8),not_in_assembled_candidate=True)
        assert isolated['actual_entry_plane_area_mm2']==0 and isolated['fully_seated_inner_plane_area_mm2']>0
    return dict(unused_draft_round_62462_countersink_witness=isolated,old_under_eye_sha_link_names=['under-eye-U-16','under-eye-U+16'],actual_true_floor_bore_axes_V=[
        [-16.,128.,16.],[16.,128.,16.]],
        new_parts={n:dict(part=v['stock'],origin=v['xyz'].tolist(),rot=v['rot'].tolist(),bounds=v['bb'].tolist())
                   for n,v in c0.items()},frozen_original_old_frame_at_A9_keeper10_interference=static,
        no_service_attempt_after_angular_gate_reject=True,frame_signed=o0)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--base',type=Path);ap.add_argument('--stock',type=Path);z=ap.parse_args()
    K=load(z.root);Z0=K.load(z.root);H=Z0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,src,R5=B.setup(z.root,z.base,z.stock)
    pos={str(h):one(K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; two-height clear stationary underframe, continuously too low over 9→8.25 clock',
      frozen_previous=PARENT,underframe_with_no_removed_parts_and_no_old_added_lower_rail=True,native_fingerprints=src,
      verified_native_projection_and_optional_below_gate_mesh_witness=pos),sort_keys=True,indent=2))
if __name__=='__main__':main()
