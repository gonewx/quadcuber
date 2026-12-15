#!/usr/bin/env python3
"""Bench-only predicate. Never switches powered or automatic motion on."""
import math
SEATS=('lower-driven','lower-free','upper-driven','upper-free')
def finite(v): return type(v) in (int,float) and math.isfinite(v)
def assess(bundle,now_s,stale_after_s):
    if not isinstance(bundle,dict) or bundle.get('revision')!='stock-3673-8p8-coupon':
        return False,'not the verified CAD variant'
    if not (finite(now_s) and finite(stale_after_s) and stale_after_s>0):
        return False,'no verified time-age budget'
    if bundle.get('mode')!='calibrated-independent-displacement':
        return False,'PWM/encoder alone do not read seating'
    for need in ('protected_bench','physical_preload','independent_keeper'):
        if bundle.get(need) is not True:return False,'requires '+need
    rec=bundle.get('seats')
    if not isinstance(rec,dict) or set(rec)!=set(SEATS):
        return False,'both ends of both racks required'
    def valid(o,limit,U,phase):
        if not isinstance(o,dict) or not isinstance(o.get('id'),str) or not o['id']:
            return False
        t,x,u=(o.get(k) for k in ('t','reading','uncertainty'))
        return all(finite(y) for y in (t,x,u)) and 0<=now_s-t<=stale_after_s and 0<=u<=U and (abs(x) if phase else x)+u<=limit and (phase or x+u>=0)
    seen=set()
    for k in SEATS:
        a=rec[k]
        if not valid(a,.20,.05,False):return False,k+' end too far inward, stale, or uncertainty too high'
        if a['id'] in seen:return False,'duplicate rack channel'
        seen.add(a['id'])
    o=bundle.get('independent_phase')
    if not valid(o,.75,.25,True) or o['id'] in seen:
        return False,'independent gear/rack phase absent or exceeds bench bound'
    return True,'measurement only; no powered movement or solve authorization'
if __name__=='__main__':
    from copy import deepcopy
    def record(k):return {'id':k,'t':1.,'reading':.06,'uncertainty':.01}
    good={'revision':'stock-3673-8p8-coupon','mode':'calibrated-independent-displacement',
          'protected_bench':True,'physical_preload':True,'independent_keeper':True,
          'seats':{k:record(k) for k in SEATS},'independent_phase':record('p')}
    assert assess(good,1.01,.025)[0]
    changes=(('mode','PWM'),('physical_preload',False),('revision','8p4'),('independent_keeper',False))
    for k,v in changes: assert assess({**good,k:v},1.01,.025)[0] is False
    for k,v in (('t',.9),('reading',.195),('id',SEATS[1])):
        n=deepcopy(good);n['seats'][SEATS[0]][k]=v
        assert assess(n,1.01,.025)[0] is False
    print('8/8 independent fail-closed predicate checks; no hardware/automatic release')
