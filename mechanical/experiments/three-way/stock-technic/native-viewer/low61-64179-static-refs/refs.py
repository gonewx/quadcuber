#!/usr/bin/env python3
"""Local Type-1 views of one fixed variant: never a mechanism or control entry."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys

import numpy as np

DONOR = "ec327a5e662312d97a0b615b47b3e2b069f6c96b549913b8041aafa4ed172864"
RENDER = "b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c"
ASSEMBLY = "4f0503a33656276ce9122ec1b71d478fbf6455b5227af53d4ef076549650d955"
WITHDRAW = "e18b28a92a6b6ed9599e323a65a757cc61b83a11aef18d397648c6b6e5fc280e"
COORDINATOR = "86bbda51a6a8f56837bf41fc6edae3082e41970a97b160b1213326e52db6d748"
CASE = "low61-V8-Z96-thin-noncollinear-64179-before-end-retainer"
MOVING = "rail112-replacement-3708"
STATES = {
    "v8-64179-nominal-zero": (0., "nominal only. Actual retained shaft position not established"),
    "v8-64179-slide-plus8": (8., "modeled displacement sample only. Both receiver zones still overlap axially"),
    "v8-64179-left-support-loss-plus30": (30., "RED. Axial overlap with new left receiver is lost; not complete removal"),
    "v8-64179-right-support-loss-minus30": (-30., "RED. Axial overlap with original right receiver is lost; not complete removal"),
}
LEFT = (20.8, 27.2)
RIGHT = (92.8, 99.2)
X = np.array([1., 0., 0.])


def require(predicate, why):
    if not predicate:
        raise ValueError(why)


def checked(path, sha):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha, f"wrong exact source: {path.name}")
    return raw


def load(a):
    helper = checked(a.late_refs, RENDER)
    del helper
    reuse = runpy.run_path(str(a.late_refs))
    donor = a.sources/"turntable/independent-61-M-X-slot-screen/slot.py"
    raw = checked(donor, DONOR)
    prefix, sep, _ = raw.decode().partition("\nreport=[]")
    require(sep, "source parser boundary changed")
    keep = sys.argv[:]
    keep_path = sys.path[:]
    ns = {"__file__": str(donor)}
    try:
        sys.argv = list(map(str, (donor, a.dock, a.correction, a.sweep, a.stock)))
        exec(compile(prefix, str(donor), "exec"), ns)
    finally:
        sys.argv = keep
        sys.path[:] = keep_path
    require("output-bearing-key" not in ns["W"], "mixed prior fixed trial key")
    return reuse, ns


def fixtures(ns):
    r, pin, I = (ns[k] for k in ("r", "pin", "I"))
    V = pin(np.array([[0,1,0],[0,0,1],[1,0,0]])) # [Z,X,Y]
    return {
        "left-base-15100": (15100, [40,24,80], r("z",-90)),
        "right-base-15100": (15100, [80,24,80], r("z",-90)),
        "left-base-2780": (2780, [36,24,80], I),
        "right-base-2780": (2780, [84,24,80], I),
        "left-upright-32316": (32316, [32,40,80], V),
        "right-upright-32316": (32316, [88,40,80], V),
        "left-11478": (11478, [38,48,96], r("z",-90)),
        "right-32316": (32316, [96,48,96], r("z",-90)),
        "left-root-Y48-32062": (32062, [32,48,80], I),
        "right-root-2780": (2780, [92,48,80], I),
        "noncollinear-64179": (64179, [24,40,96], V),
        "root32-extra-2780": (2780, [28,32,80], I),
        "rail88-old-3707": (3707, [68,48,88], I),
        MOVING: (3708, [64,48,112], I),
    }


def export(a):
    A = json.loads(checked(a.assembly, ASSEMBLY))
    D = json.loads(checked(a.withdraw, WITHDRAW))
    require(A["oldOutputBearingKeyOmitted"] and
            not any(D["signedLinearWithdrawalStrictTriangleWitnesses"]["new-3708-Z112"].values()),
            "upstream read-only counterexample not matched")
    reuse, ns = load(a)
    parts = fixtures(ns)
    nodes = {key:ns["node"](key, part, p, r) for key,(part,p,r) in parts.items()}
    bboxes = {}
    native = {key: ns["mesh"](n) for key,n in nodes.items()}
    for key in ("noncollinear-64179", "root32-extra-2780", MOVING):
        B=np.array(ns["bounds"](native[key]))
        require(np.allclose(B,A["AABBs_mm"][key],atol=1e-9,rtol=0), "not the exact tested native part: "+key)
        bboxes[key] = B.round(9).tolist()
    require(len(ns["W"])==132 and not (ns["W"].keys() & native.keys()), "unexpected reference set")
    fixture = ns["W"] | {k:v for k,v in native.items() if k != MOVING}
    shaft = native[MOVING]
    for delta in (-30.,30.):
        lo,hi = ns["bounds"](shaft)
        end = delta*X
        mn,mx=lo+np.minimum(end,0.),hi+np.maximum(end,0.)
        for key,T in fixture.items():
            a0,a1=ns["bounds"](T)
            if np.maximum(mn-a1,a0-mx).max()<=0.:
                require(ns["pressure"](shaft,T,end) is None, "new strict signed axial obstruction: "+key)
    db={reuse["canon"](k):v for k,v in ns["u"].b.ac.RAW.items()}
    raw = reuse["raw_triangles"](db)
    closures = reuse["recursive_authors"](db,[n["meshId"] for n in nodes.values()])
    fileout={}
    details={}
    ahead = bboxes[MOVING][0][0], bboxes[MOVING][1][0]
    require(np.allclose(ahead,(16.,112.),atol=1e-10,rtol=0.), "wrong exact axle")
    for key,(delta,note) in STATES.items():
        entries={}
        for id,n in nodes.items():
            shift=(X*delta if id==MOVING else np.zeros(3))
            p=np.array(n["position"])+shift
            part=n["meshId"]
            R=ns["Rotation"].from_quat(n["quaternion"]).as_matrix()
            entries[id]=reuse["ldraw"](part,p,R,native[id]+shift,raw(part),rh=True,colour=n["color"])
        reuse["NOTE"][key]="HOLD "+CASE+". "+note+"."
        ref,stat=reuse["render"](key,entries,closures)
        fileout[key+".ldr"]=ref
        lo,hi=ahead[0]+delta,ahead[1]+delta
        ov=lambda lips:round(max(0.,min(hi,lips[1])-max(lo,lips[0])),9)
        details[key]={
            **stat,
            "worldPlusX_DiagnosticOffsetMm":delta,
            "new64179Z112ProjectedBoreOverlapMm":ov(LEFT),
            "originalRight32316Z112ProjectedBoreOverlapMm":ov(RIGHT),
            "validAsMechanicalLimit":False,
        }
    require([(details[key]["new64179Z112ProjectedBoreOverlapMm"],
              details[key]["originalRight32316Z112ProjectedBoreOverlapMm"])
             for key in STATES]==[(6.4,6.4),(3.2,6.4),(0.,6.4),(6.4,0.)],"loss direction malformed")
    summary={
        "sameCaseOnly":CASE,"status":"HOLD","allSourcesAreNamedButWholeFixtureNotDisplayed":True,
        "sourceHashes":{"slot.py":DONOR,"static-fragments.py":RENDER,"assemblyLocal":ASSEMBLY,
                        "withdrawalLocal":WITHDRAW,"coordinatorRecordReportedNotOnDisk":COORDINATOR},
        "displayedRoots":list(parts),"onlyVariedPositionSourceInstanceID":MOVING,
        "untouchedStationaryRootCount":len(parts)-1,"collisionOpponentsNotAllDisplayed":len(fixture),
        "rolesNotDisplayed":["temporary Y36 32062 comparison","crop-external travellers",
                             "original 132 geometry nodes","cube / drive / actuator"],
        "closureContainsOnlyLocalReadOriginalMeshNotEmbedded":True,
        "nativeOmittedMesh11478License":[h for h in db["11478.dat"] if h.startswith("0 !LICENSE ")],
        "sourceGeometryOfBoresEvaluatedInEarlierLocalReviewOnly":True,
        "projectedThroatsMm":{"newLeft64179":list(LEFT),"oldRight32316":list(RIGHT)},
        "unboundedPhysicalRetention":False,
        "physicalMotionAccepted":False,"browserVerified":False,"noActionKeys":True,"interpolation":False,
        "limitPosesAreDiagnosticsNotStops":True,"exportedStates":details,
        }
    require(not a.output.exists() and not a.output.is_symlink(),"dry run requires a new output directory")
    for ref in fileout.values():
        require(all(x.split()[0] in ("0","1") for x in ref.decode().splitlines() if x),
                "type1-only output violated")
    a.output.mkdir()
    for name,ref in fileout.items():
        (a.output/name).write_bytes(ref)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("sources","stock","dock","correction","sweep","late-refs","assembly","withdraw","output"):
        p.add_argument("--"+key,required=True,type=lambda v:Path(v).resolve())
    try:
        print(json.dumps(export(p.parse_args()),indent=2,sort_keys=True))
    except (ValueError,OSError,KeyError,AssertionError) as e:
        print(f"HOLD: {e}",file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    sys.exit(main())
