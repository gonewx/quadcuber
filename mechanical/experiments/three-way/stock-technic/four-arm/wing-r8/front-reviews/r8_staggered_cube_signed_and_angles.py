"""R8 staggered native hard-port signed offset. No rebuilt grip or retuning."""
from pathlib import Path
from itertools import product
import argparse,json
import numpy as np
import r8_front_41677 as V
import r8_staggered_true_key_bridge as S
D=Path(__file__).resolve().parent

def checks(F,s):
    src=[F.points(p) for p in S.native(s,0.)]
    out=[]
    for mU,cU,cW,trV,trW in product((-1.,1.),(-1.,1.),(-1.,1.),(-2.,2.),(-2.,2.)):
        oc=np.array([cU,0.,cW]);om=np.array([mU,0.,0.])
        R=V.S.rot(0.,trV,trW); n=R[:,0]; nn=np.linalg.norm(n[1:])
        candidate=[]
        for id,p,tri in src:
            v=tri.reshape(-1,3)
            seq=v[:,0]*n[0]+np.linalg.norm(v[:,1:],axis=1)*nn+n@(om-V.CUBE-oc)
            k=int(np.argmax(seq));w=v[k]
            # Witness roll that realizes this extreme of the actual vertex,
            # not a pose chosen to make the candidate pass.
            angle=float(np.rad2deg(np.arctan2(n[2],n[1])-np.arctan2(w[2],w[1]))) if nn else 0.
            angle=((angle+180.)%360.)-180.
            candidate.append(dict(body=id,stock=p,nominal_vertex_local_uvw=w.tolist(),
                phi_realizes_projection_deg=angle,exact_pose_roll_extremal_U_clearance_mm=float(-28.-seq[k])))
        z=min(candidate,key=lambda r:r['exact_pose_roll_extremal_U_clearance_mm'])
        phi=z['phi_realizes_projection_deg']
        mm=[(id,p,(t-V.CUBE-oc+om)@R) for id,p,t in [F.points(q) for q in S.native(s,phi)]]
        hard=F.H.first_cube(mm) if z['exact_pose_roll_extremal_U_clearance_mm']<0. else None
        out.append(dict(s_mm=s,assumed_arm_delta_U_mm=mU,assumed_cube_delta_U_mm=cU,assumed_cube_delta_W_mm=cW,
                        assumed_cube_tilt_local_deg=[0.,trV,trW],extremum=z,true_cube_hard_triangle_if_any=hard))
    return out

def nominal(F):
    rows=[]
    for s in (0.,8.,16.):
        k=[F.points(p) for p in S.native(s,0.)]
        q=max((float(t[...,0].max()),name,n) for name,n,t in k)
        rows.append(dict(stage_mm=s,foremost_body=q[1],part=q[2],clearance_to_nominal_cube_face_mm=76.-q[0]))
    return rows

def run(o):
    F=V.Fit(o.baseline,o.stock_sources)
    out=dict(status='HOLD_SEPARATE_HARD_EDGE_GATE',scope='Staggered true keyed adapter, no changes to rejected real 45590 pad geometry, no changed squeeze setting. Not a manufactured tolerance.',
         motion='For each signed static arm/cube relationship the native vertices are analytically projected over any relative roll angle. When the X clearance bound is negative, independently test actual triangle/solid cube at the angle realizing maximum projection.',
         original_nominal_beta_was_not_changed_deg=53.6572380065918,
         original_nominal_press_target_mm=.30,
         nominal_bare_hard_axis_gap=nominal(F),signed_corner_cases=[])
    for s in (0.,8.,16.):
        out['signed_corner_cases'].extend(checks(F,s))
    V.guardar(o.out,out)
    for s in (0.,8.,16.):
        rr=[q for q in out['signed_corner_cases'] if q['s_mm']==s]
        print(s,min(q['extremum']['exact_pose_roll_extremal_U_clearance_mm'] for q in rr),
              sum(bool(q['true_cube_hard_triangle_if_any']) for q in rr),'/',len(rr),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--baseline',type=Path,default=Path('/tmp/qc-stock-base'))
    p.add_argument('--stock-sources',type=Path,default=D.parent/V.S.STOCK)
    p.add_argument('--out',type=Path,default=D/'R8-staggered-signed-cube-native-hard.json')
    run(p.parse_args())
