#!/usr/bin/env python3
"""Read-only bridge 7144040 → c5eca464. No complete drive scene is generated."""
import argparse
from hashlib import sha1,sha256
from importlib.util import spec_from_file_location,module_from_spec
import json
import math
import os
from pathlib import Path
import sys
import numpy as np

ROOT=Path("mechanical/experiments/three-way/stock-technic/four-arm")
RING="11478-relocated-ring-root"
DRIVE="11478-geekservo-paired-gross"
RING_REF="714404071c82ca8d6044971dae78ca88df107ba6"
DRIVE_REF="c5eca46453064b48b6cb7f9cef423b71076932e6"
PIN={
 "mpd":("6bd55b5de19a5f83251ccfc3babcbf990df5fddbd84f628104a1eb1b2d466dcc","e0046ed3e49960eef7f92fa24374c7f7454f5c83"),
 "ringReport":("859fb19fa8c60c48e35c1aa415dc3f902f58bb893bb4f0130af153c5ce1d957d","d389f1a86d929a3e773c1e0b8c8ed643e56e9fc9"),
 "driveReport":("abeca83a16dc3750cb3403868cc478c90959db158f2621f409c12d2f8dd9edc5","86653f2c0ba5101da3353aab75ca20d773528c63"),
 "driveManifest":("cb6c6478132a28ab08ff245f005b043f1797241edd79dc35914e0140a52d5b8a","850d2d4472ee0d83e27efa58558187c3653afd51"),
 "relocated":("66c26fa152d230607aac0872165060cb8fa4882048b601be481df72ab8de8dab","cd7b84de99dfe88d167801e65dc202ec3bd0a949"),
}
WNG={
 "R":np.eye(3),
 "L":np.diag([-1,1,-1]),
 "F":np.array([[0,0,-1],[0,1,0],[1,0,0]]),
 "B":np.array([[0,0,1],[0,1,0],[-1,0,0]])
}
POSTFIX=("zero-all-closed","R-lower-only","R-upper-only","R-both-halves","both-R-and-L","both-R-and-L-mid")
ROLES=("stationary","lower","upper")
Z=np.array([0.,0.,1.])


def need(p,msg):
    if not p:raise ValueError(msg)


def same(a,b,msg,tol=1e-9):
    need(np.allclose(a,b,atol=tol,rtol=0), msg)


def pinned(p,pin):
    b=p.read_bytes();s=sha256(b).hexdigest();q=sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    need((s,q)==PIN[pin],f"changed immutable source: {p.name}")
    return b


def blocks(mp):
    r={}
    label=cur=None
    for l in mp.splitlines():
        if l.startswith("0 FILE "):
            need(cur is None,"nested root")
            cur=l[7:];need(cur not in r,"duplicate source root")
            r[cur]={}
        elif l=="0 NOFILE":
            need(label is None,"missing Type 1 after ID")
            cur=None
        elif l.startswith("0 // "):
            need(label is None,"duplicate marker")
            label=l[5:]
        elif l.startswith("1 "):
            w=l.split(maxsplit=14)
            need(cur in r and label is not None and label not in r[cur] and len(w)==15,"bad placed source part")
            if w[-1].endswith(".dat"):name=w[-1].lower()
            else:name=w[-1]
            p=np.array(w[2:14],dtype=float)
            r[cur][label]=(name,p[:3]*.4,p[3:].reshape((3,3)))
            label=None
        elif l.startswith(("2 ","3 ","4 ","5 ")):
            raise ValueError("unexpected inline geometry")
    return r


def classify(openings):
    need(set(openings)==set(WNG) and all(len(x)==2 for x in openings.values()) and
         all(0 <= n <= 13.25 for a in openings.values() for n in a) and
         all(n==0 for a in ("F","B") for n in openings[a]),"outside frozen no-cube scope")
    lo,hi=openings["R"]
    if lo!=hi:return "IMPOSSIBLE_WITH_THIS_PAIRED_SHAFT"
    if any(openings["L"]):return "R_PROJECTION_ONLY_LEFT_AND_ARMS_NOT_AUDITED"
    return "R_PAIRED_LOCAL_MODEL_MATCH_ONLY" if lo else "CLOSED_R_DATUM_ONLY"


