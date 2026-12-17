#!/usr/bin/env python3
"""Independent Git-only equivalence check, not raw 11478 triangle identity."""
import argparse,sys,itertools
from pathlib import Path
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--mpd',default='-')
parser.add_argument('--geometry',type=Path,default=here.parent/'direct-95658-fourface')
args=parser.parse_args()
sys.path.insert(0,str(args.geometry.resolve()))
from mpd_geometry import *
load_pinned_mpd(args.mpd)
layout=json.loads((here/'pose-Z32-45.json').read_text())
assert len(layout)==45
T={k:apply(o(v['partId']),np.array(v['rotationMatrix']),v['xyzMm']) for k,v in layout.items()}
ROTOR={k:v for k,v in T.items() if not (k.startswith('ear:') or k in ('nativeMotor','statorSill'))}
B={k:v for k,v in T.items() if v[:,:,1].min()<44.-1.e-8 and v[:,:,1].max()>40.+1.e-8}
ROTOR_BAND={k:v[(v[:,:,1].min(1)<44.-1.e-8)&(v[:,:,1].max(1)>40.+1.e-8)] for k,v in ROTOR.items()}
rads={k:float(np.linalg.norm(v[:,:,[0,2]],axis=2).max()) for k,v in ROTOR_BAND.items() if len(v)}
rad=max(rads.values())
assert abs(rad-39.368950385805306)<1.e-6
cases={}
W={}
for x in (-24.,24.):
    ear=apply(o('11478'),I,[x,42.,0.])
    bb=bounds(ear)
    G=(bb[0][0],bb[1][0])
    # The whole translated ear X slab stays between real receiving frame and
    # actual sidewall. Use the conservative bounding X of all parts that can
    # overlap the open vertical band, not just some parts selected by name.
    margins={}
    for k,v in B.items():
        b0,b1=bounds(v)
        margins[k]=round(max(G[0]-b1[0],b0[0]-G[1]),8)
    assert min(margins.values())==.4
    rays={str(z):ray_x(ear[:,:,[1,0,2]],x+1.19,z).tolist() for z in (-11.27,11.27)}
    assert all(y[-1]==44. for y in rays.values())
    sides={}
    for sign in (-1.,1.):
        path={}
        for step in range(225):
            z=sign*step*.25
            t=ear+[0.,0.,z]
            hit={k:h for k,v in B.items() if (h:=fast_test(t,v)) is not None}
            if hit:path[str(z)]=hit
        assert not path
        # Record an actual attempted early turn, not a clearance claim from
        # a small relative load/unload observation.
        witness={}
        t48=ear+[0.,0.,sign*48.]
        for angle in range(-180,181,5):
            z=rot('y',angle)
            if hw:={k:h for k,v in ROTOR_BAND.items() if len(v) and (h:=fast_test(t48,apply(v,z,[0.,0.,0.]))) is not None}:
                witness[str(angle)]=hw
        assert witness
        t56=ear+[0.,0.,sign*56.]
        outside={}
        for angle in range(-180,181,5):
            z=rot('y',angle)
            if hw:={k:h for k,v in ROTOR_BAND.items() if len(v) and (h:=fast_test(t56,apply(v,z,[0.,0.,0.]))) is not None}:
                outside[str(angle)]=hw
        assert not outside
        sides[str(sign)]={'standingSameHeightEnterReverseAndLeaveSignedZ56mm225Samples':path,
            'actualD5degAngleControlIfOnlyWithdrew48mm':witness,
            'fullSignedHalfCircleAtParkY42Z56SampleStrictPairs':outside}
    minX=min(abs(x) for x in G)
    assert minX==20.4
    W[str(x)]={'originalSupportFaceY44CrossSectionSamples':rays,
             'actualXBandConservativeMarginAgainstEachExistingPartThatCouldOverlapY':margins,
             'trueEarInputBounds':bb,'eachSignedRoute':sides}
    cases[str(x)]={'radialLowerBoundAtPark56Mm':math.hypot(minX,56.-19.6),
                  'minSufficientOutwardZShiftForRadialProofMm':19.6+math.sqrt(rad*rad-minX*minX),
                  'park56ContinuousClearanceBoundFromRotorMm':math.hypot(minX,56.-19.6)-rad}
now={'status':'HOLD_TWO_NATIVE_SIDE_SUPPORT_EARS_WITH_SAME_PLANE_Z_EXIT_GAP_BUT_NO_REAL_SUPPORT_MOUNT_OR_A_DRIVE',
 'stockOnlyAndSameReceiver45':'Same native 11478 pair moved to X +/-24 (not the earlier central variant) and no substitution to the pre-existing cup.',
 'staticVesusLocalOtherStation':W,
 'declaredY40To44RelevantSweptRotorRadiusUpperBoundsMm':rads,
 'continuousBoundsAtOppositeOutwardPark':cases,
 'sectionBetweenActualParts':'Ear x20.4..27.6 mirrored, stays outside x20 frame and inside x28.4 side wall. Strict section separated in X for every Z along the Y42 corridor. Boundary Y44 may coincide with another face; no positive vertical assembly tolerance.',
 'entryAndHandoff':'Docked centre Y42 yields two real Y44 material bands. First let closed bottom cup prove own support independently without requiring either ear; only then move one ear out, prove custody unchanged, move the other, observe both clear; an isolated remaining ear lies entirely to one side of the nominal centre and cannot imply stable support.',
 'BNoTurnUntilParked':'At Z48 at least one signed yaw hard contact exists; Z56 gives individual local continuous separation while parked, but this proof excludes real A supports, cables, cube shocks and the exterior bed.',
 'unknown':'Actual carrier and independent force path for both ears, true A linkage with >=56 mm and sequenced stops coupled to neither an extra motor nor release, user cube plane/mass/support contact and passive fallback.',
 'noUserHandlingOrHardwareOrRemoteWrite':True}
print(json.dumps(now,indent=2))
