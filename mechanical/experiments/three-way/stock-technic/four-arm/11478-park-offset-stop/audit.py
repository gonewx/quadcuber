#!/usr/bin/env python3
"""Native 32054 shoulder and offset real stationary root, not a completed angular latch."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='3866db913dd9c9d5b51ed4d4e877360228e4a67439103f33f95f4e05ae0a23f9'
K='static-carrier-pin-43093'; P='fixed-offset-block-6536'; N='vertical-orthogonal-column-32054'
def load(root):
    s=root/'qc-four-arm-11478-park-opening-rim'
    def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    assert sh(s/'SHA256SUMS')==PARENT
    for row in (s/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(s/n)==h
    z=importlib.util.spec_from_file_location('opening_side_rejected_rim_parent',s/'audit.py')
    p=importlib.util.module_from_spec(z);z.loader.exec_module(p)
    return p
def build(a,c,m,side,d,deg):
    circ=c.F.rz(side*float(deg))
    origin=np.array([side*32,d+56,16.])
    return {P:a.shape(m,'6536',origin,circ@np.column_stack([Z,-side*X,-side*Y])),
            K:a.shape(m,'43093',origin-4*Z,circ@np.column_stack([-Z,X,-Y])),
            N:a.shape(m,'32054',origin+circ@(-8*side*X),circ@np.column_stack([Y,X,-Z]))}
def first(a,c,small,bank,mode):
    vals=np.arange(9.95,6.249,-.05) if mode=='opening' else np.arange(10.05,14.751,.05)
    for th in vals:
        th=round(float(th),5)
        hit=a.observe(c,small,bank[th],{},limit=3)
        if hit:return dict(at_deg=th,hard=hit)
    return None
def shift_test(a,c,o,moving,frame,fit,axis,step,Nframes):
    bad=[]
    for i in range(Nframes):
        dist=round(i*step,6);h=o.moved(moving,float(dist)*axis)
        g=a.observe(c,h,frame|h,fit,limit=4)
        if g:bad.append(dict(offset_mm=dist,hard=g))
    return dict(step_mm=step,samples=Nframes,first_from_seat=bad[:1],first_from_outer_endpoint=list(reversed(bad))[:1],hard_samples=len(bad))
def one(PR,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T,R,W,G,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:x for k,x in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T,-.4*Y)
    out={}
    for sg in(-1,1):
        label=f'{sg:+}:'; host=f'key-tower{32*sg:+}-W8'
        perm=fit|{K:{P,host},N:{P}}
        bank={}
        for v in np.arange(6.25,14.751,.05):
            v=round(float(v),5);bank[v]={n:p for n,p in J.guard(a,o,c,m,d,(v,v)).items()if n.startswith(label)}
        opp={n:p for n,p in J.guard(a,o,c,m,d,(10.,10.)).items()if not n.startswith(label)}
        fixed=frame|opp|bank[10.]
        cs=[]
        for th in [0.,*np.arange(7.5,10.001,.25)]:
            v=build(a,c,m,sg,d,th)
            ints=a.observe(c,v,fixed|v,perm,limit=5)
            e={'native_mount_clock_around_W_deg':sg*float(th),'at_keeper_10_deg_actual_full_machine_hard':ints}
            if not ints:
                e['isolated_native_collar_touches']={p:first(a,c,{N:v[N]},bank,p)for p in ('opening','closing')}
            cs.append(e)
        exact=build(a,c,m,sg,d,9.)
        pin={K:exact[K]};head={P:exact[P],N:exact[N]}
        # Rotate the round fixture towards load-opening fallback. Intended fitting pairs masked,
        # not any fixed adjacent frame. 6536 not the old eccentric hinged-keeper candidate.
        slip=[]
        for th in np.arange(9.,-.001,-.25):
            v=build(a,c,m,sg,d,th);w=a.observe(c,v,fixed|v,perm,limit=5)
            if w:slip.append(dict(clock_deg=sg*float(th),first=w))
        bore=np.array([sg*32,d+56,16.])
        Rz=c.F.rz(sg*9.)
        tf=lambda part:(part['tri']-bore)@Rz+bore
        shoulder_face=a.local_face(c,tf(exact[N]),tf(exact[P]),d+52.)
        native40490_index=host
        corridors={'mount_pin_from_minus_W_independent_held_body':shift_test(a,c,o,pin,fixed|head,perm,-Z,.2,161),
          'mount_pin_from_plus_W_independent_held_body':shift_test(a,c,o,pin,fixed|head,perm,+Z,.2,161)}
        for name,axis in (('body_minus_W',-Z),('body_plus_W',Z),('body_down_plus_V',Y),('body_up_minus_V',-Y),('body_out_U',sg*X),('body_in_U',-sg*X)):
            corridors[name]=shift_test(a,c,o,head,fixed,perm,axis,.5,65)
        # Collar faces alone, without the elastic push pin journal on the intentionally paired bore.
        shaft=exact[N];loc=(shaft['tri']-shaft['xyz'])@shaft['rot']
        r=shaft['tri'][np.max(loc[:,:,0],axis=1)<=-4.+1e-7]
        labelCo='native-only-collar-no-pin-shaft'
        collar={labelCo:dict(shaft,tri=r,bb=np.array([r.min((0,1)),r.max((0,1))]))}
        it=shift_test(a,c,o,collar,{P:exact[P]}, {},Rz@Y,.05,21)
        up=shift_test(a,c,o,{N:exact[N]},fixed|pin|{P:exact[P]},perm,-Rz@Y,.05,321)
        out[str(sg)]=dict(original_real_fixed_axis_native_name=native40490_index,exact_approx_9_deg_placement={k:dict(
          part=v['stock'],center=v['xyz'].tolist(),rot=v['rot'].tolist(),bbox=v['bb'].tolist())for k,v in exact.items()},
          achieved_32054_full_shouldered_face_area_mm2=shoulder_face,
          clock_screen=cs,clock_negative_reaction_direction_to_0_hard=slip,
          opposing_clock_reaction_torque_per_unit_approx_local_down_V_mm=-8*sg,
          positive_angular_retainer_modeled=False,
          body_and_pin_removal_order_after_pin_draw_polyline_segments=corridors,
          native_column_downward_check_only_shoulder_not_friction_body=it,
          native_column_upward_when_parked=up)
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path);z=p.parse_args()
    PR=load(z.root);E=PR.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,H,R5=B.setup(z.root,z.base,z.stock)
    rows={str(h):one(PR,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in ((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; physical opening sign at a shouldered nominal state, but separate no-load phase support and retention not certified',
       original_native_fingerprints=H,root_parent=PARENT,no_lower_rail_no_42610_no_prior_6536_subassembly=True,frames=rows),sort_keys=True,indent=2))
if __name__=='__main__':main()
