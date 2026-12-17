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
LARGE=o('95658')
M=LARGE_BODY;R=LARGE_HUB
B=apply(o('39793'),rot('z',-90),[16.,0.,0.])
ports=[(-8,0),(8,0),(0,-8),(0,8)]
P={str((y,z)):apply(o('2780'),I,[12,y,z]) for y,z in ports}
ox=np.array([1.,0.,0.])
def found(t,u):return fast_test(t,u)
tight={}
for y,z in ports:
    k=str((y,z));p=P[k]
    rr=np.linalg.norm(p[:,:,1:]-[y,z],axis=2).max(1)
    A=p[(rr>2.42)&(p[:,:,0].max(1)<=4.800001)]
    C=p[(rr>2.42)&(p[:,:,0].min(1)>=19.199999)]
    assert len(A)==len(C)==104
    rays={}
    for dy,dz in [(.028,2.51),(.128,-2.51),(2.51,.029),(-2.51,.129)]:
        rays[str((dy,dz))]={n:ray_x(t,y+dy,z+dz).tolist() for n,t in [
                ('integralMotorHub',R),('actualPin',p),('separateDrivenBlock',B)]}
    pop={}
    for d in (-.10,-.01,0.,.01,.05,.10,.20,.40):
        pop[str(d)]={'motorBoreFarLip':found(A+ox*d,R),'drivenBlockFarLip':found(C-ox*d,B)}
    assert all(v is None for v in pop['0.0'].values())
    assert all(v is not None for v in pop['0.01'].values())
    # Relative motor/block angular displacement with the pin attached first to
    # either member; the whole rigid pin already has intended press-rib contact,
    # so do not call these all a new interference or measured torque margin.
    side={}
    for a in (-1.,1.):
        q=rot('x',a)
        t=apply(p,q,[0,0,0])
        side[str(a)]={'pinShiftedWithDrivenBlockVersusHub':found(t,R),
                     'pinStaysWithHubVersusShiftedDrivenBlock':found(p,apply(B,q,[0,0,0])),
                     'relativeTangentialMoveAtR8NormMm':2*8*math.sin(abs(math.radians(a))/2)}
    tight[k]={'sourceProfileRays':rays,'pinNativeBoundsMm':bounds(p),'pureCollarIsolation':pop,
      'nominalWholePinNativeFitIntersectionKeptVisible':{'hub':found(p,R),'driven':found(p,B)},
      'signedNominalRelativePhaseContactCandidatesOnly':side}
compression={str(d):{'blockVsIntegralHub':found(B+ox*d,R),'blockVsStator':found(B+ox*d,M)}
             for d in (-.4,-.2,-.1,-.05,-.01,0.,.01,.10,4.,8.,16.)}
assert compression['-0.01']['blockVsIntegralHub'] is not None
assert compression['0.0']['blockVsIntegralHub'] is None
# Sweep the five added exact native pieces against the stationary motor shell.
# Do not count the existing rotating motor hub as new or reuse 600/other frame.
outside={'block39793':B,**P}
first=[]
for i in range(-360,361):
    a=i/2.;Q=rot('x',a)
    for name,m in outside.items():
        if w:=found(apply(m,Q,[0,0,0]),M):first.append([a,name,w])
assert not first
# Representative single-axis seating when the four pins were placed in the block
# before approaching the motor. Rib/collar collision vs *intended* hub is recorded.
insert={}
for i in range(64,-1,-1):
    d=i/4.
    remain={}
    nonfit={}
    for n,v in outside.items():
        if h:=found(v+ox*d,M):nonfit[n]=h
        if h:=found(v+ox*d,R):remain[n]=h
    if nonfit or remain:
        insert[str(d)]={'unexpectedStator':nonfit,'intendedInterfacesNeedElasticity':remain}
assert not any(v['unexpectedStator'] for v in insert.values())
assert insert
orth={}
for label,position,Q in [
   ('+Y',[16.,12.,0.],rot('z',90)),('-Y',[16.,-12.,0.],rot('z',90)),
   ('+Z',[16.,0.,12.],rot('y',-90)),('-Z',[16.,0.,-12.],rot('y',-90))]:
    p=apply(o('2780'),Q,position)
    orth[label]={'candidateCenter':position,'nativeExistingAxialPinIntersections':
                  {n:h for n,t in P.items() if (h:=found(p,t))}}
assert all(v['nativeExistingAxialPinIntersections'] for v in orth.values())
rad=max(float(np.linalg.norm(a[:,:,1:],axis=2).max()) for a in outside.values())
L,H=bounds(LARGE)
C=[[min(L[0],B[:,:,0].min()),min(L[1],-rad),min(L[2],-rad)],
   [max(H[0],B[:,:,0].max()),max(H[1],rad),max(H[2],rad)]]
report={
  'status':'HOLD_LOCAL_DIRECT_MOLDED_FLANGE_AND_EIGHT_SHOULDER_INTERFACES_NO_COMPLETE_CUP_OUTPUT',
  'nativeParts':'95658 original EV3 large; per face OEM molded 99617/54725 with four R8 bores, rotates as native assembled 99617c01, one stock 39793, 4 stock 2780, no additional motor or 60483 or independent loose driven gear at this stage',
  'integralMoldedFaceX':12.,'axisOfMotorAndDrivenPlate':'X',
  'truePortCenterYZ':ports,'drivenBlockTrueBoundsMm':bounds(B),
  'pinLipXLeftAndRightMm':[[4.,4.8],[19.2,20.]],'endCollarNativeRadiusMm':2.6,
  'nativeCylindricalBoreNominalRadiusMm':2.4,'notTolerance':True,
  'twoIndependentEscapeModesAtEachConnectingPin':tight,
  'axialCompressionAtBlockAndIntegralHub':compression,
  'wholeSignedAngleAgainstRealStator':{'angleMin':-180.,'angleMax':180.,'stepDeg':.5,'sampleCount':721,'partCount':len(outside),'strictUnexpectedPairs':first,
                                      'nominalSampleOnly':True},
  'incomingBlockWithFourPinsFixedTogether':{'fromOutwardXmm':16.,'stepMm':.25,'sampleCount':65,
      'rigidActualIntendedSnapCrossings':insert,'reverseUsesSameGrossSpaceOnly':True,
      'actualFlexibilityAndRemovalForceNotKnown':True},
  'conditionalUnavailableOrthogonalPortsWithExactlyTheseFourAxialPins':orth,
  'localOutputPortLimit':'Central X port is round; all four eccentric axial ports end at X20 with the four 2L pins flush, no extra shaped external extension exists in this sample. Orthogonal trial ports obstructed.',
  'continuousGeometricBoundOnAddedRotatingRadiusMm':rad,
  'stockMotorAndNewMovingPiecesSweptBoxBeforeBaseWiringOrLoadMm':C,
  'oneLargeEV3ForLocalBInput':True,
  'missing':'Test actual elastic seating/removal both sides with power off if independently approved, signed axial pull / torque tolerances and duty; stator support to true base, axis relocation vs actual cube sweep, held-cube transfer, sensing and all operational permissives. No 600 or exterior stage joined.',
  'physicalOrRemoteChanges':False}
print(json.dumps(report,indent=2))