def read_sources(repo):
    cut=repo/ROOT/RING; inp=repo/ROOT/DRIVE
    source=blocks(pinned(cut/"OEM-relocated-ring-empty-V-stage.mpd","mpd").decode())
    mpd_report=json.loads(pinned(cut/"report.json","ringReport"))
    dr=json.loads(pinned(inp/"report.json","driveReport"))
    need(pinned(cut/"audit.py","relocated")==pinned(inp/"relocated.py","relocated"),
         "U96 relocated module is not the original MPD generator")
    manifest=pinned(inp/"SHA256SUMS","driveManifest").decode()
    for row in manifest.splitlines():
        digest,file=row.split("  ")
        need(Path(file).name==file and sha256((inp/file).read_bytes()).hexdigest()==digest,"changed local module: "+file)
    need(mpd_report["missing_gear_mount_live_output_and_stator_base_and_real_pan"] is True and
         dr["power_loss"]["no_native_lock_in_layout"] is True,"crossed a custody/base limit")
    return source,dr,inp


def load(input_folder,base,stock,report):
    sys.path.insert(0,str(input_folder))
    os.environ.update({"GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_TERMINAL_PROMPT":"0",
        "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    sp=spec_from_file_location("verified_u96",input_folder/"audit.py")
    s=module_from_spec(sp);sp.loader.exec_module(s)
    need(all(Path(x.__file__).parent==input_folder for x in (s.P,s.R,s.F)),"cross-imported another variant")
    m,assets=s.P.load(base,stock)
    gear,_=s.gear(m,stock)
    need(assets==report["asset_zip_hashes"] and gear==report["other_native_records_fingerprint"],
         "mechanical source assets differ from the published U96 report")
    return s,m


def rows_and_roles(source,model):
    names=["new-ring-empty-V-stage-"+x+".ldr" for x in POSTFIX]
    need(list(source)==names+["OEM-ZERO-"+x+".ldr" for x in ROLES],"unknown ordering or artifact")
    rows={role:source["OEM-ZERO-"+role+".ldr"] for role in ROLES}
    need(tuple(len(rows[k]) for k in ROLES)==(73,87,87),"root counts differ")
    need(sum(v[0]=="62462.dat" for r in rows.values() for v in r.values())==12 and
         all(x[0]!="62462.dat" for role in ("upper","lower") for x in rows[role].values()),
         "must include the whole source model, including fixed 62462")
    checked=[]
    checks=0
    for name in names:
        frame=source[name]
        need(list(frame)==[arm+" "+g for arm in WNG for g in ROLES],"arm or submodel changes")
        openings={}
        for arm,Q in WNG.items():
            spans={}
            for role in ROLES:
                ref,t,T=frame[f"{arm} {role}"]
                need(ref==f"OEM-ZERO-{role}.ldr","swapped submodel")
                same(T,Q,"nonmatching arm transform")
                same([t[0],t[2]],[0,0],"side motion spills out of V")
                h=t[1]*(1 if role=="lower" else -1)
                if role=="stationary":need(h==0,"moving a fixed ring/guide")
                spans[role]=h
                expected=model(arm,h)
                for id,(part,at,R) in rows[role].items():
                    j=expected[id]
                    need(j["name"]==part,"wrong native part: "+id)
                    same(Q@at+t,j["origin"],"MPD/root translation differs: "+arm+" "+id)
                    same(Q@R,j["rotation"],"MPD/root rotation differs: "+arm+" "+id)
                    checks+=1
            openings[arm]=(spans["lower"],spans["upper"])
        checked.append({"scene":name,"lowerUpperOpeningMmByArm":openings,
                        "matchingScope":classify(openings),"originalNativeLeaves":988,
                        "installedServoScenePermitted":False})
    return checked,checks,rows


def direct_native_datums(m):
    def raw(fn):
        return [l.split(maxsplit=14) for l in m.files[m.resolve(fn)] if l.startswith("1 ")]
    def extract(rows,name):
        return {tuple(float(x) for x in row[2:5]):tuple(float(x) for x in row[5:14])
                for row in rows if row[14].replace(chr(92),"/").lower()==name}
    bar=extract(raw("32525.dat"),"beamhole.dat")
    need((0,0,40) in bar and (0,0,-100) in bar,"cannot read 32525 receiver or far end hole")
    need((0,-10,100) in extract(raw("32525.dat"),"peghole.dat"),"missing the opposite true beam end hole")
    same(np.array(bar[(0,0,40)]).reshape((3,3))[:,1],[0,-1,0],"32525 bore not local Y")
    edge=extract(raw("32316.dat"),"s/32316s01.dat")
    need(edge=={(0.,0.,0.):tuple(np.eye(3).ravel())},"32316 subpart moved")
    bearing=extract(raw("s/32316s01.dat"),"beamhole.dat")
    need(all((0,0,k) in bearing for k in (-40,20)),"32316 input or U120 pin not in genuine bearing")
    for k in (-40,20):
        same(np.array(bearing[(0,0,k)]).reshape((3,3))[:,1],[0,1,0],"32316 bore not local Y")
    axle=extract(raw("32056.dat"),"axlehol4.dat")
    need((0,-5,0) in axle and (0,-5,40) in axle,"32056 chosen key centres absent")
    return {"32525ReceiverCenterLDU":[0,0,40],"32525RodEndCentersZLDU":[-100,100],
            "32316BearingAndMountCentersZLDU":[-40,20],"32056KeyCenterSpacingLDU":40}


def calc_rod_data(s,m,dr,rows):
    tested=dr["strict_finite_sample_mesh_sweep_gross_forward_or_reverse"]
    hlist=[i*.25 for i in range(65)]
    need(set(tested)=={str(x) for x in hlist} and not any(tested.values()),"source no longer the documented 65-point envelope")
    exact=[0.,6.625,13.25]
    poses={}
    stat=0
    prev=-90.
    for h in sorted(set(hlist+exact)):
        old,K=s.made(m,h)
        d=76.+h
        angle=math.asin((d*d+16.*16.-80.*80.)/(2.*d*16.))
        theta=math.degrees(angle);need(theta>prev,"different or nonmonotone linkage branch");prev=theta
        anchor=K["shared-OEM-16L-shaft"]
        same(anchor["origin"],[96,0,0],"U96 input translation")
        same(anchor["rotation"][:,0],Z,"50451 output not coaxial W")
        feed=K["actual-OEM-shaft-joiner"]
        same(feed["origin"],[96,0,64],"59443 placement changed")
        sites={}
        for sg,role in ((1,"lower"),(-1,"upper")):
            p=K[f"signed-{sg}:80mm-link"];stock_crank=K[f"signed-{sg}:32056-crank"]
            e0,e1=p["origin"]-40*p["rotation"][:,2],p["origin"]+40*p["rotation"][:,2]
            # Rod centres in UV; true link endpoint and native receiver pin lie on the same W axis.
            same(e1,[96,sg*d,sg*16],"rod not on U96 receiver centre")
            same(e0,[96+sg*16*math.cos(angle),sg*16*math.sin(angle),sg*16],"rod not on paired crank")
            same(stock_crank["origin"],[96,0,sg*10],"paired crank W stations changed")
            pin=K[f"signed-{sg}:receiver-2780"]
            same(pin["origin"],[96,sg*d,sg*20],"receiver pin shifted off U96")
            same(pin["rotation"][:,0],Z,"receiver pin axis not W")
            bar_id=f"{sg:+d}:rigid-32278-U-bridge-W{sg:+d}"
            bar=old[bar_id]
            need(bar_id in rows[role] and bar["name"]=="32525.dat","got a different beam / ID alias")
            same(bar["origin"],[80,sg*d,sg*24],"wrong true beam datum")
            same(bar["origin"]+16*bar["rotation"][:,2],[96,sg*d,sg*24],"no true U96 hole point")
            same(bar["rotation"][:,1],sg*Z,"receiver hole axis not W")
            bearing=K[f"signed-{sg}:input-bearing"]
            need(bearing["name"]=="32316.dat","used older U112 proposal")
            same(bearing["origin"],[112,0,sg*40],"wrong bearing-row origin")
            same(bearing["rotation"][:,1],Z,"bearing row not drilled along W")
            mount=K[f"signed-{sg}:fixed-43857-pin-to-root"]
            same(mount["origin"],[120,0,sg*36],"wrong root pin datum")
            sites[role]={"carrierHoleAtUVW":list(bar["origin"]+16*bar["rotation"][:,2]),
                         "receiverPinUVW":list(pin["origin"]),"rodCentreAtReceiverUVW":list(e1)}
            stat+=1
        if h in exact:
            spot=dr["travel_model_by_state_mm"][str(h)]
            same([theta,d],[spot["ideal_crank_angle_deg"],spot["output_each_side_V_abs_mm"]],"not the published U96 position")
            poses[str(h)]={"thetaDeg":theta,"isIn65Grid":h in hlist,"sitesByHalf":sites}
    return poses,stat


def audit(repo,base,stock):
    source,dr,folder=read_sources(repo)
    drive,m=load(folder,base,stock,dr)
    cache={}
    def model(arm,h):
        if (arm,h) not in cache:cache[arm,h]=drive.R.build(m,h,arm=arm)
        return cache[arm,h]
    frames,n,rows=rows_and_roles(source,model)
    direct_datums=direct_native_datums(m)
    coords,pair_checks=calc_rod_data(drive,m,dr,rows)
    ear=dr["honest_original_family_motor_box_ear_seating_trial"]
    coupling=dr["stock_coupling_and_Geekservo_input_boundary"]
    actual_ear=drive.real_case_ear_trial(m)
    actual_ear=json.loads(json.dumps(actual_ear,sort_keys=True))
    need(actual_ear==ear,"ear-layout gap differs from frozen basis")
    need(ear["no_authorization_to_hold_servo_by_the_drive_shaft"] is True,"lost case restraint condition")
    same(ear["closest_actual_fixed_body_AABB_to_case_plate"][0][0],4.4,"unexpected direct ear attachment")
    return {
      "status":"HOLD_NO_INSTALLED_DRIVE_OR_CUBE",
      "evidence":{"ringCommit":RING_REF,"pairedLocalCommit":DRIVE_REF,"mpdSHA256":PIN["mpd"][0],
                  "ringReportSHA256":PIN["ringReport"][0],"driveReportSHA256":PIN["driveReport"][0]},
      "motionPlane":"native U,V,W mm; +V points down (LDraw). Four rotors remain at local zero.",
      "allNativePosePartChecks":n, "linkInterfaceSideChecks":pair_checks,
      "clearLocalizedUnmatedMeshGridSamplesFromU96Source":65,
      "offGridSupplementaryLocalCheckMm":6.625, "adequateForFullFourWingMotion":False,
      "sixStates":frames,"localUFactsAtNamedOffsets":coords,
      "nativeDatumChecks":direct_datums,
      "fixedInterface":{"shared50451CenterUVW":[96,0,0],"axis":"W",
        "32316Mounted": [{"bodyCentre":[112,0,s*40],"shaftBoreUVW":[96,0,s*40],"rootPinUVW":[120,0,s*36]} for s in (-1,1)],
        "59443CentreUVW":[96,0,64],"nativeJoinerWSpanMm":coupling["true_59443_coupling_W_bounds_mm"],
        "50451TipWMm":coupling["actual_50451_axle_tip_W_mm"],"rawJoinerOverlapMm":float(coupling["geometric_axle_body_overlap_before_chamfer_mm"])},
      "unclosedCaseTransform":{"candidate64179Origin":ear["actual_oem_ear_plate_world_at_mm"],
        "candidate6558EarPinCentersUVW":ear["ear_hole_centres_and_pins_mm"],
        "nearestFixedGroup":ear["closest_actual_fixed_body_AABB_to_case_plate"][0][1],
        "nearestFixedAABBSeparationMm":ear["closest_actual_fixed_body_AABB_to_case_plate"][0][0],
        "offsetModuloEightMm":4,"bearingAxis":"W","earSideInterfaceAxis":"V",
        "actualCasePoseAndTwoSignReactionTransform":None,"retainedStockLockAndUnpoweredHolding":None},
      "notes":["Named mechanical test poses only; no automatic playback, CAD replacement, servo, cube or machine command.",
         "No motor-family outline or mesh exported; data never imply shaft-hung case support.",
         "R/L projections record the old R-local link geometry only; no second bracket, paired-power input or all-wing interference evidence.",
         "Shaft overlap is nominal axial geometry before chamfer, not a fit/retention claim."],
      "browserVerified":False,"hardwareAccepted":False,"completeDriveModelExported":False,
    }


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("repo","base","stock"):p.add_argument("--"+a,type=Path,required=True)
    opt=p.parse_args()
    try:
        print(json.dumps(audit(opt.repo.resolve(),opt.base.resolve(),opt.stock.resolve()),ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError) as e:
        print("HOLD: "+str(e),file=sys.stderr);raise SystemExit(3)
