"""Small OEM geometry probes for separating clamp force from cube-face rotation."""
import argparse,csv,math
from pathlib import Path
import numpy as np
import s1_g24_rk_out8_w16_arch_probes as A
import s1_g24_r2_export as L
from bare_s1_full import save_atomic
from r3_pin_local import strict
from s1_g24_r2_b5_envelope import best_radius,clipped
Q=A.Q;G=A.G;J=A.J
H=G.H
X=np.eye(3)
Y=np.array([[0.,1.,0.],[0.,0.,1.],[1.,0.,0.]])
Z=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
THALF=28.
R=THALF*math.sqrt(2.)
DELTA=math.sqrt(3.)+56.*math.sqrt(3.)*math.sin(math.radians(1.))
AXIAL=R+DELTA
CENTRE=56./6.-DELTA

def mesh(n):
    return G.C.mesh(n+'.dat')*.4
def world(n,o,T):
    return mesh(n)@T.T+np.asarray(o)
def rad_profile(t):
    xx=t[...,0];rr=np.linalg.norm(t[...,1:],axis=-1)
    k,j=np.unravel_index(np.argmax(rr),rr.shape)
    inside=min((float(x),i,w.tolist()) for i,z in enumerate(t)for x,w in [best_radius(list(z),0)])
    return dict(true_full_geometry_U_extent_mm=[float(xx.min()),float(xx.max())],
                maximum_radial_vertex_norm_mm=float(rr[k,j]),maximum_radial_vertex_UVW_mm=t[k,j].tolist(),
                minimum_native_surface_distance_to_whole_axis_mm=inside[0],
                minimum_distance_witness_triangle=inside[1],minimum_distance_witness_UVW_mm=inside[2])
def proposed_foot():
    # Max rho of original holding shape inside the 'near' axial zone.
    q=Q.mouth('R',16.,0.,58.375,'forward')
    out=[]
    for t in q:
        z=t['triangles_mm'];sel=np.flatnonzero(z[...,0].min(1)<=AXIAL)
        if not len(sel):continue
        near=[]
        for j in sel:
            u=clipped(list(z[j]),0,AXIAL,-1)
            if u:
                p=max(u,key=lambda r:float(np.linalg.norm(r[1:])))
                near.append((float(np.linalg.norm(p[1:])),int(j),p.tolist()))
        if near:
            n,j,p=max(near)
            out.append(dict(id=t['id'],part_id=t['part_id'],material=t['material'],
                 near_axial_zone_U_bound_mm=AXIAL,outer_radial_near_zone_mm=n,triangle=j,witness_UVW_mm=p))
    return out
def contours():
    q=Q.mouth('R',16.,0.,58.375,'forward')
    t=J.contact_zone(q,'R')
    return [x for x in t if x['id'].endswith('original-pressure-dogbone')]
def emit(o,base_data,d):
    n=set();raw=[]
    # U,V,W in world coordinates. All type-1 objects are native meshes.
    parts=[]
    for lab,spacing in [('01-16mm-two-stations-hard-hit',16.),('02-32mm-two-stations-axially-separated',32.)]:
        parts.append((lab,[(k,[u,0.,0.],Y,4 if i==0 else 14)for i,u in enumerate((56.,56.+spacing))for k in ('18938','18939')]))
    parts.append(('03-radial-wheel-turned-into-an-axial-pad-hard-first',[
         ('42610',[30.2,0.,0.],Z,4),('59895',[30.2,0.,0.],Z,256)]))
    parts.append(('04-two-native-18654-guides-with-solid-3705-reject-as-free-slider',[
         ('18654',[36.,0.,0.],Y,14),('18654',[52.,0.,0.],Y,14),('3705',[44.,0.,0.],G.rotate_x(45.),4)]))
    for label,part in parts:
        raw+=['0 FILE stock-split-principle-'+label+'.ldr',
          '0 True original stock parts in isolated geometry probes, never a powered holder or solver.']
        for t,o0,p,c in part:
            n.add(t+'.dat');raw+=[L.emit(t+'.dat',np.array(o0),p,c)]
        if label.startswith('03'):
            raw+=['0 Face proxy only U=28, not a stock part.',
                '4 40 70 -35 -35 70 35 -35 70 35 35 70 -35 35']
    D={}
    def copy(t):
        t=G.C.resolve(t)
        if t in D:return
        D[t]=G.C.files[t]
        for row in D[t]:
            b=row.split()
            if b and b[0]=='1':copy(' '.join(b[14:]))
    for t in sorted(n):copy(t)
    for i,v in D.items():raw+=['0 FILE '+i,*v]
    o.write_text('\n'.join(raw)+'\n')
