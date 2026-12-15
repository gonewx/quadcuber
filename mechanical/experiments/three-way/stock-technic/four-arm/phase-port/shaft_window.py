"""Projection bounds for a separate follower on the unchanged R24 shaft (not packaging/fit)."""
from pathlib import Path
import json,math,sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'phase-link'))
import phase_link as L
PHASE=L.chain(1)['a']-32.; J=L.J
front=L.angle(32.,24)
phase=L.angle(32.+PHASE,24)
full=L.angle(32.+PHASE+J,24)
SLOT_LASH=2*(6.364*.4-2.4)
def rows():
    out=[]
    for radius,id in ((8,41677),(16,32056),(24,32449),(32,11478)):
        entry={'native_radius_stock_id':id,'radius_mm':radius}
        for n,window,s in (('phase_only',front-phase,PHASE),('phase_and_jaw',front-full,PHASE+J)):
            h=window/2;travel=2*radius*math.sin(h)
            entry[n]=dict(angle_window_deg=math.degrees(window),tangent_projected_maximum_mm=travel,
               one_sided_transverse_excursion_mm=radius*(1-math.cos(h)),
               ideal_slot_clearance_loss_mm=SLOT_LASH,
               leftover_after_ideal_slot_and_active_consumption_mm=travel-SLOT_LASH-s,
               min_derivative_mm_per_rad=radius*math.cos(h),
               required_phase_motor_torque_per_N_bolt_ideal_upper_Nmm=radius*L.force()['continuous_phase_gain_upper'])
        out.append(entry)
    return out
if __name__=='__main__':
    p=dict(status='HOLD; only projection bound; no independent actuator approved, no frame-keyed primary disengagement or installed shaft follower',
           known_working_after_unchanged_R24_front_stop_mm=0.,true_stop_angle_deg=math.degrees(front),
           requires_stock_fixed_front_release_and_reverse_clevis=True,
           nominal_current_130_to_front_carriage_travel_mm=32.-L.budget(24)['a130_mm'],
           unknown_lower_physical_force_margin_N=True,shaft_subpaths=rows())
    (H/'shaft-window.json').write_text(json.dumps(p,indent=2)+'\n')
