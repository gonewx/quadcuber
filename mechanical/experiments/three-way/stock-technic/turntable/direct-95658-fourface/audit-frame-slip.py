#!/usr/bin/env python3
"""Replays original native coupon numbers from an existing pinned repository MPD."""
import argparse,sys
from mpd_geometry import *
parser=argparse.ArgumentParser()
parser.add_argument('--mpd',default='-',help='Path to the exact known tracked MPD; default stdin.')
args=parser.parse_args()
load_pinned_mpd(args.mpd)
LARGE_HUB=o('99617c01')
LARGE_BODY=o('99550c01')
B=apply(o('39793'),rot('z',-90),[16.,0.,0.])
F=apply(o('64179'),rot('z',-90),[22.,0.,0.])
S=LARGE_BODY
R=LARGE_HUB
P={(y,z):apply(o('2780'),I,[12.,y,z]) for y,z in [(-8,0),(8,0),(0,-8),(0,8)]}
no_fit={'motorFixed':S,'motorTurntable':R,**{str(k):v for k,v in P.items()}}
neutral={n:h for n,m in {'driven39793':B,**no_fit}.items() if (h:=fast_test(F,m))}
assert not neutral
s={}
for ang in (-2.,-1.,-.1,0.,.1,1.,2.):
    f=apply(F,rot('x',ang),[0,0,0])
    s[str(ang)]={'realDriven39793':fast_test(f,B),'realStator':fast_test(f,S)}
assert s['-0.1']['realDriven39793'] and s['0.1']['realDriven39793']
free={}
for i in range(33):
    d=i/4.
    f=F+I[0]*d
    if k:=[(n,h) for n,m in {'driven39793':B,**no_fit}.items() if (h:=fast_test(f,m))]:
        free[str(d)]=k
assert not free
ret={}
for axis in (1,2):
    for sign in (-1,1):
        for i in range(401):
            d=i*.025*sign
            if (k:=fast_test(F+I[axis]*d,B)) is not None:
                ret[f'{axis}/{sign}']={'lastNonIntersectingSampleMm':round(d-sign*.025,6),
                    'firstStrictSampleMm':round(d,6),'strictXYZmm':k}
                break
assert ret['2/1']['firstStrictSampleMm']==8.425 and ret['2/-1']['firstStrictSampleMm']==-8.425
out={}
for ang in range(-180,181):
    if h:=fast_test(apply(F,rot('x',ang),[0,0,0]),S):out[str(ang)]=h
assert not out
m=max(0.,B[:,:,0].max()-F[:,:,0].min())
print(json.dumps({
'status':'HOLD_OPEN_FRAME_BIDIRECTIONAL_TORQUE_SHAPE_CANDIDATE_BUT_INDEPENDENT_AXIAL_SLIDE_OFF_AND_LATERAL_TRAVEL',
'exactUnaffectedParents':'95658/39793 + four 2780; no change to pin poses or motor geometry',
'onlyTrialAddition':'native 64179 centered at [22,0,0] rigid, same orientation relative to 39793',
'newFrameBoundsMm':bounds(F),'oldDrivenBlockBoundsMm':bounds(B),
'nominalAxialEnvelopeOverlapMm':m,
'frameHasNoAxialEnvelopeOverlapBeyondPositiveMm':m,
'wholePartNoUnintendedStaticInterference':neutral,
'signedRelativeTorqueContactByAngleOnly':s,
'axialUnseatCounterexample':{'initialToOutwardMm':[0,8],'stepMm':.25,'allFrozenComponentsChecked':True,'anyStrictSample':free,
'axialEnvelopeSeparationFrom39793AndPinTipsAfterPositive2Mm':True,'noForceOrToleranceClaim':True},
'centreSideShiftCounterexamples':ret,
'commonWholeRollToMotorStatorOnly':{'spanDeg':[-180,180],'stepDeg':1.,'sampleCount':361,'anyStrictSample':out,'notContinuous':True},
'hardwareOrRemoteChanges':False},indent=2))
