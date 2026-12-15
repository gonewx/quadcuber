#!/usr/bin/env python3
"""Independent measured-return transition validator; cannot run actuators or write stickers."""
from dataclasses import dataclass,field
import math

ORDER=('confirm_handoff','clear_both_jaws','empty_return','verify_home')
STOP='HOLD_no_next_motion_no_release_no_sticker_update'
def num(x):return type(x) in (int,float) and math.isfinite(x)
@dataclass
class ReturnGate:
    ident:str
    max_age_s:float
    four_end_max_combined_mm:float=.20
    physical_release:bool=False
    index:int=0
    last_s:float=-math.inf
    reason:str|None=None
    identifiers:dict=field(default_factory=dict)
    def deny(self,reason):
        self.reason=reason
        return dict(accepted=False,next=STOP,reason=reason,hardwareCommand=False,stickerDelta=None)
    def check(self,t,phase,D):
        if self.reason:return self.deny(self.reason)
        if not num(t) or t<self.last_s or not num(self.max_age_s) or self.max_age_s<=0:
            return self.deny('invalid timestamp or unknown verified frame age')
        if self.index>=len(ORDER) or phase!=ORDER[self.index]:
            return self.deny('handoff, measurement, or motion sequence out of order')
        if not isinstance(D,dict) or D.get('run_id')!=self.ident:
            return self.deny('measurement not from this cycle')
        used=[]
        def get(k):
            r=D.get(k)
            if not isinstance(r,dict) or r.get('mode')!='independent_measured':return None
            z=r.get('time_s');u=r.get('channel')
            if not num(z) or not 0<=t-z<=self.max_age_s or not isinstance(u,str) or not u:
                return None
            if k in self.identifiers and self.identifiers[k]!=u:return None
            if u in used:return None
            self.identifiers[k]=u;used.append(u);return r
        catcher=get('post_loss_passive_catcher')
        # Required before any handoff AND throughout genuinely empty return.
        if not catcher or catcher.get('value')!='locked_and_physical_fit_tested':
            return self.deny('N−1 independent cage/catch not confirmed physically locked')
        for k in ('cup_support_A','cup_support_B'):
            x=get(k)
            if not x or x.get('value')!='seated_and_bearing':
                return self.deny('cup not currently confirmed by two independent load-bearing points')
        tray=get('actual_cup_state')
        if not tray or tray.get('value')!='qualified_pose_still':
            return self.deny('cup still moving or pose unknown')
        if phase=='confirm_handoff':
            for k in ('lower_free','lower_driven','upper_free','upper_driven'):
                x=get(k)
                if not x:return self.deny(k+' seat measurement absent or unverified')
                z=x.get('inward_mm');u=x.get('measurement_uncertainty_mm')
                if not (num(z) and num(u) and 0<=u<=.05 and z+u<=self.four_end_max_combined_mm and z+u>=0):
                    return self.deny(k+' seat/tilt outside measured safe commissioning limit')
                if x.get('value')!='preload_physically_retaining':
                    return self.deny(k+' positive preload witness absent')
        elif phase in ('clear_both_jaws','empty_return','verify_home'):
            for k in ('left_jaw_open','right_jaw_open'):
                x=get(k)
                if not x or x.get('value')!='clearance_verified_open':
                    return self.deny('one jaw not independently confirmed clear; do not retract carriage')
        if phase=='empty_return':
            r=get('actual_empty_return_state')
            if not r or r.get('value') not in ('moving_guarded','target_reached_measured'):
                return self.deny('actual empty return state not independently observed')
            if r.get('value')=='moving_guarded':
                self.last_s=t
                return dict(accepted=True,next='empty_return',hardwareCommand=False,stickerDelta=None)
        if phase=='verify_home':
            l=get('actual_rocker_home')
            if not l or l.get('value')!='home_stable_and_clear':
                return self.deny('home is not reported by a verified physical channel')
        self.index+=1;self.last_s=t
        return dict(accepted=True,next=ORDER[self.index] if self.index<len(ORDER) else 'unpowered_return_record_complete',
                    hardwareCommand=False,stickerDelta=None)
