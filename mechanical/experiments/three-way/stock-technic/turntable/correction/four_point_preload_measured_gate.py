#!/usr/bin/env python3
"""Record-only review of a genuinely unpowered four-end preload bench session."""
import math
ENDPOINTS=('lower_free','lower_driven','upper_free','upper_driven')
SIGNED_CASES=('outward_preload','adverse_inward','released_both_seated','turn_reaction_positive','turn_reaction_negative')
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def review(record):
    def no(why):return {'can_review':False,'why':why,'hardware_release':False,'sticker_changes':None}
    if not isinstance(record,dict) or record.get('source')!='measured_same_protected_unpowered_fixture':
        return no('CAD, motor command, catalogue and dummy records are not observations')
    if not all(record.get(k) is True for k in ('protective_fixture_installed','physical_actuators_power_isolated','oem_kit_exact_serial_verified')):
        return no('actual fixture, identification or electrical/mechanical isolation absent')
    cases=record.get('signed_direction_trials')
    if not isinstance(cases,dict) or set(cases)!=set(SIGNED_CASES):
        return no('outside, inward, release and both rotation reactions must be recorded')
    idmap={}
    for phase,v in cases.items():
        if not isinstance(v,dict) or set(v)!=set(ENDPOINTS):
            return no(phase+': missing independent free/driven witness')
        for k,x in v.items():
            f=u=m=s=t=None
            if isinstance(x,dict):
                f,u,m,s,t=[x.get(a) for a in ('outward_N','force_u_N','inward_mm','position_u_mm','verified_return_stroke_mm')]
            if not all(finite(y) for y in [f,u,m,s,t]):
                return no(phase+' '+k+': actual dimensions, both uncertainties or force unknown')
            i=x.get('channel_identity')
            if not isinstance(i,str) or not i or i in {v for key,v in idmap.items() if key!=k}:
                return no(phase+': duplicated or absent independent witness ID')
            if k in idmap and idmap[k]!=i:
                return no(phase+' '+k+': not traced to the same physical witness')
            idmap[k]=i
            ect=x.get('measured_min_operating_preload_required_N')
            w=x.get('verified_setup_and_wear_allowance_mm')
            if not finite(ect) or ect<=0 or not finite(w) or w<0:
                return no(phase+' '+k+': no actual requirement or setup wear budget')
            if not 0<=s<=.05 or not 0<=m+s<=.2:
                return no(phase+' '+k+': measurement leaves the conditional tooth fit window')
            if u<0 or f-u<ect:
                return no(phase+' '+k+': measured force fails required positive margin')
            if t-s<.25+w:
                return no(phase+' '+k+': insufficient measured return after setup and wear margins')
    if record.get('actual_positive_axial_and_adjuster_holds') is not True:
        return no('the adjustable shaft/collar can move after the measurements')
    return {'can_review':True,'why':'review qualified measurements only; independent N−1 enclosure and actual loaded machine acceptance are separate',
            'hardware_release':False,'sticker_changes':None}
if __name__=='__main__':
    import unittest,copy
    def f(k):
        # Synthetic tests only. No value here is a real force threshold.
        return dict(channel_identity=k,outward_N=2,force_u_N=.1,inward_mm=.08,position_u_mm=.02,
                    verified_return_stroke_mm=.4,measured_min_operating_preload_required_N=1.,
                    verified_setup_and_wear_allowance_mm=.03)
    def r():
        return dict(source='measured_same_protected_unpowered_fixture',protective_fixture_installed=True,
            physical_actuators_power_isolated=True,oem_kit_exact_serial_verified=True,actual_positive_axial_and_adjuster_holds=True,
            signed_direction_trials={k:{e:f(e) for e in ENDPOINTS} for k in SIGNED_CASES})
    class T(unittest.TestCase):
        def bad(self,phase,end,field,point):
            z=r();z['signed_direction_trials'][phase][end][field]=point;return review(z)
        def test_fake_nominal_disallowed(self):
            z=r();z['source']='planned_cad';self.assertFalse(review(z)['can_review'])
        def test_no_return_prewear_reserve(self):
            self.assertFalse(self.bad('outward_preload','upper_driven','verified_return_stroke_mm',.27)['can_review'])
        def test_actual_safety_lifecycle(self):
            z=r();v=review(z);self.assertTrue(v['can_review']);self.assertFalse(v['hardware_release']);self.assertIsNone(v['sticker_changes'])
        def test_data_unmeasured(self):
            self.assertFalse(self.bad('turn_reaction_positive','lower_driven','outward_N',None)['can_review'])
        def test_force_nominal_unspecified(self):
            self.assertFalse(self.bad('released_both_seated','upper_free','measured_min_operating_preload_required_N',None)['can_review'])
        def test_far_end_float_fault(self):
            self.assertFalse(self.bad('turn_reaction_negative','upper_free','inward_mm',.2)['can_review'])
        def test_shared_witness(self):
            self.assertFalse(self.bad('adverse_inward','upper_free','channel_identity','lower_free')['can_review'])
        def test_wrong_frame_acquisition(self):
            self.assertFalse(self.bad('adverse_inward','upper_free','channel_identity','substitute_camera')['can_review'])
        def test_unlocked_adjuster(self):
            z=r();z['actual_positive_axial_and_adjuster_holds']=False;self.assertFalse(review(z)['can_review'])
    unittest.main()
