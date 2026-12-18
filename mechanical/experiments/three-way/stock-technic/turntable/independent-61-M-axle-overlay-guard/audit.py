#!/usr/bin/env python3
"""Read-only nominal proof that overlaying two frozen axle candidates is invalid."""
from pathlib import Path
import contextlib, hashlib, io, json, math, runpy, sys
import numpy as np

sources, *orig = [Path(x).resolve() for x in sys.argv[1:]]
if not __debug__:
    sys.exit("HOLD: run with native assertions enabled")
turntable=sources/"turntable"
bridge=turntable/"independent-61-M-short-output-bridge"/"bridge.py"
right=turntable/"independent-61-M-right-angle"/"right_angle.py"
old=turntable/"low61-split-crank-endpoints-hold"/"witness.json"
assert hashlib.sha256(right.read_bytes()).hexdigest() == "cf859cd02cea610ee0fd6b5aeaed64c30e2e3e107e020117c3a82d540386d81e"
assert hashlib.sha256(bridge.read_bytes()).hexdigest() == "14bef61e1c653f553d16b7cdfaeacc640e6f09063ddb256946e684d5dedbc9cb"
assert hashlib.sha256(old.read_bytes()).hexdigest() == "147bff8f0873109db5248966ff76817d44a5d7688f04b20604520647f89f81a1"
def replay(path, sha):
    buf = path.with_name("witness.json").read_bytes()
    assert hashlib.sha256(buf).hexdigest() == sha
    out = io.StringIO()
    old_args = sys.argv
    old_path = sys.path[:]
    try:
        sys.argv = list(map(str, (path, *orig)))
        with contextlib.redirect_stdout(out):
            namespace = runpy.run_path(str(path))
    finally:
        sys.argv = old_args
        sys.path[:] = old_path
    assert out.getvalue().encode() == buf, f"source replay differs: {path.name}"
    return namespace, json.loads(buf)

a, B = replay(bridge, "8eecacbade215de1c377af4f0302f82623fdde199e58b8b326806146afa4d111")
actual, right_witness = replay(right, "ba4141ed2ceb6f215eddbfc21a4e8bd25d5bfbb5473979907b77f71758271e9f")
assert len(right_witness["kinematicSamples"]) == 21
assert "output-bearing-key" not in actual["W"]
assert not any(right_witness[k] for k in ("completeAxisRetention","activeMClamp","measuredValidMotorPhase","physical"))
assert right_witness["axisWithdrawalRawNativeCrossings"] == {"-1": {}, "1": {}}

native = a["tri"]
M0 = a["br"]
node, mesh, bounds, r, pin, strict = [a[k] for k in ("node","mesh","bounds","r","pin","strict")]
shaft_basis = a["Rotation"].from_quat(r("z",90)).as_matrix()
flip = np.diag([1., -1., -1.])
def R(t):
    return np.array([[math.cos(t),0.,math.sin(t)],[0.,1.,0.],[-math.sin(t),0.,math.cos(t)]])
def rounded(k):
    return round(float(k), 10)
def rows(a):
    return np.round(a, 10).tolist()
stock_raw_x = np.array([1., 0., 0.])
assert np.allclose(shaft_basis @ flip @ stock_raw_x, (0,1,0))
center_lower=np.array([72.,8.,80.])
center_upper=np.array([72.,32.,80.])
center_shaft=np.array([72.,20.,80.])
trial_key=a["bridge"]["output-bearing-key"]
assert B["newStockPlacements"]["output-bearing-key"]["position"] == [72,12,80]
fixture_risks = [h["nativeFixturesCrossing"]["local-exact-axle"] for h in right_witness["kinematicSamples"]]
assert all(set(hit) == (set() if i == 10 else {"front-7L"}) for i,hit in enumerate(fixture_risks))
left0 = native("60483.dat")
assert len(left0)>0 and "axlehol4.dat" in a["records"]["s/60483s01.dat"]
raw_round=np.array([0.,0.,8.])
raw_bore=np.array([[0.,-4.,0.],[0.,4.,0.]])
assert np.allclose(M0 @ flip @ raw_round,[8.,0.,0.])
assert np.allclose(R(-math.pi/2) @ M0 @ flip @ raw_round,[0.,0.,8.])
assert np.allclose(shaft_basis @ flip @ [16.,0.,0.]+center_shaft,[72.,36.,80.])
old_data = json.loads(old.read_bytes())
old_axis_p = old_data["crank"]["axleMouths_mm"][0]
old_axis_v = np.array(old_data["crank"]["virtualAuditAxis"],float)
new_axis_v = np.array([0.,1.,0.])
normal=np.cross(old_axis_v, new_axis_v)
assert np.allclose(np.dot(old_axis_v,new_axis_v), 0.)
axis_distance = abs(normal @ (center_shaft-old_axis_p))/np.linalg.norm(normal)
assert axis_distance == 12.

def positive_ray_depth_hits(T, point, vec):
    # Point-in-stock-body diagnostic, use generic axis ray and dedup shared triangle faces.
    O=T[:,0]; E=T[:,1]-O; F=T[:,2]-O
    C=np.cross(vec,F); det=np.sum(E*C,axis=1)
    nz=np.abs(det)>1e-10
    safe=np.where(nz,det,1.)
    A=point-O; B=np.cross(A,E)
    u=np.sum(A*C,axis=1)/safe
    v=np.sum(B*vec,axis=1)/safe
    t=np.sum(B*F,axis=1)/safe
    good=nz & (u>=-1e-9) & (v>=-1e-9) & (u+v<=1.+1e-9) & (t>1e-9)
    return sorted(set(round(float(x),8) for x in t[good]))
