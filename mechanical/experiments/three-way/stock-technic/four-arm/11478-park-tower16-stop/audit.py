#!/usr/bin/env python3
"""Alternate true old tower, native two-point L support and independent contact tip."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='bcd7a0feca36554fabb1e0a7d2e79c42ed9a55f913739bb5b23a9f78b92485ad'
LBR='thin-root-L-32056'; P1='main-tower-root-43093'; P2='second-tower-root-32002'
TIP='local-W-axis-stop-face-42610'; K='stop-holder-43093'
def load(root):
    p=root/'qc-four-arm-11478-park-clock-shelf'
    def sh(x):return hashlib.sha256(x.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(p/n)==h
    sp=importlib.util.spec_from_file_location('previous_rejected_clock_shelf_reference',p/'audit.py')
    n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
    return n
def native(a,m,d,sg):
    y=d+72; u=16*sg
    l=np.column_stack([sg*X,-sg*Z,Y]);f=np.column_stack([Z,sg*X,sg*Y]);b=np.column_stack([-Z,sg*X,-sg*Y])
    return {LBR:a.shape(m,'32056',[u,y,18.],l),
            P1:a.shape(m,'43093',[u,y,20.],f),
            P2:a.shape(m,'32002',[u,y+8,20.],b),
            K:a.shape(m,'43093',[sg*24,y,16.],f),
            TIP:a.shape(m,'42610',[sg*24,y,12.])}
def along(a,c,o,H,scene,fit,direction,limit=32.,step=.5):
    n=round(limit/step)+1
    failed=[]
    for i in range(n):
        p=round(float(i*step),6);q=o.moved(H,p*direction)
        x=a.observe(c,q,scene|q,fit,limit=5)
        if x:failed.append(dict(at_offset_mm=p,strict=x))
    return dict(sample_step_mm=step,samples=n,first_from_seated=failed[:1],first_from_outside=failed[-1:],
        hard_samples=len(failed))
def one(Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,Tray,R,W,G,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(Tray,-.4*Y)
    out={}
    for sg in(-1,1):
        n=f'{sg:+}:'; original_root=f'tower{16*sg},24'
        x=H.build(a,c,m,sg,d,9.)
        pre=fit|{H.K:{H.P,f'key-tower{sg*32:+}-W8'},H.N:{H.P}}
        ff=pre|{P1:{LBR,original_root},P2:{LBR,original_root},K:{LBR,TIP}}
        full=native(a,m,d,sg)
        y0=frame[original_root]['xyz'][1]
        # Actual native W-facing bore centres along the original 5L tower.
        native_true=[float(y0+w)for w in(-16.,-8.,0.,8.,16.)]
        actual_candidate=[float(full[k]['xyz'][1])for k in(P1,P2)]
        assert all(y in native_true for y in actual_candidate)
        park=J.guard(a,o,c,m,d,(10.,10.))
        static=frame|park|x
        caps=[]; poses={}; ordered={}
        for k in(LBR,P1,P2,K,TIP):
            q={k:full[k]}
            w=a.observe(c,q,static|poses|q,ff,limit=8)
            local_axes=[('-W',-Z),('+W',Z)] if k!=LBR else [('-W',-Z),('+W',Z),('down',Y),('up',-Y),('outward_U',sg*X),('inward_U',-sg*X)]
            ordered[k]=dict(first_seated_interference_with_prior_stage_present=w,
                sampled_same_part_move_if_previous_components_held={r:along(a,c,o,q,static|poses,ff,axis)for r,axis in local_axes})
            poses|=q
        bare={k:full[k]for k in(LBR,P1,P2)}
        onlyfirst={k:full[k]for k in(LBR,P1)}
        bfull=a.observe(c,full,static|full,ff,limit=14)
        bb=a.observe(c,bare,static|bare,ff,limit=12)
        closed={}
        for tag,env in (('A_stop_removed_and_no_new_support',frame),('bare_new_support_without_A_or_tip',frame|bare)):
            z=[]
            for th in np.arange(-90.,10.001,.25):
                g=J.guard(a,o,c,m,d,(float(th),float(th)))
                actor={k:v for k,v in g.items()if k.startswith(n)}
                ww=a.observe(c,actor,env|actor,ff,limit=5)
                if ww:z=[dict(at_keeper_angle_deg=float(th),strict=ww)];break
            closed[tag]=z
        clock={}
        for tag,Bs in (('bare_support',bare),('full_support_rejected_at_nominal',full)):
            for ti in np.arange(8.95,8.199,-.05):
                p=H.build(a,c,m,sg,d,float(ti))
                ww=a.observe(c,Bs,p,ff,limit=4)
                if ww:clock[tag]=dict(at_clock_deg=round(float(ti),5),strict=ww);break
            else:clock[tag]=None
        aout={k:p for k,p in x.items()if k!=H.K}
        down={}
        for tag,args in (('A',{}),('A_with_bare_B',bare),('A_with_full_B_rejected',full)):
            down[tag]=along(a,c,o,aout,frame|park|args,ff,Y)
        out[str(sg)]=dict(native_original_tower=original_root,native_original_hole_V_positions=native_true,
             measured_target_two_host_bore_V_positions=actual_candidate,
             candidate_W_support_positions={k:dict(part=p['stock'],center=p['xyz'].tolist(),rot=p['rot'].tolist())for k,p in full.items()},
             exact9_and_keeper10_original_frame_all_parts_preserved_bare_support_hard=bb,
             exact9_and_keeper10_original_frame_all_parts_preserved_full_B_hard=bfull,
             closing_401_samples_without_offset_stop_and_with_or_without_bare_support=closed,
             clock_9_to_8_2_first_sample_only_if_static_clean_can_be_a_useful_stop=clock,
             ordered_individual_access_while_parts_independently_held=ordered,
             A_down_exit_after_pin_draw_countercheck=down)
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--base',type=Path);ap.add_argument('--stock',type=Path);z=ap.parse_args()
    Z0=load(z.root);H=Z0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,nat,R5=B.setup(z.root,z.base,z.stock)
    result={str(h):one(Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; actual alternative tower assembly failed before its nose can provide rotation arrest',
      frozen_prior=PARENT,exact_remaining_native_sources=nat,no_prev_clock_shelf_or_lower_rail_or_missing_old_mesh=True,
      tested_alternate_tower_candidate=result),sort_keys=True,indent=2))
if __name__=='__main__':main()