def run(out,mpd,b,b5):
    Q.setup(b,b5)
    d=dict(scope=__doc__,stock_cad_reference=G.REF,no_power_no_holder_approval=True,
        coordinates=dict(U='outboard along local stationary R axis from 56mm cube center',
             V='native downward tangential axis',W='orthogonal tangential axis',
             rho='sqrt(V^2 + W^2), excluding outboard axial coordinate',
             applied_motion='ONLY orthogonal outer slice, full ideal quarter-turn surface union; fixed holder frame or all-phase center-radius test',
             not_applied='own co-rotating layer, inter-arm collisions, target hold force, or official tolerance'),
        dimensional_gate=dict(cube_half_mm=THALF,orthogonal_quarter_layer_circle_radius_mm=R,
           proposed_repeatability_errors_not_factory_tolerance={'bounded_X_Y_Z_translation_per_axis_mm':1.,'bounded_total_orientation_deg':2.},
           upper_displacement_delta_mm=DELTA,far_axis_sufficient_U_min_mm=AXIAL,
           near_all_phase_sufficient_radius_mm=CENTRE,near_equivalent_diameter_mm=2.*CENTRE,
           note='These two independently sufficient envelopes may be combined as an OR, not universal necessary cross-section limits. A parked holder can use exact side-band clipping.'),
        whole_ring_pair={},wheel_changed_axis={},push_roots={})
    rings={str(n):world(str(n),[0.,0.,0.],Y)for n in (18938,18939)}
    d['whole_ring_pair']['native_halves']= {n:rad_profile(t)for n,t in rings.items()}
    d['whole_ring_pair']['first_axis_datum_mm']=56.
    d['whole_ring_pair']['frontmost_ring_U_mm']=44.
    d['whole_ring_pair']['sufficient_axial_ring_body_clearance_lower_mm']=44.-AXIAL
    d['whole_ring_pair']['two_complete_bearings']= []
    for gap in (16.,24.,32.):
        hits=[]
        for x,a in rings.items():
            for y,z in rings.items():
                k=strict(a+[56.,0.,0.],z+[56.+gap,0.,0.])
                if k:hits.append(dict(real_pair=[x+'.dat',y+'.dat'],**k))
        d['whole_ring_pair']['two_complete_bearings'].append(dict(axis_separation_mm=gap,
            relation_axis_bound_gap_mm=gap-24.,part_pair_strict_triangle_witnesses=hits))
    wh={n:rad_profile(world(n,[30.2,0.,0.],Z))for n in ('42610','59895')}
    face_point={}
    for n in ('42610','59895'):
        t=world(n,[30.2,0.,0.],Z)
        j,k=np.unravel_index(np.argmin(t[...,0]),t[...,0].shape)
        face_point[n]=dict(actual_native_triangle=int(j),vertex=int(k),world_nearest_UVW_mm=t[j,k].tolist())
    d['wheel_changed_axis']=dict(concentric_unchanged_OEM_groove_and_rim_assumed_nominal=True,
       original_parts_face_normal_U=True,analytic_hard_nearest_U_mm=26.2,soft_nearest_U_mm=28.,
       hard_stands_proud_before_soft_mm=1.8,geometry=wh,actual_frontmost_native_vertices=face_point,
       original_radial_tread_as_held_after_flip_is_not_a_valid_axial_pad=True)
    p=d['push_roots']
    p['native_hollow_bearings_and_rods']={n:rad_profile(world(n,[0.,0.,0.],rot))for n,rot in (
       ('18654',Y),('62462',X),('3705',X),('32062',X),('55013',X))}
    guide=world('18654',[0.,0.,0.],Y)
    p['true_cross_3705_through_18654_static_clock_probe']=[
           dict(relative_angle_deg=deg,actual_hard_triangle_witness=strict(
               world('3705',[0.,0.,0.],G.rotate_x(deg)),guide))for deg in (0.,45.,90.)]
    p['true_55013_with_stop_through_same_bearing']=[
      dict(U_axle_shift_mm=s,actual_hard_triangle_witness=strict(world('55013',[s,0.,0.],X),guide))
      for s in (-32.,-31.,-30.)]
    p['plain_stock_bar_gauge_only']=dict(part='30374 official bare bar primitive radius4LDU, length80LDU (.4mm each)',
        reference='https://library.ldraw.org/parts/4430',diameter_mm=3.2,length_mm=32.,
        two_actual_18654_guide_centers_U_mm=[36.,52.],two_guide_U_spans_mm=[[32.,40.],[48.,56.]],
        rod_leading_U_range_mm=[28.,32.],trailing_U_range_mm=[60.,64.],
        purely_geometric_fits_both_guides_entire_4mm_stroke=True,
        radial_min_native_bore_allowance_mm=p['native_hollow_bearings_and_rods']['18654']['minimum_native_surface_distance_to_whole_axis_mm']-1.6,
        not_a_clamp_actuator_key_axial_retainer_or_proven_compression_load_member=True)
    p['real_previous_front_P2_holding_radius_comparison']=proposed_foot()
    p['contact_planes_do_not_define_force']=contours()
    p['end_face_axially_centered_radius_force_trade']='If support is inside the universal center corridor, friction torque is at most sum(mu_i*N_i*r_i), not gripper capacity evidence.'
    save_atomic(out,d);emit(mpd,None,d)
    print('Delta/axial/radial',DELTA,AXIAL,CENTRE)
    print('rings',[(w['axis_separation_mm'],len(w['part_pair_strict_triangle_witnesses']))for w in d['whole_ring_pair']['two_complete_bearings']])
    print('radial min/max real guides',[(n,p['minimum_native_surface_distance_to_whole_axis_mm'],p['maximum_radial_vertex_norm_mm'])for n,p in p['native_hollow_bearings_and_rods'].items()])
    print('cross conflicts',[(v['relative_angle_deg'],v['actual_hard_triangle_witness'] is not None)for v in p['true_cross_3705_through_18654_static_clock_probe']])
    print('previous radius near',sorted([(x['part_id'],x['outer_radial_near_zone_mm'])for x in p['real_previous_front_P2_holding_radius_comparison']],key=lambda a:-a[1])[:8])
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,default=G.BASE)
    p.add_argument('--published-b5',type=Path,default=J.B5)
    p.add_argument('-o','--output',type=Path,default=H/'stock-split-principle-geometry.json')
    p.add_argument('--mpd',type=Path,default=H/'stock-split-principle-geometry.mpd')
    a=p.parse_args();run(a.output,a.mpd,a.base,a.published_b5)

