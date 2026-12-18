#!/usr/bin/env python3
"""Single inward native side nose, discrete static stop and ideal one-face metric."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='7cb17102772d2d90ab66417cd7916a3c5ad64e1b9227e42a57817d1b91c8ac2b'
def load(root):
    p=root/'qc-four-arm-11478-park-opposed-short-faces'
    def sh(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,k=row.split('  ',1);assert sh(p/k)==h
    s=importlib.util.spec_from_file_location('opposed_faces_only_parent',p/'audit.py')
    q=importlib.util.module_from_spec(s);s.loader.exec_module(q);return q
def native(a,o,s,m,d):
    V=np.column_stack([Y,-X,Z])
    P={'lower-ground-tie-32525':a.shape(m,'32525',[0.,120.,24.],s.BM),
       'upper-ground-tie-32525':a.shape(m,'32525',[0.,112.,24.],s.BM)}
    fit={}
    for sg in(-1,1):
        t=f'{sg:+}:';x=32.*sg;y=d+64.
        rod=t+'independent-root-6558';ax=t+'vertical-3706';el=t+'perpendicular-6536';side=t+'short-32002-side-nose';cap=t+'upper-half-bush'
        P[rod]=a.shape(m,'6558',[16.*sg,120.,24.],V)
        P[ax]=a.shape(m,'3706',[x,98. if d==20. else 104.,24.],V)
        P[el]=a.shape(m,'6536',[x,y,24.],np.column_stack([Y,-Z,-X]))
        P[side]=a.shape(m,'32002',[28.*sg,y,16.],np.column_stack([-sg*X,Y,-sg*Z]))
        P[cap]=a.shape(m,'32123a',[x,y-6.,24.],o.SP)
        fit[rod]={'lower-ground-tie-32525','upper-ground-tie-32525',f'under-eye-U{16*sg:+}'}
        fit[ax]={'lower-ground-tie-32525','upper-ground-tie-32525',el,cap}
        fit[side]={el}
        stock=((t+'top-sleeve','62462',96.,V),(t+'lower-spacer','32123a',106.,o.SP))if d==20. else((t+'top-sleeve','3713',104.,o.SP),)
        for n,k,v,rot in stock:
            P[n]=a.shape(m,k,[x,v,24.],rot);fit[ax].add(n)
    return P,fit
def one(D,G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T0,R,W,G0,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G0={k:v for k,v in G0.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G0|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T0,-.4*Y)|J.guard(a,o,c,m,d,(10.,10.))
    cand,ff=native(a,o,s,m,d);allfit=fit|ff
    anchors={n:q for n,q in cand.items()if n.endswith('root-6558') or n.endswith('tie-32525')}
    port_bad=a.observe(c,anchors,frame|anchors,allfit,limit=32)
    assert port_bad
    out={}
    for sg in(-1,1):
        tag=f'{sg:+}:'
        moving={theta:H.build(a,c,m,sg,d,theta)for theta in(9.,8.25)}
        q={k:v for k,v in cand.items()if k.startswith(tag)} |{n:p for n,p in anchors.items()if n.endswith('tie-32525')}
        tip={tag+'short-32002-side-nose':cand[tag+'short-32002-side-nose']}
        exact=allfit|{H.K:{H.P,f'key-tower{32*sg:+}-W8'},H.N:{H.P}}
        st=a.observe(c,tip,frame|moving[9.]|q,exact,limit=12)
        assert st
        foot=a.observe(c,q,frame|moving[9.]|cand,exact,limit=30)
        bound_V=[d+63.6,d+64.4];bound_W=[15.6,16.4]
        values=[D.native_extreme(moving[x][H.N]['tri'],*bound_V,*bound_W,sg,True) for x in(9.,8.25)]
        width=values[1]-values[0]
        assert width>0 and width<.2
        out[str(sg)]=dict(
           old_lower_stationary_root_under_eye=f'under-eye-U{sg*16:+}',
           native_off_axis_root_UVW_mm=[sg*16.,128.,24.],
           original_old_keeper_is_10_deg=True,full_candidate_hard_at9=foot,isolated_short_nose_hard_at9=st,
           single_outward_face_endpoint_ideal_patch_V_mm=bound_V,
           single_outward_face_endpoint_ideal_patch_W_mm=bound_W,
           nominal_U_magnitude_gap_endpoints=values,
           nominal_single_outward_face_width_mm=width,
           nominal_one_line_U_outward=[G.section(moving[th][H.N]['tri'],d+64.,16.)[1 if sg>0 else 0]*sg for th in(9.,8.25)],
           no_valid_angle_hit_interval_because_nominal_has_intersection=True,
           removal_path_not_issued_due_preexisting_hard_at_seated_endpoint=True)
    return dict(root_parts_rejected_against_unmodified_old_frame_without_A=port_bad,
           exact_native_parts={n:dict(part=p['stock'],centre=p['xyz'].tolist(),rot=p['rot'].tolist())for n,p in cand.items()},
           signed_preserved_roots=out)
def main():
    x=argparse.ArgumentParser();x.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    x.add_argument('--base',type=Path);x.add_argument('--stock',type=Path);z=x.parse_args()
    D=load(z.root);G=D.load(z.root);F0=G.load(z.root);K=F0.load(z.root);Z0=K.load(z.root);H=Z0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,H0,R5=B.setup(z.root,z.base,z.stock)
    pos={str(h):one(D,G,F0,K,Z0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; one distinct lateral short nose failed independent root occupancy and contact pose screens',
       parent=PARENT,source_fingerprints=H0,no_preceding_candidate_geometry_or_hardware_actions=True,real_single_nose_two_height=pos),sort_keys=True,indent=2))
if __name__=='__main__':main()
