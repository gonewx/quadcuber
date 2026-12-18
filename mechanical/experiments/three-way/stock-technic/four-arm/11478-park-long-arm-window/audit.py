#!/usr/bin/env python3
"""Native long clock arm: larger section window does not make a clear two-height lock."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
X,Y,Z=np.eye(3)
PARENT='18e4c4f9982a72be6b3711d76d5cdb73de35473b7210bf9bfbf7eefe62f417bf'
TAIL='native-long-32449-clock-arm'
AX='real-replacement-3706-for-old-candidate-pin'
def load(root):
    p=root/'qc-four-arm-11478-park-floor-shoulder'
    def sh(q):return hashlib.sha256(q.read_bytes()).hexdigest()
    assert sh(p/'SHA256SUMS')==PARENT
    for row in (p/'SHA256SUMS').read_text().splitlines():
        h,n=row.split('  ',1);assert sh(p/n)==h
    x=importlib.util.spec_from_file_location('previous_underfloor_clock_stop',p/'audit.py')
    q=importlib.util.module_from_spec(x);x.loader.exec_module(q)
    return q
def extended(H,a,c,m,d,sg,theta):
    h=H.build(a,c,m,sg,d,theta); del h[H.K] # replaces only the earlier experimental pin, not original machine geometry
    rz=c.F.rz(sg*theta)
    h[TAIL]=a.shape(m,'32449',np.array([sg*32.,d+56.,38.])+rz@(12.*Y),rz@np.column_stack([-X,Z,Y]))
    h[AX]=a.shape(m,'3706',[sg*32.,d+56.,20.],rz@np.column_stack([Z,X,Y]))
    for n,w,k in [('rear-end-collar',0.,'3713'),('far-end-collar',42.,'32123a'),('inner-separation-bush',24.,'3713')]:
        h[n]=a.shape(m,k,[sg*32.,d+56.,w],rz)
    return h
def independent_stator(a,m,d,sg):
    v=d+76.;o=sg*40.
    q={'static-lateral-eye':a.shape(m,'15100',[o,v,40.],np.column_stack([Y,sg*X,-sg*Z])),
       'real-stop-pin-nose':a.shape(m,'32002',[sg*36.,v,40.],np.column_stack([-sg*X,Y,-sg*Z]))}
    if d==20.:
        q.update({'fixed-foot-sleeve':a.shape(m,'62462',[o,108.,40.],np.column_stack([Y,-X,Z])),
                  'fixed-foot-pin':a.shape(m,'2780',[o,116.,40.],np.column_stack([Y,-X,Z]))})
    else:
        assert d==32.
        # Native 32449 has real ROUND holes 4 mm either side of its centre;
        # one of those is the aligned V passage at W40. Axle-ended thin beam only.
        q['fixed-foot-sleeve']=a.shape(m,'32449',[o,114.,44.])
    return q
def section(tris, V_mm, W_mm):
    """Intersect the true mesh triangles with the specified V,W line, range in U."""
    us=[]
    for a in tris:
        v=a[:,1]-V_mm
        if min(v)>0 or max(v)<0:continue
        q=[b for b in a if abs(b[1]-V_mm)<1e-9]
        for p,r in zip(a,np.roll(a,-1,axis=0)):
            if (p[1]-V_mm)*(r[1]-V_mm)<0:q.append(p+(r-p)*(V_mm-p[1])/(r[1]-p[1]))
        if not q:continue
        us.extend(float(p[0])for p in q if abs(p[2]-W_mm)<1e-9)
        for p,r in zip(q,np.roll(q,-1,axis=0)):
            if (p[2]-W_mm)*(r[2]-W_mm)<0:us.append(float(p[0]+(r[0]-p[0])*(W_mm-p[2])/(r[2]-p[2])))
    return min(us),max(us)
def specs(H,a,c,m,d,sg):
    v=d+76.;a0=extended(H,a,c,m,d,sg,9.);a1=extended(H,a,c,m,d,sg,8.25)
    rows=[]
    for w in (38.,39.,39.5,39.8):
        ext=[section(t[TAIL]['tri'],v,w)for t in(a0,a1)]
        outward=[q[1] if sg>0 else -q[0]for q in ext]
        rows.append(dict(V_mm=v,W_mm=w,ideal_outward_plane_coordinate_window_U_mm=outward,ideal_section_width_mm=outward[1]-outward[0]))
    assert min(y['ideal_section_width_mm']for y in rows)>.2
    return rows
def one(K,V0,J0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d):
    F,N0,Q0,T0,R,W,G,N0s,fit=J.build(L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d)
    G={k:v for k,v in G.items()if 'inner-guide'not in k}
    roof,rf=U.hood(a,o,m,d);fit|=rf
    frame=R|G|N0s|roof|S.ang_keep(a,o,c,m,d,60.)|o.moved(Q0,16.4*Z)|L.pose(o,W,8.,8.)|o.moved(T0,-.4*Y)|J.guard(a,o,c,m,d,(10.,10.))
    rows={}
    for sg in(-1,1):
        moving=extended(H,a,c,m,d,sg,9.); stat=independent_stator(a,m,d,sg)
        opposite={k+'_opp':v for k,v in H.build(a,c,m,-sg,d,9.).items()}
        fm=fit|{H.N:{H.P},H.N+'_opp':{H.P+'_opp'},H.K+'_opp':{H.P+'_opp',f'key-tower{-sg*32:+}-W8'},
           AX:{H.P,TAIL,'rear-end-collar','far-end-collar','inner-separation-bush',f'key-tower{sg*32:+}-W8',f'key-tower{sg*32:+}-W32'}}
        fs=fm|{'static-lateral-eye':{'fixed-foot-sleeve','keeper-cap-base-W40'},
               'fixed-foot-pin':{'fixed-foot-sleeve','keeper-cap-base-W40'},
               'real-stop-pin-nose':{'static-lateral-eye'}}
        fixed=frame|opposite
        moving_bad=a.observe(c,moving,fixed|moving,fm,limit=14)
        b_bad=a.observe(c,stat,fixed|stat,fs,limit=8)
        composite=a.observe(c,stat,fixed|moving|stat,fs,limit=12)
        face_line=specs(H,a,c,m,d,sg)
        assert moving_bad and composite
        rows[str(sg)]=dict(
           fixed_off_axis_native_root_32525='keeper-cap-base-W40',
           real_fixed_bore_axis_UVW_mm=[sg*40.,120.,40.],
           moving_parts_native={n:dict(part=p['stock'],centre=p['xyz'].tolist(),rot=p['rot'].tolist())for n,p in moving.items()},
           fixed_stator_parts_native={n:dict(part=p['stock'],centre=p['xyz'].tolist(),rot=p['rot'].tolist())for n,p in stat.items()},
           native_linear_section_only=face_line,real_32002_outward_tip_axial_plane_U_mm=sg*32.,
           true_unmodified_frame_at_clock9_keeper10_moving_candidate_hard=moving_bad,
           true_stator_only_at_native_root_without_moving_arm_hard=b_bad,
           true_stator_against_at_clock9_keeper10_moving_and_original_hard=composite,
           gate='local section >0.2 but full static fails; signed contact unavailable in any valid installed stance',
           no_service_plan_ran_after_static_fail=True)
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    p.add_argument('--base',type=Path);p.add_argument('--stock',type=Path);z=p.parse_args()
    K=load(z.root);V0=K.load(z.root);J0=V0.load(z.root);H=J0.load(z.root);T=H.load(z.root);E=T.load(z.root);A=E.load(z.root);U=A.load(z.root);J=U.load(z.root);L=J.parent(z.root);B=L.load(z.root)
    _,C,Q,S,o,Sh,a,s,c,m,HASH,R5=B.setup(z.root,z.base,z.stock)
    out={str(h):one(K,V0,J0,H,T,E,A,U,J,L,B,C,Q,S,o,Sh,a,s,c,m,R5,h,d) for h,d in((0.,20.),(13.25,32.))}
    print(json.dumps(dict(status='HOLD; one longer stock arm has geometric section window but not compatible in assembled old frame',
        frozen_previous=PARENT,unmodified_original_parts_and_no_prior_floor_stop_in_geometry=True,native_mesh_sources=HASH,
        fixed_heights_and_signed_AB=out),sort_keys=True,indent=2))
if __name__=='__main__':main()
