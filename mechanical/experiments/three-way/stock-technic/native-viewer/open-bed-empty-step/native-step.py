#!/usr/bin/env python3
"""Two inspected same-parent empty-bed states; continuous geometry, never powered control."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from math import floor
from pathlib import Path
import runpy
import sys

import numpy as np

FRAME0="four-open-bed-h0-empty-W0"
FRAME2="four-open-bed-h0-empty-W2"
TRAY="audit:compact-empty-tray/h0/d20"
FIXED="audit:fixed-open-bed/h0/d20"
AXIS=np.array([0.,0.,1.])
DELTA=2.0*AXIS
BED_AUDIT="ac3266f078eefd926da57d301a30f5f7760435d1a84c14d8dd1ceca09f7ded9c"
BED_REPORT="120cd8ba3ff9a685c1086340ed75ce8974ab7f29975f0246d789932f03a1e9d5"
LATE_REFS="b4a1b460fc81067aa1d771889edec3381f2f52b52c203c90a5384021b9f2a16c"

def need(ok,why):
    if not ok: raise ValueError(why)

def pin(f,sha):
    b=f.read_bytes()
    need(sha256(b).hexdigest()==sha,"wrong exact native source: "+f.name)
    return b

def cross2(a,b):
    return float(a[0]*b[1]-a[1]*b[0])

def area(p):
    if len(p)<3:return 0.
    return .5*sum(cross2(a,b) for a,b in zip(p,np.roll(p,-1,axis=0)))

def clipping(poly,t):
    for a,b in zip(t,np.roll(t,-1,axis=0)):
        if not len(poly): break
        out=[]
        for x,y in zip(poly,np.roll(poly,-1,axis=0)):
            u=cross2(b-a,x-a);v=cross2(b-a,y-a)
            if u>=0:out.append(x)
            if (u>=0)!=(v>=0):out.append(x+(y-x)*u/(u-v))
        poly=np.asarray(out).reshape(-1,2)
    return poly

def faces(T):
    ix=np.flatnonzero((np.abs(T[:,:,1]-64)<1e-9).all(1))
    M=T[ix][:,:,[0,2]]
    return [(int(i),t if area(t)>0 else t[::-1]) for i,t in zip(ix,M) if abs(area(t))>1e-10]

def support(foot,land):
    # V down: the literal extremal planes meet, not an internal pair through solid volume.
    need(abs(foot["bb"][1,1]-64.)<1e-9 and abs(land["bb"][0,1]-64.)<1e-9,"not matching exposed V64 planes")
    stationary=faces(land["tri"]); moving=faces(foot["tri"])
    bounds=np.array([(f.min(0),f.max(0)) for _,f in stationary])
    best=None
    for n,M in moving:
        M2=M+[0.,2.]
        lo=np.maximum(M.min(0),M2.min(0));hi=np.minimum(M.max(0),M2.max(0))
        for j in np.flatnonzero((np.maximum(lo,bounds[:,0])<np.minimum(hi,bounds[:,1])).all(1)):
            a,S=stationary[j]
            Q=clipping(clipping(S,M),M2)
            measure=area(Q)
            if measure>0 and (best is None or measure>best[0]+1e-12):
                best=measure,a,n,Q,S,M,M2
    need(best is not None,"no support patch across the entire native segment")
    whole,a,n,Q,S,M,M2=best
    # Shave the witness polygon inward; its vertices must strictly lie in all three triangles.
    mean=Q.mean(0); P=mean+.9*(Q-mean)
    slack=min(cross2(b-a,p-a) for tri in (S,M,M2) for a,b in zip(tri,np.roll(tri,-1,axis=0)) for p in P)
    need(slack>1e-9 and area(P)>.07,"no strict shared support-area certificate")
    # For each point p, membership in M and M+2W implies membership in M+wW by convexity.
    return {"fixedTriangleIndex":a,"movingTriangleIndex":n,
            "sharedPatchAreaCertifiedLowerMm2":floor(area(P)*1e6)/1e6,
            "unshavedEndpointIntersectionAreaMm2":round(whole,9),
            "conservativeCommonPatchPolygonUWmm":P.round(10).tolist(),"planeVmm":64,
            "minFixedAndEndpointTriangleCrossSlack":round(slack,12),
            "planeNormalOnlyNoLoadOrAntiLift":True}

def span(moving,fixed):
    names=list(fixed)
    A=np.array([fixed[k]["bb"] for k in names])
    tangencies=[];closest=[]
    for k,v in moving.items():
        lo,hi=v["bb"]; lo=lo+np.minimum(0.,DELTA);hi=hi+np.maximum(0.,DELTA)
        gap=np.maximum(lo-A[:,1],A[:,0]-hi).max(1)
        need(float(gap.min())>=-1e-9,"unproved continuous envelope near "+k)
        tangencies.extend([k,names[i]] for i in np.flatnonzero(np.abs(gap)<=1e-9))
        p=np.flatnonzero(gap>1e-9)
        if len(p):
            j=int(p[np.argmin(gap[p])])
            closest.append((float(gap[j]),k,names[j]))
    gap,body,reference=min(closest)
    return {"movingVsFixedPairs":len(moving)*len(fixed),
            "lowerBoundAllPairsMm":0. if tangencies else round(gap,9),
            "anyNegativeSweptBound":False,"zeroMarginPairs":sorted(tangencies),
            "closestStrictlyPositivePair":{"sourceIDs":[body,reference],"boundMm":round(gap,9)},
            "validForWholeSpecifiedPureWTranslation":True}

def choose(a):
    if not a.output:
        need(a.current is None and a.select is None,"audit has no selectable machine frame")
        return None
    need(a.current in (FRAME0,FRAME2) and a.select in ("inspect","next","previous"),
         "unknown case/frame or request; HOLD")
    if a.select=="inspect":return a.current
    choice={(FRAME0,"next"):FRAME2,(FRAME2,"previous"):FRAME0}.get((a.current,a.select))
    need(choice is not None,"no matching discrete view step; HOLD")
    return choice

def run(a):
    choice=choose(a) # Refuse unbound step keys without reading any geometry.
    if a.output: need(not a.output.exists() and not a.output.is_symlink(),"new output file required")
    b=a.sources/"four-arm"
    A=b/"11478-open-seat-keeper"
    code=A/"audit.py"
    pin(code,BED_AUDIT)
    prior=json.loads(pin(A/"report.json",BED_REPORT))
    pin(a.late_refs,LATE_REFS)
    t=runpy.run_path(str(a.late_refs))
    with redirect_stdout(io.StringIO()):
        p=runpy.run_path(str(code))
        r=p["rail"](b/"11478-compact-two-height-rail")
        sh=r.sibling(b/"11478-outboard-short-swing")
        g=sh.ground(b/"11478-grounded-guide-duty")
        x=g.cross(b/"11478-crosslinked-centre-support")
        s=x.load_s(b/"11478-split-centre-support")
        c=s.load(b/"11478-common-case-datum")
        m,_=c.P.load(a.base,a.stock);c.D.gear(m,a.stock)
        bed,_=p["dock"](g,s,m,20.)
        tray=sh.compact(g,s,m,20.)
        under,_=g.bearing(s,m,"under");wing=g.ext(c,m,0.);R5=g.r5(m,a.base)
    fixed=under|wing|R5|bed
    need((len(under),len(wing),len(R5),len(bed),len(tray),len(fixed))==(12,1152,120,32,8,1316),
         "wrong full stationary investigation or tray identity")
    need(not fixed.keys()&tray.keys(),"colliding root identity")
    geometry=span(tray,fixed)
    supports={f"b{u}->land{u}":support(tray[f"b{u}"],bed[f"land{u}"]) for u in (-8,8)}
    db={t["canon"](k):v for k,v in m.files.items()}
    closure=t["recursive_authors"](db,[p["stock"] for p in (bed|tray).values()])
    nodes={"fixed:"+k:FIXED for k in bed}|{"tray:"+k:TRAY for k in tray}
    docs={}; state={}
    for key,w in [(FRAME0,0.),(FRAME2,2.)]:
        moved=p["moved"](tray,w*AXIS)
        endpoint=p["contact_chain"](g,c,bed,moved,20.)
        expected=prior["two_independent_fixed_station_constructions"]["0.0"]["side_approach_after_dock_sampled_compression_only"][str(w)]
        need(expected["same_fixed_room_nominal_hits"]==[] and all(abs(endpoint[k]-v)<1e-8 for k,v in expected["two_sided_pressure_planes_mm2"].items()),
             "not a frozen endpoint from the source trial")
        items={"fixed:"+k:v for k,v in bed.items()}|{"tray:"+k:v for k,v in moved.items()}
        t["NOTE"][key]="Same native open receiving bed, empty rigid tray +W offset in h0 only. Excludes keepers, wings and real load. View step, never mechanical permission."
        rows={k:t["ldraw"](v["stock"],v["xyz"],v["rot"],v["tri"],m.mesh(v["stock"]),rh=False) for k,v in items.items()}
        bts,meta=t["render"](key,rows,closure)
        docs[key]=bts
        state[key]={**meta,"trayParentAuditTranslationUVWMm":[0.,0.,w],
           "trayFootEndpointNominalAreaMm2":{k:round(v,9) for k,v in endpoint.items() if k.startswith("tray-")}}
    report={"schema":"quadcuber/open-bed-empty-inspection/v1","sameNativeParentIds":nodes,
         "movingAuditOnlyParent":TRAY,"worldNativeAxisConvention":"U,V(down),W; no inferred actuator/physical parent",
         "fixedPiecesCheckedNotAllDisplayed":len(fixed),"d20h0Only":True,
         "states":state,"chosenViewKey":choice,
         "allowedDigitalViewSelectionsOnly":[[FRAME0,FRAME2],[FRAME2,FRAME0]],
         "type1ForLocalInspectionOnly":True,"interpolate":False,"cube":False,
         "actuatorCommands":0,"physicalMotionBound":False,"actualBrowserExecuted":False,
         "physicalIndependentFallbackBound":False,"physicalCustodyAccepted":False,
         "nominalContinuousGeometry":geometry,"independentFixedFootSupportPatches":supports,
         "backupScope":"Both distinct original rails remain under both feet across this modelled segment. No separate physical fallback after loss of either rail, real guide/stop, force reading, or installed keeper clearance is certified."}
    if choice:
        with a.output.open("xb") as f:f.write(docs[choice])
    print(json.dumps(report,indent=2))
 
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("sources","base","stock","late-refs"):
        cli.add_argument("--"+key,required=True,type=lambda x:Path(x).absolute())
    cli.add_argument("--output",type=lambda x:Path(x).absolute())
    cli.add_argument("--current")
    cli.add_argument("--select")
    try:run(cli.parse_args())
    except (AssertionError,ValueError,KeyError,OSError) as e:
        print("HOLD: "+str(e),file=sys.stderr)
        return 3
    return 0

if __name__=="__main__":sys.exit(main())
