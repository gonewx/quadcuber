#!/usr/bin/env python3
"""Generate pose keys and original-LDraw library references; never bundle any geometry."""
import argparse
import hashlib
import json
import math
from pathlib import Path

FIXED="194e51ab5c51a9412f1831e36d172585b1687323cbee518e9ae89b2dcb2aaf8d"
MOVING="6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed"
CHECKS="ba4613a63e472b83050ac45e7813028ab397c11df3dcf9cabb1aa059848740f6"
STAGE_INFO=(("yf0",0,"CLOSED_REFERENCE","Closed reference; whole-cube B rotations not allowed."),
 ("yf32",32,"HOLD_ZERO_VERTICAL_MARGIN","Zero ideal top gap, not a clearance or motion pass."),
 ("yf34",34,"HOLD_NOMINAL_WITHDRAWAL_ONLY","Both sides at +34 CAD reference. No actual A feed, support or B permission."),
 ("yf40p25",40.25,"REJECT_NATIVE_PIN_COLLISION","Four nonmating rigid pin intersections; never use as stop or normal next action."))
IDS={"11478","2780","32523","32524","3708","64179"}
YDOWN=(1,-1,-1)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p,expected):
    b=p.read_bytes()
    if sha(b)!=expected:raise ValueError("different revision "+p.name)
    return json.loads(b)
def xyz(s,v):
    a,b,c,w=v
    norm=math.sqrt(sum(n*n for n in v))
    assert abs(norm-1)<1e-12
    x,y,z,w=(n/norm for n in v)
    matrix=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
            [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
            [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return tuple(s[i]*matrix[i][j]*s[j] for i in range(3) for j in range(3))
def num(x):return f"{x:.9f}".rstrip('0').rstrip('.') if abs(x)>1e-10 else '0'
def mode(raw,id):
    return any(x["id"]==id for x in raw["data"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--fixtures",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    ff=load(a.fixtures/"fixed-outboard-native.json",FIXED)
    mf=load(a.fixtures/"outboard-moving-native.json",MOVING)
    recomputed=load(a.fixtures/"native-four-stages.json",CHECKS)
    fixed,moving=ff["parts"],mf["new_move_stock_only_16"]
    assert len(fixed)==34 and len(moving)==16 and not set(fixed)&set(moving)
    assert ({v['part'] for v in fixed.values()}|{v['part'] for v in moving.values()})==IDS
    assert recomputed["movingFrozenSHA256"]==MOVING and recomputed["fixedFrozenSHA256"]==FIXED
    order=list(fixed.items())+list(moving.items())
    stages={}
    genome={k:dict(part=v['part'],position_mm=v['pos_mm'],
        rotationQuaternionXYZW=v['rot'],rigidGroup='fixed' if k in fixed else 'left' if v['pos_mm'][0]<0 else 'right')
        for k,v in order}
    template={}
    blocks=[]
    for key,y,gate,note in STAGE_INFO:
        check=next(v for v in recomputed['data'] if v['id']==key)
        assert check['bothCarrierYOffset_mm']==y and check['liveGeometryCount']==50
        assert check['strictNonmates']==mf["vertical_exit"]["non_mating_by_selected_frame"][str(float(y))]
        root=f"outboard50-{key}-{gate.lower().replace('_','-')}.ldr"
        lines=[f'0 FILE {root}',f'0 Outboard-50 original references: {key}. {note}',
               '0 Local CAD evidence only; no cube, motor, whole machine, hardware or automatic motion.',
               '0 Uses the installed OEM LDraw library. No part, triangle, raw source or proxy is embedded.']
        local={}
        for k,v in order:
            ismoving=k in moving
            pos=[v['pos_mm'][i]+(y if i==1 and ismoving else 0) for i in range(3)]
            ldu=[pos[i]*YDOWN[i]/.4 for i in range(3)]
            lines += ["0 instance "+k,
                "1 "+("4" if ismoving else "71")+" "+" ".join(num(x) for x in (*ldu,*xyz(YDOWN,v["rot"])))+" "+v["part"]+".dat"]
            local[k]=pos
        lines.append("0 NOFILE");block="\n".join(lines)+"\n";blocks.append(block)
        stages[key]=dict(originalNativeRoot=root,originalLibraryReferenceBlockSHA256=sha(block.encode()),
            status=gate,humanNote=note,leftYOffset_mm=y,rightYOffset_mm=y,poseCount=50,changedInstances=16 if y else 0,
            physicalAuthorization=False,digitalSuccessor=None,normalActionNeverGoesToCollision=True,geometryEvidence=check,
            relativeOEMTransformRule="fixed frame unchanged; pure +Y for both carriers, rotations unchanged")
        template[key]=local
    # Independently check transforms as exported. The exact 34 static placements
    # are constant and all remaining 16 change only Y - lift/.4 in LDraw.
    def refs(block):return [line.split() for line in block.splitlines() if line.startswith("1 ")]
    baseline=refs(blocks[0])
    for block, info in zip(blocks,STAGE_INFO,strict=True):
        key,y,*_=info
        entries=refs(block)
        assert len(entries)==50
        for i,(x,b) in enumerate(zip(entries,baseline,strict=True)):
            assert x[0:3]==b[0:3] and x[4:]==b[4:]
            assert math.isclose(float(x[3])-float(b[3]),-y/.4 if i>=34 else 0.,abs_tol=1e-9)
        assert template[key]["stock-3708:-1:-16"]==fixed["stock-3708:-1:-16"]["pos_mm"]
    loose=mf["axial_truth_no_positive_shoulder_check_full_50"]
    assert len(loose)==4 and all(set(v)=={"1","-1"} for v in loose.values())
    allrefs="".join(blocks)
    result=dict(evidenceSchema="quadcuber.external50-exit-native/v1",classification="NO_HARDWARE_MOTION_HOLD",
        source=dict(fixed34SHA256=FIXED,moving16SHA256=MOVING,independentRecomputedSHA256=CHECKS),
        requiredSeparateOfficialLibrary=sorted(f"{p}.dat" for p in IDS),noEmbeddedMeshes=True,
        geometry=dict(units="mm",frame="right-handed +Y upward",quaternionOrder="XYZW",referenceInstances=genome,
             count=50,modelIncludesMotor=False,modelIncludesCube=False,fixedAxesCount=4),
        orderedInspectionKeys=[info[0] for info in STAGE_INFO],lastItemIsSeparateRejectionOnly=True,stages=stages,
        same50IndependentNoShoulderNegative=dict(partIDs=sorted(loose),signedSingleShaftScanLength_mm=112,
            samplesPerDirection=225,noUnnamedStop=True,
            notSameAction="one shaft changed; all other 49 remain fixed. Never combine with both carrier withdrawal."),
        missingActualChain=["actual A input and release/preload","left and right independent physical open proof",
             "N-1 retained support","fixed support under load","actual B/D admission", "false collision reset"],
        forbiddenAutoFallback=["use older600","use 42 or prior 50 geometry","animate/interpolate between points","advance from +34 to hard collision"],
        noCommandOrHardwareAPI=True,realBrowserVerified=False,physicalAcceptance=False,
        placementReferenceMPDSHA256=sha(allrefs.encode()))
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"external50-native-exit-4-reference.mpd").write_text(allrefs)
    (a.out/"external50-native-exit-4.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("4 original native pose keys exported; 50 positions each; no bundled geometry or devices.")
    print(result["placementReferenceMPDSHA256"])
if __name__=="__main__":main()
