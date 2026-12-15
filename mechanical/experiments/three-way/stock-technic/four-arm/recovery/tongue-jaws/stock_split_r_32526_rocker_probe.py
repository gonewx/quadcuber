"""One physically modeled OEM 32526 turning-rod transfer attempt, independent HOLD."""
import argparse,math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
import stock_split_5996_r_tie_probe as F
import stock_split_radial_input_fork_r as RF
from bare_s1_full import save_atomic
S=F.S;D=F.D;Q=D.Q;G=D.G;J=D.J;H=D.H
Z=np.array([0.,0.,1.]);P=np.array([56.,-8.,0.]);T=S.INPUT_REF.copy()
L=32.; RI=24.;RO=16.

def joints(dx=0.):
    t=T+[dx,0.,0.]
    d=P-t;L0=np.linalg.norm(d)
    u=d/L0;v=np.cross(Z,u)
    x=(L**2-RI**2-L0**2)/(2*L0)
    a=x*u+math.sqrt(RI**2-x**2)*v
    b=RO/RI*np.cross(Z,a)
    return a,b,t

def parts(dx=0.):
    a,b,t=joints(dx)
    Pa=P+a;Pb=P+b
    RR=np.stack([b/RO,-Z,-a/RI],axis=1)
    # 32526 has an original round corner at native (0,0,32), the reaction end at
    # (-24) along that long leg and the ball location x+16 on the short leg.
    g=[D.add('negative-real-L-32526','32526',P+[0.,0.,-16.]-32.*RR[:,2],RR,14)]
    e=(Pa-t)/L
    g.append(D.add('negative-stock-32316-input-32mm','32316',(Pa+t)*.5+[0.,0.,-8.],
          np.stack([np.cross(Z,e),Z,e],axis=1),1))
    for i,j,w in [('fixed-true-W-pivot-2780',P,-20.),('link-to-crank-2780',Pa,-12.)]:
        g.append(D.add(i,'2780',j+[0.,0.,w],D.RW,8))
    solve=lambda a0:np.linalg.norm(S.points(-1,a0)[2]-Pb)-56.
    angle=brentq(solve,-25.,5.)
    Pb=Pb+[0.,0.,-8.];Pc=S.points(-1,angle)[2]+[0.,0.,-8.]
    forward=(Pc-Pb)/56.
    g.append(D.add('negative-5996-at-exact-pitch','5996',Pb,
                    np.stack([np.cross(Z,forward),Z,forward],axis=1),71))
    g.append(F.stud('rotor-crank-proximal-6628',Pb,-1.))
    g.append(F.stud('distal-still-unmounted-6628',Pc,-1.))
    return g,angle,[t.tolist(),P.tolist(),Pa.tolist(),Pb.tolist(),Pc.tolist()]

def run(base,pub,out):
    Q.setup(base,pub);D.statrot.cache_clear();src=F.assets()
    fixed,rot,lock,x,_=RF.dock()
    positive=S.rows(1,S.solve(1,0.),0.)
    real_32523_previous_U48_key=D.add('original-U48-key-3705-unchanged','3705',T,D.RW,14)
    before=fixed+rot+[lock,x,real_32523_previous_U48_key]+positive
    g,angle,joints0=parts()
    expected=[('negative-real-L-32526','fixed-true-W-pivot-2780'),
      ('rotor-side-64179--1','fixed-true-W-pivot-2780'),('negative-real-L-32526','link-to-crank-2780'),
      ('negative-stock-32316-input-32mm','link-to-crank-2780'),
      ('negative-stock-32316-input-32mm',real_32523_previous_U48_key['id']),
      ('negative-5996-at-exact-pitch','rotor-crank-proximal-6628'),
      ('negative-5996-at-exact-pitch','distal-still-unmounted-6628'),
      ('negative-real-L-32526','rotor-crank-proximal-6628')]
    equiv={frozenset(y)for y in expected}
    all_contacts=D.near(g,g+before)
    q0=next(x for x in rot if x['id']=='rotor-side-64179--1')
    scope=dict(scope=__doc__,whole_mechanism_status='REJECT',no_assembly_no_force_no_cycle=True,
      actual_unmodified_original_lock_and_U48_input_pin_and_positive_side=True,official_added_parts=src,
      existing_rotor_panel_W_bore_true_center=[56.,-8.,-24.],
      existing_native_round_bore_radius_range_mm=D.zone(q0['id'],q0['triangles_mm'],2,np.array([56.,-8.,-24.])),
      native_32526_joint_registration=joints0,
      exact_stock_pitch_input_mm=L,old_5996_ball_pitch_mm=56.,actual_jaw_angle_assumed_pivot=angle,
      stock_input_transferred_computationally_only=True,
      diagnostic_sampled_station_strokes_and_joint_angles=[
         dict(U_shift_mm=v,computed_negative_deg=parts(v)[1],computed_positive_deg=S.solve(1,v))for v in(-1.,-.25,0.,.25,1.)],
      local_jacobian_not_reaction_claim=(parts(.0001)[1]-parts(-.0001)[1])/.0002,
      distal_ball_only_a_real_geometry_piece_not_a_physical_connection=True,
      uncompensated_nominal_collisions=[y for y in all_contacts if frozenset(y['ids'])not in equiv],
      named_native_fit_pairs_not_clearance=[y for y in all_contacts if frozenset(y['ids'])in equiv])
    p_crit=next(y for y in g if 'short-32316' in y['id'] or 'stock-32316' in y['id'])
    scope['preserving_original_lock_arc_gap_geometry']={
       'contact_of_actual_bridge_with_lock':D.strict(p_crit['triangles_mm'],lock['triangles_mm']),
       'not_bypassing_by_removing_either_input_or_lock':True}
    save_atomic(out,scope)
    for q in scope['uncompensated_nominal_collisions']:
        print(q['ids'],q['witness_world_mm'])
    return scope
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-r-32526-rocker-probe.json')
    a=p.parse_args();run(a.base,a.published_b5,a.output)
