#!/usr/bin/env python3
"""Native pull pin indexes only the keyed clock plate, not the original keeper tail."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='f3cc7d150e94db861b943001835b53c85fcfe05d4cbf57b4b6a17765800991ec'
MAIN='short-shouldered-key-24316';CLIP='plate-stack-32123a';TAB='two-native-cross-holes-41677'
LOCK='independent-removable-43093'
def load(root):
    p=root/'qc-four-arm-11478-park-single-side-nose'
    def sh(x):return hashlib.sha256(x.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(p/n)==h
    sp=importlib.util.spec_from_file_location('previous_lateral_nose_false_lock',p/'audit.py')
    q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q);return q
def plate(H,a,c,m,d,sg,theta):
    p=H.build(a,c,m,sg,d,theta)
    del p[H.K] # Replace only the preceding experimental axle-pin. No original member removed.
    rz=c.F.rz(sg*float(theta));y=d+56.;u=32.*sg
    p[MAIN]=a.shape(m,'24316',[u,y,15.2],rz@np.column_stack([-Z,X,-Y]))
    p[CLIP]=a.shape(m,'32123a',[u,y,26.],rz)
    p[TAB]=a.shape(m,'41677',[u,y,22.],rz@np.column_stack([X,-Z,Y]))
    return p
def path(a,c,o,N,frame,fit,dir):
    events=[]
    for k in range(161):
        q=round(float(k*.2),6);p=o.moved(N,q*dir)
        r=a.observe(c,p,frame|p,fit,limit=8)
        if r:events.append(dict(axial_offset_mm=q,hard=r))
    return dict(samples=161,step_mm=.2,first_from_seated=events[:1],first_from_32mm_external_position=events[-1:],
      independent_reverse_same_path_samples_assessment='unintended hard'if events else 'sampled clear',
      number_of_intersecting_samples=len(events))
def one(X0,D,G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,Tray,R,W,G0,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G0={k:v for k,v in G0.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    fixed=R|G0|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(Tray,-.4*Y)|J.guard(a,o,c,m,d,(10.,10.))
    out={}
    for sg in(-1,1):
        opposite={k+'_opposite':v for k,v in H.build(a,c,m,-sg,d,9.).items()}
        mount=fit|{H.N:{H.P},H.N+'_opposite':{H.P+'_opposite'},H.K+'_opposite':{H.P+'_opposite',f'key-tower{-32*sg:+}-W8'},
           MAIN:{H.P,TAB,CLIP,f'key-tower{32*sg:+}-W8'}}
        old=fixed|opposite
        bare9=plate(H,a,c,m,d,sg,9.)
        bare0=plate(H,a,c,m,d,sg,0.)
        outer=f'key-tower{32*sg:+}-W32'
        pin={LOCK:a.shape(m,'43093',[32.*sg,d+64,28.],np.column_stack([Z,X,Y]))}
        no_false={LOCK:{outer}}; intended_zero={LOCK:{outer,TAB}}
        bare9bad=a.observe(c,bare9,old|bare9,mount,limit=9)
        bare0bad=a.observe(c,bare0,old|bare0,mount,limit=9)
        bad9=a.observe(c,pin,old|bare9|pin,mount|no_false,limit=9)
        b0raw=a.observe(c,pin,old|bare0|pin,mount|no_false,limit=9)
        b0=a.observe(c,pin,old|bare0|pin,mount|intended_zero,limit=9)
        assert not bare9bad and bad9 and not b0
        # Exact transformed true eye centers. Not a substitute for the sections/triangles below.
        rawcenter=np.array([32.*sg,d+64.,22.])
        ctr={}
        sweep=[]
        for v in np.arange(9.,8.249,-.05):
            theta=round(float(v),5)
            theta0=plate(H,a,c,m,d,sg,theta)
            bare=a.observe(c,theta0,old|theta0,mount,limit=9)
            m0=a.observe(c,pin,old|theta0|pin,mount|no_false,limit=9)
            absent=a.observe(c,{TAB:theta0[TAB]},pin,{},limit=5)
            sweep.append(dict(clock_deg=theta,
              rotating_without_index_pin_full_geometry_hard=bare,full_pin_seated_with_no_phantom_bore_fit=m0,
              independent_short_pin_to_real_key_plate=absent))
        for v in(9.,8.25,0.):
            rz=c.F.rz(sg*v)
            actual=np.array([sg*32.,d+56.,22.])+rz@(8.*Y)
            ctr[str(v)]={'real_tab_outer_eye_UVW_mm':actual.tolist(),
               'fixed_outer_real_W_bore_UV_mm':rawcenter[:2].tolist(),
               'radial_coax_error_mm':float(np.linalg.norm((actual-rawcenter)[:2]))}
        paths={}
        for theta,ph,joins in [(9.,bare9,no_false),(0.,bare0,intended_zero)]:
            paths[str(theta)]={label:path(a,c,o,pin,old|ph,mount|joins,direction)for label,direction in [('minus_W',-Z),('plus_W',Z)]}
        falsehold={}
        for sign in(-1,1):
            for vv in np.arange(.05,2.001,.05):
                q=plate(H,a,c,m,d,sg,sign*float(vv))
                h0=a.observe(c,{TAB:q[TAB]},pin,{},limit=5)
                if h0:
                    falsehold[str(sign)]=dict(first_clock_deg=round(sign*float(vv),5),hard=h0);break
            else:falsehold[str(sign)]=None
        spec=pin[LOCK]['bb'][0,2]; bte=float(bare9[TAB]['bb'][1,2])
        out[str(sg)]=dict(nominal_only_center_comparison=ctr,real_fixed_bore_name=outer,
            proposed_native_clock_plate_parts={n:dict(part=q['stock'],xyz=q['xyz'].tolist(),rot=q['rot'].tolist(),bounds=q['bb'].tolist())for n,q in bare9.items()},
            nominal_near_tip_reaches_inside_4mm_plate_by_mm=bte-spec,
            raw_selected_index_pin_real_native_part='43093.dat',
            index_pin_real_nominal_station_9_unmasked_against_the_nonmatching_moving_eye=bad9,
            installed_revision_without_index_pin_at_9_hard=bare9bad,
            installed_revision_without_index_pin_at_0_hard=bare0bad,
            wrong_clock0_without_masking_native_clip_and_plate_elastic_pair=b0raw,
            wrong_clock0_only_intended_mate_allowed_hard=b0,
            diagonal_turn_from_9_to_8_25_actual_pin_state=sweep,
            same_native_service_axis_two_way_both_phases_paths=paths,
            carried_wrong_0_index_sensitivity_real_pin_to_tab_not_ready_for_machine=falsehold)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path);z=p.parse_args()
    X0=load(z.root);D=X0.load(z.root);G=D.load(z.root);F0=G.load(z.root);K=F0.load(z.root);Z0=K.load(z.root);H=Z0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,src,R5=B.setup(z.root,z.base,z.stock)
    values={str(h):one(X0,D,G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; removable same-axis 43093 on an 8 mm true index radius certifies the wrong phase, not working 9 degrees',
      previous_rejected_side_nose_is_provenance_only=PARENT,native_sources=src,no_orig_parts_removed_and_no_keeper_tail_force=True,
      frame_matrix=values),sort_keys=True,indent=2))
if __name__=='__main__':main()
