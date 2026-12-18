#!/usr/bin/env python3
"""Independent native false-ready witnesses, not physical custody or a release."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys

import numpy as np

Z=np.array([0.,0.,1.])
PIN={
 "bed":"120cd8ba3ff9a685c1086340ed75ce8974ab7f29975f0246d789932f03a1e9d5",
 "shock":"ac4492b97d239760812fcbba97c65ea93f29132de8a6a347dcda7457f4bbaa4d",
 "shockWitness":"687dab3676616104e1ad9e278b7f1e2ad83e0fee3b83c3f45874fee65050011d",
 "cage":"696b2d99d6b3742787a0c081027ad4f0506bd13219be7aa1e509b03e0fc48bfb",
 "cageWitness":"c61e69585db53a7804f3f47fc87e28dc3f29375d1bef0e816dacf7e6d23f6a16",
}
def need(ok, text):
    if not ok: raise ValueError(text)

def data(f,key):
    b=f.read_bytes()
    need(sha256(b).hexdigest()==PIN[key],"source byte identity mismatch: "+key)
    return b

def native(script,key,args):
    data(script,key)
    original_args,original_path=sys.argv,list(sys.path)
    out=io.StringIO()
    try:
        sys.argv=[str(script),*map(str,args)]
        with redirect_stdout(out):
            state=runpy.run_path(str(script))
    finally:
        sys.argv=original_args
        sys.path[:]=original_path
    need(out.getvalue().encode()==data(script.with_name("witness.json"),key+"Witness"),
         "native mechanical source no longer reproduces: "+key)
    return state

def zrange(t):
    z=t[:,:,2]
    return np.array([z.min(),z.max()])

def affine_edge_triangle(edges_of, faces, dz0, velocity, kind):
    # For a translated edge and fixed triangle, solve [t,u,v] relative to an actual collision.
    # Coefficients are affine in additional displacement, not interpolation of mesh/poses.
    # The opposite relative motion handles the fixed-edge/moving-face pairing.
    a=edges_of.reshape(-1,3); b=np.roll(edges_of,-1,axis=1).reshape(-1,3)
    s=a+dz0*velocity;e=b+dz0*velocity
    low=faces.min(1); hi=faces.max(1)
    guard=2e-4
    best=None
    for i in range(len(s)):
        idx=np.flatnonzero((low<=np.maximum(s[i],e[i])+1e-8).all(1)&(hi>=np.minimum(s[i],e[i])-1e-8).all(1))
        for j in idx:
            p=faces[j]
            mat=np.column_stack((e[i]-s[i],p[0]-p[1],p[0]-p[2]))
            if abs(np.linalg.det(mat))<1e-9: continue
            value=np.linalg.solve(mat,p[0]-s[i])
            dv=np.linalg.solve(mat,-velocity)
            t,u,v=value; dt,du,dv1=dv
            distances=np.array([t,1-t,u,v,1-u-v])-guard
            derivatives=np.array([dt,-dt,du,dv1,-du-dv1])
            if min(distances)<=1e-7: continue
            # Use a symmetric interval strictly within the affine open inequalities.
            radius=min([d/abs(k) for d,k in zip(distances,derivatives) if abs(k)>1e-12]+[50.])
            safe=np.floor(radius*0.90*1000)/1000
            if safe<=0 or (best is not None and safe<=best["radiusMm"]): continue
            best={"radiusMm":float(safe),"kind":kind,"edgeIndex":i,"triangleIndex":int(j),
                  "parametersAtSeed":np.round(value,12).tolist(),"parameterSlopePerMm":np.round(dv,12).tolist(),
                  "minimumSlackAtIntervalEnds":round(float(np.min(distances-np.abs(derivatives)*safe)),12)}
    return best

def low(z):
    p=z["p"]; U=z["U"]; up=z["outer"]; seed=8.4
    axisPin=zrange(p); axisCylinder=zrange(U); axisUp=zrange(up)
    separation=axisPin[0]+seed-axisCylinder[1]
    need(separation>0,"not a guaranteed separated cylinder axis projection")
    need(z["strict"](p+seed*Z,up) is not None and z["strict"](p+seed*Z,U) is None,
         "reported outer-only strict crossing changed")
    w=[affine_edge_triangle(p,up,seed,Z,"moving pin edge / fixed upright triangle"),
       affine_edge_triangle(up,p,seed,-Z,"fixed upright edge / moving pin triangle")]
    w=max((q for q in w if q), key=lambda q:q["radiusMm"],default=None)
    need(w is not None,"no robust local strict edge/triangle witness")
    # Stay strictly beyond the end of the cylinder. Clip for finite verified Z, not load capacity.
    radius=min(w["radiusMm"],float(np.floor(separation*.90*1000)/1000))
    lo,hi=round(seed-radius,9),round(seed+radius,9)
    need(radius>0 and axisPin[0]+lo>axisCylinder[1],"empty analytic fault interval")
    need(all(z["strict"](p+q*Z,up) is not None and z["strict"](p+q*Z,U) is None for q in (lo,hi)),
         "analytic interval endpoints did not match the exact native predicate")
    return dict(sourceZone="low61 right U only; original OEM32054 and 4255",seedOffsetZmm=seed,
                nominalProjectionRangesZmm={"pin":np.round(axisPin,9).tolist(),"cylinder":np.round(axisCylinder,9).tolist(),"upright":np.round(axisUp,9).tolist()},
                cylinderProjectionStrictlyDisjointForZOffsetGreaterThanMm=round(float(axisCylinder[1]-axisPin[0]),9),
                crossingWitnessOfUpright=w,sameFaultDemonstratedOnClosedIntervalZOffsetMm=[lo,hi],
                minimumPositivePinToCylinderProjectionGapMm=round(float(axisPin[0]+lo-axisCylinder[1]),9),
                noInferenceOfLoadCapacityOrInsertionProcedure=True)

def palm(z):
    G=z["G"]; bundle=z["bundle"]; proof=z["capture"]
    checked={}
    for signed in (-2.125,2.125):
        r=proof[signed]
        lost=r["lostOriginalFootprintsWithZGapMm"]
        need(not r["strictBodyCrossingAgainstCage"] and len(lost)==2,"palm side red pose changed")
        result={}
        for axle in lost:
            original=zrange(bundle[axle])
            seat_name="seat/-1" if original[0]<-4 else "seat/1"
            stool=zrange(G[seat_name])
            bound=stool[1]-original[0] if signed>0 else original[1]-stool[0]
            gap=abs(signed)-bound
            need(bound>0 and abs(gap-lost[axle])<1e-10,"wrong shared axis red evidence")
            result[axle]={"actualSeatID":seat_name,"axisProjectionStrictlyDisjointForAbsoluteZOffsetGreaterThanMm":round(float(bound),9),
                          "sampledGapMm":round(float(gap),9)}
        checked[str(signed)]=result
    return {"faultposesByWorldZOffsetMm":checked, "anyStrictCageMeshCrossingAtEitherFaultSample":False,
            "wholePairLostAtEachFaultSample":True,"testedMotionBetweenPoints":False,
            "g2HoldingOrOriginalFullWristCovered":False}

def four(report):
    dims=[]
    need(not report["positive_rotor_permission"] and report["hardware_commands"]==0,"changed bed scope")
    for h,v in report["two_independent_fixed_station_constructions"].items():
        k=v["independent_longer_rocker_with_captive_latch_candidates"]
        need(k["geometric_counterexample_keeper_and_both_real_bolts_can_close_without_any_tray_present"]==[],
             "empty false-closure witness changed")
        area=v["actual_true_native_compression_chain_patch_area_mm2"]
        dims.append({"independentFixtureH":float(h),"contactPlaneVmm":v["fixed_bed_dock_V_plane"],
                     "trayFootPlaneNominalMm2IfPresent":[round(area["tray-to-land-8"],6),round(area["tray-to-land+8"],6)],
                     "bothKeepersAndBoltsCanBeClosedStaticallyWithTrayAbsent":True,
                     "independentWitnessOfBothSidesBearing":False})
    return {"fixedFixtureCases":dims,"closingSweepWithNoTrayProvedByThisNegative":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("bed-report","shock-source","cage-source","dock","correction","sweep","stock","extractor"):
        p.add_argument("--"+k,required=True,type=lambda v:Path(v).absolute())
    a=p.parse_args()
    try:
        bed=four(json.loads(data(a.bed_report,"bed")))
        table=low(native(a.shock_source,"shock",(a.dock,a.correction,a.sweep,a.stock)))
        hand=palm(native(a.cage_source,"cage",(a.stock,a.extractor)))
        json.dump({"hold":True,"actuatorCommands":0,"wholeMachineTrajectoryProved":False,
          "sourceCommit":"3a968b2065c71fb2e19caae1c4b40c9eb6d06676","frozenSourceSHA256":PIN,
          "independentPartialModelsOnly":{"fourArm":bed,"turntable":table,"inHand":hand},
          "sharedDecisionBoundary":"A closed or present index in one member is not proof of a connection to the actual loaded mate; require separate evidence of true per-side reaction and locked engagement before letting existing support go."},sys.stdout,indent=2,allow_nan=False)
        sys.stdout.write("\n")
    except (ValueError,KeyError,AssertionError,OSError) as e:
        print("HOLD: "+str(e),file=sys.stderr)
        return 3
    return 0

if __name__=="__main__":sys.exit(main())
