"""Inspected geometry and acceptance envelope, not a motor permission."""
import front_lock as F
import json,math
from pathlib import Path
H=Path(__file__).resolve().parent
D=.10310633179079431
def free_window(total_signed_error, requirement=D):
    # clearance c selects both guarantee conditions; candidate width is open at upper end
    return [total_signed_error,requirement-total_signed_error] if 0<=total_signed_error<requirement/2 else None
def go():
    F.tests()
    q=[]
    for k in (F.FIXED,F.JAW):
        for v in (0.,.001,-.001,.002,-.002,.005,-.005,.01,-.01,.05,-.05):
            p=F.pure(k,0.,dx=v) if k==F.FIXED else F.pure(k,0.,d=v)
            assert (p is None)==(v==0.)
            q.append(dict(axis='X position residual' if k==F.FIXED else 'J jaw input displacement not rubber pad gap',target=k,signed_mm=v,strict_point_mm=p))
    value={}
    for e in (0.,.025,.04,.05,D/2,.06,None):
        value[str(e)]=None if e is None else free_window(e)
    assert free_window(D/2) is None and free_window(.06) is None
    data=dict(status='HOLD. no measured physical allowables and no hard sequencing force path',
        front_guard_mm=D,max_abs_signed_total_E_below_mm=D/2,examples=value,near_nominal_original_cross_profiles=q,
        recommended_signed_witness=[
        ['C at actual opposed hard faces, J fully open','bolt allowed to reach B=0 and achieve positive seating on both sides; sufficient force and support independently checked'],
        ['C intentionally shy by 0.103106 mm at stationary face, J fully open','cannot reach B=0 under calibrated commissioning force; no fallback cover rubbing'],
        ['C remains locked while J intentionally shy of opening by signed test amount','no B=0 crossing in either load direction; measure J at actual jaw datum, do not substitute actuator angle or flexible-pad impression'],
        ['C fixed at seated datum, J both signs about nominal and repeated loaded/unloaded','measure minimum and maximum physically allowed J, direction and force with stock parts; absent witness retains HOLD']],
        note='Micron-order rigid CAD mismatch here is not a LEGO tolerance. W=0 both overlap nominal 4mm before bevel; no measured holding force or collar pullout rating.')
    (H/'acceptance.json').write_text(json.dumps(data,indent=2)+'\n')
    print('11 signed points/side checked; physical allowance unknown.')
if __name__=='__main__':go()
