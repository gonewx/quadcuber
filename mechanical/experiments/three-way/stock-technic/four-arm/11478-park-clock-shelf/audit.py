#!/usr/bin/env python3
"""One genuine noncoaxial anchored wheel shelf: A/B angle and reversible-service checks."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='e24453a73b9e5b93614d05f5332081f84d1ebdf613903eac19aad5839b98110b'
ROD='secondary-support-32073'
RIM='stationary-support-42610'
def load(root):
    s=root/'qc-four-arm-11478-park-offset-stop'
    def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sh(s/'SHA256SUMS')==PARENT
    for line in (s/'SHA256SUMS').read_text().splitlines():
        q,n=line.split('  ',1);assert q==sh(s/n)
    sp=importlib.util.spec_from_file_location('orthogonal_stop_with_old_clock_free',s/'audit.py')
    u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u)
    return u
def fixture(a,m,d,sg,rim_W=24.):
    u0,v0=sg*32,d+64
    c={ROD:a.shape(m,'32073',[u0,v0,20.],np.column_stack([Z,X,Y])),
       RIM:a.shape(m,'42610',[u0,v0,rim_W])}
    for w in (2.,38.):
        c[f'end-collar-{w}']=a.shape(m,'32123a',[u0,v0,w])
    if rim_W==24.:
        c['inboard-spacer']=a.shape(m,'3713',[u0,v0,16.])
    else:
        assert rim_W==20.
        c['inboard-spacer-14']=a.shape(m,'32123a',[u0,v0,14.])
        c['outboard-spacer-26']=a.shape(m,'32123a',[u0,v0,26.])
    bore=[f'key-tower{sg*32:+}-W8',f'key-tower{sg*32:+}-W32']
    return c,{ROD:set(c)|set(bore)},bore
def step(a,c,o,q,stat,fit,axis,max_,delta):
    qfirst=None
    for i in range(round(max_/delta)+1):
        pos=round(i*delta,6);p=o.moved(q,pos*axis)
        hits=a.observe(c,p,stat|p,fit,limit=4)
        if hits:
            qfirst=dict(offset_mm=pos,hard=hits);break
    return dict(step_mm=delta,last_sample_if_clear=max_,first=qfirst)
def base_stops(H,a,c,m,d,sg,frame,ff,CX):
    out=[]
    for i in range(181):
        q=round(9.-i*.05,5)
        p=H.build(a,c,m,sg,d,q);payload=frame|p|CX
        bad=a.observe(c,p,payload,ff,limit=5)
        if bad:out.append(dict(clock_deg=q,strict=bad));break
    return out
def run_one(H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,Tray,R,W,G,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    R0=R|G|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(Tray,-.4*Y)
    out={}
    for sg in(-1,1):
        t=f'{sg:+}:'
        def r(theta):
            return {n:p for n,p in J.guard(a,o,c,m,d,(theta,theta)).items()if n.startswith(t)}
        inactive={n:p for n,p in J.guard(a,o,c,m,d,(10.,10.)).items()if not n.startswith(t)}
        fixed=R0|inactive
        at10=fixed|r(10.)
        phase9=H.build(a,c,m,sg,d,9.)
        f9=fit|{H.K:{H.P,f'key-tower{sg*32:+}-W8'},H.N:{H.P}}
        data=[]
        for w in (24.,20.):
            parts,joints,bores=fixture(a,m,d,sg,w)
            # Two intended radial shaft journals are excluded from incidental rigid mesh
            # cuts but their axes and all independent occupants are explicitly recorded.
            f=f9|joints
            b=a.observe(c,parts,at10|phase9|parts,f,limit=7)
            data.append(dict(stock_axial_center_W=w,parts={k:dict(part=u['stock'],xyz=u['xyz'].tolist(),rot=u['rot'].tolist())for k,u in parts.items()},
              independently_located_original_anchor_bores=bores,mask_only_candidate_axle_to_axial_bores_or_sleeves=sorted(joints[ROD]-{ROD}),
              new_parts_against_preserved_frame_clock9_keeper10_strict=b))
        B24,bj,_=fixture(a,m,d,sg);f=f9|bj
        # After stop assembly is lifted out of the field, does this true new shelf
        # itself prevent the old keeper from reaching or leaving commanded park?
        close={}
        for label,addon in [('A_original_no_shelf',{}),('B_W24_shelf',B24)]:
            arr=[]
            for x in np.arange(-90.,10.001,.25):
                turn=r(float(x))
                hard=a.observe(c,turn,fixed|turn|addon,f,limit=4)
                if hard:arr.append(dict(angle_deg=float(x),hard=hard));break
            close[label]=dict(phase_stop_removed_service_precondition=True,
              no_actual_keeper_actuation=True,first=arr)
        qstop={k:v for k,v in phase9.items()if not k==H.K}
        axs={H.K:phase9[H.K]}
        modes={}
        for tag,bz in [('A_original_no_shelf',{}),('B_W24_shelf',B24)]:
            ret={}
            ret['first_decrease_clock_hard_9_to_0']=base_stops(H,a,c,m,d,sg,at10,f,bz)
            ret['primary_43093_withdraw_minus_W_holding_its_body']=step(a,c,o,axs,at10|qstop|bz,f,-Z,32.,.2)
            ret['primary_stop_body_down_after_primary_43093_removed']=step(a,c,o,qstop,at10|bz,f,Y,32.,.5)
            ret['old_keeper_close_path_after_stop_is_removed']=close[tag]
            modes[tag]=ret
        # B's own service: removal of both collars first; compare independent unseating
        # and withdrawal with the rim/inner spacer held, no imaginary disassembly order.
        bmove={}
        hold={k:p for k,p in B24.items()if k not in (ROD,'end-collar-2.0','end-collar-38.0')}
        bbase=at10|phase9
        for name,ax in (('end-collar-2.0',-Z),('end-collar-38.0',Z)):
            bmove[name]=step(a,c,o,{name:B24[name]},bbase|{k:p for k,p in B24.items()if k!=name},f,ax,24.,.5)
        bmove['5L_axle_minus_W_after_two_caps_removed']=step(a,c,o,{ROD:B24[ROD]},bbase|hold,f,-Z,40.,.5)
        bmove['5L_axle_plus_W_after_two_caps_removed']=step(a,c,o,{ROD:B24[ROD]},bbase|hold,f,Z,40.,.5)
        for label,ax in (('holders_down_after_rod_removed',Y),('holders_up_after_rod_removed',-Y)):
            bmove[label]=step(a,c,o,hold,bbase,f,ax,24.,.5)
        out[str(sg)]=dict(real_new_spindle_origin_UVW=[sg*32,d+64,20.],
            non_coaxial_offset_positive_V_from_A_spindle_mm=8.,
            no_friction_counted_and_stock_end_bush_anti_walk_not_load_certified=True,
            real_packing_cases=data,
            A_B_9_deg_fit_and_fallback_and_original_service=modes, B_own_candidate_service=bmove)
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--base',type=Path);ap.add_argument('--stock',type=Path);z=ap.parse_args()
    H=load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,F,R5=B.setup(z.root,z.base,z.stock)
    res={str(h):run_one(H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; only one distinct real secondary shelf design tested against the mechanically incomplete A',
      fingerprinted_parent=PARENT,remaining_prior_inputs=F,no_lower_rail_preserved_frame_and_keys=True,
      tested_native_packing_AB=res),sort_keys=True,indent=2))
if __name__=='__main__':main()
