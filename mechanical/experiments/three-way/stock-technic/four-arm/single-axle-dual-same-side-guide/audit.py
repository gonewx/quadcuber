#!/usr/bin/env python3
"""Single stock axle, same-side twin guide from the actual R lower wheel roots."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
import geometry as G
import reference as R
from faces import face_area

S='c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
ASSET='mechanical/experiments/three-way/stock-technic/four-arm/b2/ldraw/24316.dat'
W=np.array([0.,0.,1.])
GUIDE='41677.dat'
STOCK_AXLE='24316.dat'

def init(b,s):
    M=G.load(b)
    T=subprocess.check_output(['git','-C',str(s),'show',f'{S}:{ASSET}'])
    h=hashlib.sha256(T).hexdigest()
    assert h=='9dc8ccbeff15c6a7ef20e9109d8d5eac17a4ef9e9a7ff229cec58a56880062f0'
    M.files[STOCK_AXLE]=T.decode().splitlines()
    return M,h

def things(M):
    P={i:p for i,p in enumerate(M.state_parts({'R':(0.,0.)}),1)if p.arm=='R'and p.head}
    assert [P[i].name for i in (137,138,139,142,143,144,145)]==['32449.dat','32449.dat','4519.dat','32054.dat','32062.dat','42610.dat','50945_nominal.dat']
    T={i:(p.name,M.world(p))for i,p in P.items()}
    O=P[143].pos*.4;x=-P[137].rot[:,2];v=np.cross(W,x)
    L={}
    def fit(k,n,t,m):
        assert np.linalg.det(m)>.99999
        L[k]=(n,M.mesh(n)*.4@m.T+t)
    B=np.column_stack([v,W,x])
    for w in (6.,10.):
        fit('dual-radial-guide-W'+str(int(w)),GUIDE,O+w*W,B)
    # Existing 32449s shift their foremost actual cross holes to u8. Outer root strut
    # at W14 is in a separate layer and shares that key only. Original two roots u16/u24.
    L['outer-retreated-original-32449-W14']=(P[137].name,T[137][1]+8*x+8*W)
    L['opposite-retreated-original-32449-W-6']=(P[138].name,T[138][1]+8*x)
    axeplus=np.column_stack([W,x,v])
    axeminus=np.column_stack([-W,x,-v])
    fit('true-2L-bridge-key-u8-W8','32062.dat',O+8*x+8*W,axeplus)
    fit('replacement-longer-shared-root-u24','3705.dat',P[139].pos*.4,axeplus)
    fit('single-moulded-shoulder-wheel-shaft',STOCK_AXLE,O+8*W,axeminus)
    old={i:d for i,d in T.items()if i not in (137,138,139,143)}
    assembly=old|L
    place=dict(O=O,U=x,V=v,originalRootAxes=[P[142].pos*.4,P[139].pos*.4])
    guide_holes={f'W{int(w)}':[(O+w*W+u*x).tolist() for u in (0.,8.)]for w in (6.,10.)}
    shifted_p=P[137].pos*.4+8*x+8*W
    points=np.array([shifted_p+P[137].rot[:,2]*ldu*.4 for ldu in (30.,10.,-10.)])
    expected=np.array([O+u*x+14*W for u in (8.,16.,24.)])
    assert np.allclose(points,expected)
    return dict(backbone_actual_32449_holes_rotated_origin_W14_mm=points.tolist(),
        two_original_old_root_axes_world_mm=[r.tolist()for r in place['originalRootAxes']],
        true_u16_original_W_rod=142, true_u24_changed_rod_same_original_axis=139,
        open_axial_hole_centers_guide_mm=guide_holes,
        side_placed_stock_parts=P, assembly=assembly, real_added=L, data=place, orig=T)

def wrange(T):
    return [float(T[...,2].min()),float(T[...,2].max())]

def ray(o,d,T):
    q=T[:,0];a=T[:,1]-q;b=T[:,2]-q
    c=np.cross(d,b); da=np.einsum('ij,ij->i',a,c)
    t=o-q; e=np.cross(t,a)
    den=np.where(abs(da)>1e-10,da,1.)
    x=np.einsum('ij,ij->i',t,c)/den;y=e@d/den
    r=np.einsum('ij,ij->i',e,b)/den
    use=(abs(da)>1e-10)&(x>=-1e-8)&(y>=-1e-8)&(x+y<=1+1e-8)&(r>=0.)
    return np.unique(np.round(r[use],8)).tolist()

def facts(M,x):
    h=x['assembly'];r=x['orig'];L=x['real_added'];pl=x['data']
    A=L['single-moulded-shoulder-wheel-shaft'][1]
    ext={name:wrange(T)for name,(n,T)in L.items()}
    assert np.allclose(wrange(A),[-4.,19.8])
    assert ext['dual-radial-guide-W6']==[4.,8.] and ext['dual-radial-guide-W10']==[8.,12.]
    shaft_rim_head=face_area(A,h[144][1],-3.2)
    rim_guide=face_area(h[144][1],L['dual-radial-guide-W6'][1],4.)
    assert shaft_rim_head['triangle_patch_area_sum_mm2']>13.7 and rim_guide['triangle_patch_area_sum_mm2']>0
    bridge=ext['true-2L-bridge-key-u8-W8'];s=ext['replacement-longer-shared-root-u24']
    assert np.allclose(bridge,[0.,16.])and np.allclose(s,[-16.,16.])
    # Unrelated pieces in the backwards sweep: axle-hole and wheel bore are intentional axial mates.
    b=np.array([0.,0.,-16.]);q=np.minimum(A.min((0,1)),(A+b).min((0,1)));p=np.maximum(A.max((0,1)),(A+b).max((0,1)))
    sweep={}
    for i,(n,T) in h.items():
        if i in (144,145,'single-moulded-shoulder-wheel-shaft','dual-radial-guide-W6','dual-radial-guide-W10'):continue
        near=float(np.max(np.maximum(q-T.max((0,1)),T.min((0,1))-p)))
        if near<=0:sweep[str(i)]=dict(type=n,swept_outer_box_candidate_only=near)
    z=A+b
    assert np.isclose(z[...,2].max(),3.8)
    # Inspect actual non-design solid crossing of remote backbone with long old unchanged
    # part, but preserve native fit on purposeful axle/eye contact as a separate diagnostic.
    hits={}
    for i in ('dual-radial-guide-W6','dual-radial-guide-W10','outer-retreated-original-32449-W14'):
      T=L[i][1]
      for j in (121,125,126,127,128,139,140,141,142,144,145):
        if j not in h:continue
        B=h[j][1]
        if np.any(np.minimum(T.max((0,1)),B.max((0,1)))-np.maximum(T.min((0,1)),B.min((0,1)))<=G.EPS):continue
        e=G.strict(T,B)
        if e:hits[f'{i}/{j}']=e
    R142=x['side_placed_stock_parts'][142].pos*.4
    direction=np.array([np.cos(.12),np.sin(.12),0.])
    common=np.array([R142[0],R142[1],15.9])+3.2*direction
    radii=[ray(common,direction,h[i][1]) for i in (142,'outer-retreated-original-32449-W14')]
    assert all(len(t)%2==1 for t in radii)
    return dict(real_R142_stop_end_and_shifted_backbone_share_actual_material=dict(
            same_world_point_mm=common.tolist(), radius_around_original_W_axis_mm=3.2,
            both_joints_native_ray_hits_mm=radii, two_independent_odd_even_material_probes_at_same_point=True),
      actual_axle_and_each_hard_new_component_W_intervals=ext,
      real_original_root_u16_W_extent=wrange(h[142][1]),two_nominal_radial_bearing_sections_on_same_side_MM=[[4.,8.],[8.,12.]],
      native_two_radial_support_center_distance_mm=4.,
      hypothetical_exact_16mm_32062_centered_at_W4_gives_single_shaft_range_mm=[-4.,12.],
      ordinary_32062_not_positive_shaft_or_hub_capture=True,
      wheel_minus_W_stop_relation_to_stock_axle_head=shaft_rim_head,wheel_plus_W_stop_relation_guide_W4_face=rim_guide,
      combined_axle_and_wheel_stop_in_plus_W_only_through_rim_and_first_guide=True,
      axle_withdraw_negative_W_16mm_keeps_no_radial_support_tip_W_mm=float(z[...,2].max()),
      unrelated_actual_AABB_geometry_candidates_for_that_motion=sweep,
      axle_stop_in_negative_W_not_found_and_no_friction_credit=True,
      extra_intersections_excluding_axle_to_guide_intended_pairs=hits)

def wgate(x):
    out={}
    hard={i:z for i,z in x['assembly'].items()if z[0]!='50945_nominal.dat'}
    O=np.array([104.,0.,0.])
    for side in (-1,1):
      D={}
      for i,(n,T) in hard.items():
        T=(T-O)@R.rz(-.21).T@G.rU(side*2).T+O+[0.,.12,side*1.25]
        D[i]=(n,T,np.zeros(3))
      B=R.fixed_bounds(D)
      M=G.projCandidates(D,0.,0.,0.,0.,side)
      out[str(side)]=dict(original_same_selected_case_not_an_assembly_test=[.12,side*1.25,side*2,-.21],
        both_signed_neighbor_full_angle_sufficient_bound=B,
        native_sample_0_5_75_10_before_any_full_dynamic_test=[
          h for a in (0.,5.75,-5.75,10.,-10.)if(h:=G.occ(M,side,a)) is not None])
    return out

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--base',required=True,type=Path);a.add_argument('--stock',required=True,type=Path)
    p=a.parse_args()
    M,h=init(p.base,p.stock);q=things(M)
    r=dict(base=G.BASE, stock=S,asset=ASSET,frozen_asset_sha256=h,
      status='HOLD: single stock axle can reach two same-side guide sections; overall hard latch and adjacent layer gate not cleared',
      no_hardware_repository_or_remote_changes=True,no_new_39790=True,
      conclusion_sole_backbone_parts_not_independently_physical_load_tested=True,
      preserved_wheel_bush_and_tire_positions=all(np.array_equal(q['assembly'][i][1],q['orig'][i][1])for i in (144,145)),
      actual_old_root_connection_data={k:q[k]for k in ('backbone_actual_32449_holes_rotated_origin_W14_mm',
                 'two_original_old_root_axes_world_mm','true_u16_original_W_rod','true_u24_changed_rod_same_original_axis','open_axial_hole_centers_guide_mm')},
      radial_and_axial_native_geometry=facts(M,q),
      specific_next_neighbor_gates=wgate(q))
    print(json.dumps(r,indent=2,sort_keys=True))
if __name__=='__main__':main()
