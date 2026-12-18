#!/usr/bin/env python3
"""One real 6536 stop body separate from the independently withdrawable W pusher."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='1b02903be9e34c80ad8bbe12f7a5c8798344a6904b6f8c69f670208702b203e2'
P='carry-6536-fork-body';K='drive-43093-physical-axle-pin'
def load(root):
    d=root/'qc-four-arm-11478-park-direct-lock'
    def sh(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    assert sh(d/'SHA256SUMS')==PARENT
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ',1);assert sh(d/n)==h
    z=importlib.util.spec_from_file_location('parent_park_direct',d/'audit.py')
    a=importlib.util.module_from_spec(z);z.loader.exec_module(a)
    return a
def phase(a,c,m,d,sg,radclock):
    rz=c.F.rz(sg*float(radclock))
    return {P:a.shape(m,'6536',[sg*24,d+48,16.],rz@np.column_stack([-Z,-Y,-X])),
            K:a.shape(m,'43093',[sg*24,d+48,12.],rz@np.column_stack([-Z,X,-Y]))}
def scan(A,a,c,o,Q,scene,fit):
    return A.motion(a,c,o,Q,scene,fit)
def check(A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T,R,W,G,N,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G|N|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T,-.4*Y)
    out={}
    for sg in(-1,1):
        host=f'keeper-tower{sg:+}';label=f'{sg:+}:'
        join=fit|{K:{host,P}}
        def rocker(t):
            return {k:v for k,v in J.guard(a,o,c,m,d,(t,t)).items()if k.startswith(label)}
        other={k:v for k,v in J.guard(a,o,c,m,d,(10.,10.)).items()if not k.startswith(label)}
        fixed=frame|other
        angles={float(z):rocker(float(z)) for z in np.arange(-90.,14.751,.25)}
        asn=[]
        # Existing round root admits posable aiming; no independent angular base has been provided.
        # Probe ordinary axle clocks and a narrowly sampled transition near first observed one-sign stop.
        for th in sorted(set(np.arange(0.,360.,45.))|set(np.arange(84.,90.001,.25))):
            H=phase(a,c,m,d,sg,th)
            static=a.observe(c,H,fixed|angles[10.]|H,join,limit=4); signed={}
            if not static:
                for sign,ls in ((-1,np.arange(9.75,6.249,-.25)),(1,np.arange(10.25,14.751,.25))):
                    for z in ls:
                        ints=a.observe(c,{P:H[P]},angles[float(z)],{},limit=2)
                        if ints:
                            signed[str(sign)]={'first_angle_relative_sg_deg':float(z),'hard':ints};break
            asn.append(dict(physical_signed_adapter_clock_deg=float(sg*th),clashes_at_park_10=static,fixture_only_signed_keeper_contact=signed))
        hp=phase(a,c,m,d,sg,87.);bes={P:hp[P]};pin={K:hp[K]}
        baseline=a.observe(c,hp,fixed|angles[10.]|hp,join,limit=8)
        # 1: Adapter held by an unspecified fixture for this independent pin geometry probe.
        # 2: Rigid body real keeper release if the adapter stays stationary (pin is then absent).
        # 3: Attempt axial body move at current 10 or real -90. Do not infer reach after step 2 if blocked.
        pin_motion=scan(A,a,c,o,pin,fixed|angles[10.]|bes,join)
        withdraw={}
        for phi in(10.,-90.):
            withdraw[str(phi)]=scan(A,a,c,o,bes,fixed|angles[phi],fit)
        any_open=[]
        for deg in np.arange(10.,-90.001,-.25):
            hits=a.observe(c,angles[float(deg)],fixed|bes,fit,limit=4)
            if hits:any_open.append(dict(keeper_angle_relative_sg_deg=float(deg),hard=hits))
        forward_clear=[]
        for deg in np.arange(10.,14.751,.25):
            hits=a.observe(c,bes,angles[float(deg)],{},limit=4)
            if hits:forward_clear.append(dict(keeper_angle_relative_sg_deg=float(deg),hard=hits))
        # The stop body's W stroke is mechanically independent; after drawing its 43093,
        # only one short, temporarily held clearance segment is considered. Contact gap is
        # an axial projection, not evidence of a guide or a torque reaction.
        axial_clear_then_open={}
        for slide in (7.8,8.,8.2,8.4,8.6):
            shifted=o.moved(bes,slide*Z)
            initial=a.observe(c,shifted,fixed|angles[10.],fit,limit=5)
            gh=float(shifted[P]['bb'][0,2]-angles[10.][label+'parkkeeper']['bb'][1,2])
            swept=None
            if not initial:
                swept=[]
                for deg in np.arange(10.,-90.001,-.25):
                    witness=a.observe(c,angles[float(deg)],fixed|shifted,fit,limit=4)
                    if witness:
                        swept=[dict(keeper_angle_relative_sg_deg=float(deg),hard=witness)];break
            axial_clear_then_open[str(slide)]=dict(initial_10_hard=initial,nominal_projected_axial_gap_mm=gh,
                keeper_first_hard_along_401_spots_if_initial_clear=swept)
        branch={}
        slide=8.2
        if not axial_clear_then_open[str(slide)]['initial_10_hard'] and axial_clear_then_open[str(slide)]['keeper_first_hard_along_401_spots_if_initial_clear']==[]:
            parked=o.moved(bes,slide*Z)
            for side_label,uv in (('outward_U',sg*X),('inward_U',-sg*X),('up_minus_V',-Y),('down_plus_V',Y)):
                for pos in np.arange(0.,32.001,.5):
                    q=o.moved(parked,float(pos)*uv)
                    hard=a.observe(c,q,fixed|angles[-90.],fit,limit=5)
                    if hard:
                        branch[side_label]=dict(first_offset_mm=float(pos),hard=hard)
                        break
                else:branch[side_label]=None
        out[str(sg)]=dict(separate_native_geometries_and_witnesses={
            'fixed_true_host':host,'shaft_centre_UVW':hp[K]['xyz'].tolist(),'pad_root_UVW':hp[P]['xyz'].tolist(),
            'native_6536_angled_position_no_geometry_proxy':hp[P]['rot'].tolist(),
            'retention_hardware_torque_anchor_missing':True,'no_round_bore_friction_counted':True,
            'candidate_join_expected_bores_masked_for_approach':[sorted(x)for x in join.values()if P in x]},
            prescribed_adapter_clock_screen=asn,
            at_87_aim_park_unexpected_hard=baseline,at_87_independent_W_pin_remove=pin_motion,
            at_87_without_pin_try_to_open_keeper=dict(samples=401,first=any_open[:1],last=any_open[-1:],hard_samples=len(any_open)),
            at_87_close_sign_physical_contact=dict(first=forward_clear[:1],hard_samples=len(forward_clear)),
            body_only_W_path_at_park_and_open_hypotheses=withdraw,
            intermediate_plus_W_then_keeper_open_without_pushshaft=axial_clear_then_open,
            after_plus_W8_2_and_keeper_open_orthogonal_body_exit_held_checks_0_5mm=branch)
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--base',type=Path);ap.add_argument('--stock',type=Path);z=ap.parse_args()
    A=load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,H,R5=B.setup(z.root,z.base,z.stock)
    de={str(h):check(A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d) for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; one-sign physical contact does not close a bidirectional angular lock or a service sequence',
         parent=PARENT,native_asset_fingerprints=H,lower_rail_and_any_drive_not_used=True,
         original_full_frame_24316_and_short_43857_kept=True,frames=de),indent=2,sort_keys=True))
if __name__=='__main__':main()