test_point=np.array([72.137, 11.765, 80.213])
directions=np.eye(3)[[0,2]]
key_rays = [positive_ray_depth_hits(trial_key,test_point,v) for v in directions]
assert all(len(x)%2==1 for x in key_rays), key_rays
samples=[]
for i in range(21):
    L=39.5+.05*i
    theta=math.asin((40.-L)/8)
    T=R(theta)
    lowerR=T @ M0
    upperR=T @ R(-math.pi/2) @ M0
    low = lowerR @ flip @ raw_round + center_lower
    high = upperR @ flip @ raw_round + center_upper
    delta=8.-math.sqrt(64.-(L-40.)**2)
    assert np.allclose(low, [80.-delta,8.,L+40.], atol=1e-10)
    assert np.allclose(high,[112.-L,32.,88.-delta], atol=1e-10)
    # Angle is independently read out from each physical 8 mm hole vector,
    # not taken from its requested scalar once the curves are in world coordinates.
    e=low-center_lower; f=high-center_upper
    t_lo=math.degrees(math.atan2(-e[2],e[0])); t_hi=math.degrees(math.atan2(f[0],f[2]))
    assert abs(t_lo-t_hi)<1e-10 and abs(t_hi-math.degrees(theta))<1e-10
    L_bore=raw_bore @ (lowerR@flip).T+center_lower
    H_bore=raw_bore @ (upperR@flip).T+center_upper
    active = right_witness["kinematicSamples"][i]
    holds = {key: active["nativeJointPlacements"][key] for key in
             ("input-crank","upper-output-crank","local-exact-axle")}
    assert np.allclose([L,t_lo,high[0],high[2]],[active["inputL"],active["nominalAngleDeg"],*active["outputXYPlaneHoleXZ"]])
    for key, (part,c,v) in {
        "input-crank":("60483",center_lower,lowerR), "upper-output-crank":("60483",center_upper,upperR),
        "local-exact-axle":("3705",center_shaft,T@shaft_basis)
    }.items():
        check=holds[key]
        assert check["partId"] == part and np.allclose(check["position"],c)
        assert np.allclose(a["Rotation"].from_quat(check["quaternion"]).as_matrix(),v)
    shaft = mesh(holds["local-exact-axle"])
    shaft_y = np.array(bounds(shaft))[:,1]
    assert np.allclose(shaft_y, [4.,36.])
    shaft_rays = [positive_ray_depth_hits(shaft,test_point,v) for v in directions]
    assert all(len(x)%2==1 for x in shaft_rays), shaft_rays
    samples.append({"L_mm":rounded(L),"inputCheckedDeg":rounded(t_lo),"outputCheckedDeg":rounded(t_hi),
                    "inputRoundHole_mm":rows(low),"outputRoundHole_mm":rows(high),
                    "nativeHoleYIntervals_mm":[rows(np.sort(L_bore[:,1])),rows(np.sort(H_bore[:,1]))],
                    "blindOverlayConstructed":False,"positiveRaysThroughSharedBody_mm":shaft_rays})
assert all(len(b["outputCrank"]) == (i !=1) for i,b in enumerate(B["nativeOutputScreensIncludingAllRawFits"].values()))
K=np.array(bounds(trial_key))[:,1]
assert np.allclose(K,[4.,20.])
rpt={
 "hold":True,"confirmedIndependentEndpointMatricesNotActions":True,
 "published21StockRightAngleActualHash":"ba4141ed2ceb6f215eddbfc21a4e8bd25d5bfbb5473979907b77f71758271e9f",
 "oldTrialKeyIntentionallyExcludedInPublished21":True,"publishedRightAngleBothYWithdrawalsStrictCrossings":right_witness["axisWithdrawalRawNativeCrossings"],
 "published21AxleBearingMeshRisk":{"partID":"front-7L","strictCrossingPoseCount":sum(bool(r) for r in fixture_risks),"totalPoseCount":len(fixture_risks),"centerPoseStrictCrossing":bool(fixture_risks[10]),
 "physicalBearingInterferenceOrKeyTorqueEstablished":False},
 "published14StockBridgeActualHash":"8eecacbade215de1c377af4f0302f82623fdde199e58b8b326806146afa4d111",
 "priorSplitAxisComparison":{"axisSeparationDegrees":90.,"minimumAxesDistance_mm":axis_distance},
 "existing32062UnchangedYSpan_mm":rows(K),"candidate3705YSpan_mm":rows(shaft_y),
 "whyNoOverlay":"3705 and old fixed 32062 cannot be simultaneously installed at the common axis. They are not both in the published 21.",
 "sharedInteriorProbeRaysInAnalysisWorld_XYZ":rows(directions),
 "oldKeyAndCandidateShaftSharedInteriorTestPoint_mm":rows(test_point),
 "oldKeyPositiveRayIntersections_mm":key_rays,
 "bridgeThreeFrozenCrankStaticKeyCrossings":{L:("output-bearing-key" in z["outputCrank"]) for L,z in B["nativeOutputScreensIncludingAllRawFits"].items()},
 "bridgePinWrongOrderCollision":bool(B["backLongPinIfDiagonalIsAlreadyFitted"]),
 "angleSamples":samples,"hardStop":False,"independentRetainer":False,
 "mountedServo":False,"hardwareVerified":False,"button":None,
 }
print(json.dumps(rpt,sort_keys=True,indent=2))
