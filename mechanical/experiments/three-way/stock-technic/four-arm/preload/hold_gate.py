"""Dry preload and measured signed torque hold gate. Missing/assumed implies HOLD."""
import json,math,sys
from pathlib import Path
H=Path(__file__).resolve().parent
OFFSETS=(-1.,-.5,0.,.5,1.)
def valid(value):
    return isinstance(value,dict) and value.get('source')=='MEASURED' and isinstance(value.get('value'),(int,float)) and not isinstance(value['value'],bool) and math.isfinite(value['value']) and bool(str(value.get('measurement_id') or '').strip())
def examine(row):
    req=('mass_kg','weight_fraction_L','lever_L_mm','lever_R_mm','torque_demand_Nmm','allow_rotation_deg',
         'normal_L_min_N','normal_R_min_N','normal_L_max_N','normal_R_max_N','normal_min_required_N','normal_max_allowed_N',
         'mu_L_dry','mu_R_dry','kt_L_N_per_mm','kt_R_N_per_mm','shaft_and_frame_one_direction_play_deg',
         'shaft_and_frame_rotation_under_this_torque_deg','hard_stop_margin_after_load_mm')
    missing=[k for k in req if not valid(row.get(k))]
    if missing:return {'state':'HOLD','why':'STOP_FORCE_WINDOW_UNMEASURED','missing':missing}
    q={k:float(row[k]['value']) for k in req}
    if q['weight_fraction_L']<0 or q['weight_fraction_L']>1 or any(q[k]<=0 for k in
            ('mass_kg','lever_L_mm','lever_R_mm','normal_min_required_N','normal_max_allowed_N','mu_L_dry','mu_R_dry','kt_L_N_per_mm','kt_R_N_per_mm','allow_rotation_deg')) or any(q[k]<0 for k in
            ('shaft_and_frame_one_direction_play_deg','shaft_and_frame_rotation_under_this_torque_deg','torque_demand_Nmm')):
        return {'state':'HOLD','why':'STOP_INVALID_SIGNED_INPUT'}
    N=[q['normal_L_min_N'],q['normal_R_min_N']]
    M=[q['normal_L_max_N'],q['normal_R_max_N']]
    if min(N)<q['normal_min_required_N'] or any(a<b for a,b in zip(M,N)):
        return {'state':'HOLD','why':'STOP_CENTER_OR_SINGLE_PAD_LOSS'}
    if max(M)>q['normal_max_allowed_N']:return {'state':'HOLD','why':'STOP_EXCESS_PRELOAD'}
    if q['hard_stop_margin_after_load_mm']<=0:return {'state':'HOLD','why':'STOP_END_MARGIN'}
    W=q['mass_kg']*9.80665*npair(q['weight_fraction_L'])
    mus=npair2(q['mu_L_dry'],q['mu_R_dry'])
    radii=q['lever_L_mm']+q['lever_R_mm']
    room=[(a*b)**2-c*c for a,b,c in zip(N,mus,W)]
    if min(room)<=0:return {'state':'HOLD','why':'STOP_TORQUE_SLIP','friction_squared_room_N2':room}
    maxT=radii*min([math.sqrt(f) for f in room])
    T=q['torque_demand_Nmm']; t=T/radii
    slipdeg=math.degrees(t*(1./q['kt_L_N_per_mm']+1./q['kt_R_N_per_mm'])/radii)
    motion=slipdeg+q['shaft_and_frame_one_direction_play_deg']+q['shaft_and_frame_rotation_under_this_torque_deg']
    reason='STOP_TORQUE_SLIP' if T>=maxT else 'STOP_COMPLIANCE_ANGLE' if motion>=q['allow_rotation_deg'] else None
    return {'state':'HOLD' if reason else 'PASS_THIS_MEASURED_COUPON_ONLY','why':reason,
            'usable_signed_orthogonal_axis_torque_Nmm':maxT,'predicted_small_angle_pad_compliance_deg':slipdeg,
            'directly_added_one_direction_total_deg':motion}
def npair(x):return npair2(x,1.-x)
def npair2(a,b):
    class F(tuple):
        def __rmul__(self,n):return n*self[0],n*self[1]
    return F((a,b))
def gate(data):
    rows=data.get('rows',[]) if isinstance(data,dict) else []
    got={}
    for q in rows:
        sign=(q.get('cube_delta_mm'),q.get('torque_sign')) if isinstance(q,dict) else None
        if sign in got:raise ValueError(f'duplicate measured condition {sign}')
        if sign is not None:got[sign]=q
    systems=[]
    for delta in OFFSETS:
        for sign in (-1,1):
            systems.append({'cube_delta_mm':delta,'torque_sign':sign,**examine(got.get((delta,sign),{}))})
    return {'state':'PASS_MEASURED_COUPON_ONLY' if all(q['state']=='PASS_THIS_MEASURED_COUPON_ONLY' for q in systems) else 'HOLD','orthogonal_only':True,
            'twist_about_clamp_axis_requires_direct_independent_wrench_test':True,
            'cannot_release_any_physical_or_powered_use':True,'conditions':systems}
if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else H/'measurement-template.json'
    print(json.dumps(gate(json.loads(path.read_text())),indent=2))