if __name__=='__main__':
    import unittest
    def r(k,z,t=1.0):return dict(channel=k,mode='independent_measured',time_s=t,value=z)
    def rows(t=1.0):
        R={'run_id':'sample-only','post_loss_passive_catcher':r('C','locked_and_physical_fit_tested',t),
           'cup_support_A':r('CupA','seated_and_bearing',t),'cup_support_B':r('CupB','seated_and_bearing',t),
           'actual_cup_state':r('Angle','qualified_pose_still',t),'actual_empty_return_state':r('RockerMotion','target_reached_measured',t),'left_jaw_open':r('L','clearance_verified_open',t),
           'right_jaw_open':r('R','clearance_verified_open',t),'actual_rocker_home':r('Home','home_stable_and_clear',t)}
        for k in ('upper_free','upper_driven','lower_free','lower_driven'):
            R[k]={**r(k,'preload_physically_retaining',t),'inward_mm':.08,'measurement_uncertainty_mm':.04}
        return R
    class GateTest(unittest.TestCase):
        def setUp(self):self.g=ReturnGate('sample-only',.2)
        def test_clean_return_never_applies_a_sticker_or_motor_command(self):
            for n,s in enumerate(ORDER):
                p=self.g.check(n+1,s,rows(n+1));self.assertTrue(p['accepted']);self.assertFalse(p['hardwareCommand']);self.assertIsNone(p['stickerDelta'])
            self.assertEqual(p['next'],'unpowered_return_record_complete')
        def test_unverified_catch(self):
            r0=rows();r0['post_loss_passive_catcher']['value']='model_only';self.assertFalse(self.g.check(1,ORDER[0],r0)['accepted'])
        def test_one_cup_sensor(self):
            r0=rows();del r0['cup_support_B'];self.assertFalse(self.g.check(1,ORDER[0],r0)['accepted'])
        def test_same_cup_sensor_not_redundant(self):
            r0=rows();r0['cup_support_B']['channel']='CupA';self.assertFalse(self.g.check(1,ORDER[0],r0)['accepted'])
        def test_ghost_open(self):
            self.assertTrue(self.g.check(1,ORDER[0],rows())['accepted'])
            r0=rows(2);r0['right_jaw_open']['mode']='commanded'
            self.assertFalse(self.g.check(2,ORDER[1],r0)['accepted'])
        def test_failure_stops_entire_return(self):
            self.assertTrue(self.g.check(1,ORDER[0],rows())['accepted'])
            r0=rows(2);del r0['cup_support_A'];self.assertFalse(self.g.check(2,ORDER[1],r0)['accepted'])
            self.assertFalse(self.g.check(3,ORDER[2],rows(3))['accepted'])
        def test_release_wrong_order(self):
            self.assertFalse(self.g.check(1,ORDER[2],rows())['accepted'])
        def test_stale_catch(self):
            self.assertFalse(self.g.check(1.5,ORDER[0],rows())['accepted'])
        def test_mid_return_requires_resampled_load_and_guard(self):
            self.assertTrue(self.g.check(1,ORDER[0],rows())['accepted'])
            self.assertTrue(self.g.check(2,ORDER[1],rows(2))['accepted'])
            r0=rows(3);r0['actual_empty_return_state']['value']='moving_guarded'
            self.assertEqual(self.g.check(3,ORDER[2],r0)['next'],'empty_return')
            r0=rows(3.1);del r0['post_loss_passive_catcher']
            o=self.g.check(3.1,ORDER[2],r0);self.assertFalse(o['accepted']);self.assertIsNone(o['stickerDelta'])
        def test_absent_return_encoder_cannot_jump_home(self):
            self.assertTrue(self.g.check(1,ORDER[0],rows())['accepted'])
            self.assertTrue(self.g.check(2,ORDER[1],rows(2))['accepted'])
            r0=rows(3);del r0['actual_empty_return_state']
            self.assertFalse(self.g.check(3,ORDER[2],r0)['accepted'])
        def test_far_end_float(self):
            r0=rows();r0['upper_free']['inward_mm']=.17;self.assertFalse(self.g.check(1,ORDER[0],r0)['accepted'])
    unittest.main()
