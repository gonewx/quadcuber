"""Bridge audited 239-piece stock datums into discrete viewer placements."""
import hashlib
import json
from pathlib import Path
import sys

LOCKS = {
    "fixed-193-X-cap-zero-datums.json": "7e7ebda4a010cd5c8b533e84a95c60f9ff5a372f6b41cd5236904a45ef8cff28",
    "witness.json": "609a6efafe3304d408ceb023472bb9ec0fd9d45319229b4a6e61ef030f182b5d",
}
src = Path(sys.argv[1])
data = []
for name, expected in LOCKS.items():
    raw = (src / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise SystemExit(f"HOLD: unrecognized source: {name}")
    data.append(json.loads(raw))
p, w = data
assert w["sourcePositionDigest"] == LOCKS["fixed-193-X-cap-zero-datums.json"]
rows = {k: v for group in ("upperAndBed58", "stockVerticalRotor33", "migrationAndZ", "ZGuide") for k, v in p[group].items()}
assert len(rows) == 125
motor = rows.pop("nativeMotor")
assert motor["partId"] == "95658"
rows.update({name: dict(motor, partId=part) for name, part in (("B:fixedShell","99550c01"),("B:movingHub","99617c01"))})
mode = {k: "fixed" for k in rows}
for sign in (-1, 1):
    for item in ("longBeam","MHardFace","UHardFace","jaw:16","jaw:24"):
        mode[f"{sign}:{item}"] = "XZ"
    for x in (56, 88):
        k = f"{sign}:fixed:{x}"
        assert rows[k]["partId"] == "2780"
        mode[k] = "lift"
    for k, part in p["orthRootedEachSide"][str(sign)].items():
        key = f"{sign}:ORTH:{k}"
        assert key not in rows
        rows[key] = part
        mode[key] = "fixed" if k.startswith(("fx:","axleX:")) else "XZ" if k == "stageZ" else "X"

for block, kind in ((p["movingRiser"],"XZ"),(p["existingXCap"],"fixed"),(w["newZSideRealOEMPositions"],"X")):
    assert not rows.keys() & block.keys()
    rows.update(block)
    mode.update({key: kind for key in block})

for k, a in p["previousReal55013TrialPoses"].items():
    assert a["realPartID"] == "55013" and rows[k]["partId"] == a["originalPartID"]
    s = int(k.split(":",1)[0])
    rot = [[s,0,0],[0,1,0],[0,0,s]]
    if ":axleZ:" in k:
        rot = [[0,0,-s],[0,1,0],[s,0,0]]
    rows[k] = dict(partId="55013", xyzMm=a["actualCentreXYZmm"], rotationMatrix=rot)
assert len(rows) == len(mode) == 240 and int(w["overlayPhysicalCountWithPriorXSideCapsAndFourClosedPins"]) == 239
assert sum(m == "lift" for m in mode.values()) == 4
assert sum(r["partId"] == "55013" for r in rows.values()) == 8
travel = w["nominalParkZero8LiftAndAllOneMmAxisBoundaryCornerSamples"]
assert travel["twoDirectionsSamplesEach"] == 41 and not any(travel["newHardContactsDuringLift"].values())
assert travel["newHardContactsDuringPath"] == {}

def xyz(k, lift_um, retreat_um):
    x,y,z = rows[k]["xyzMm"]
    group = mode[k]
    if group == "lift":
        y += lift_um/1000
    if group in ("X","XZ"):
        offset = int(k.split(":",1)[0])*retreat_um/1000
        x += offset
        if group == "XZ":
            z += offset
    return [round(v,8) for v in (x,y,z)]

keys=sorted(rows)
moving=[k for k in keys if mode[k]!="fixed"]
def state(lift,retreat):
    return {"manualLiftUm":lift,"nominalEqualRetreatUm":retreat,"movingPositionsMm":[xyz(k,lift,retreat) for k in moving]}

# Use only recorded samples. Do not interpolate or feed controls: the
# 250-um lift observations only covered newly added hardware, not solved A.
closed = state(0,0)
lift = [state(i*250,0) for i in range(33)]
retreat = [state(8000,i*25) for i in range(41)]
assert lift[0] == closed and lift[-1] == retreat[0]
result={
    "status":"PLACEMENTS_ONLY_BROWSER_A_AND_LOAD_NOT_VERIFIED",
    "frozenSha256":LOCKS,"physicalPieces":239,"nativeDrawRoots":240,
    "roots":{k:{**rows[k],"motion":mode[k]} for k in keys},
    "movingRootOrder":moving,
    "closedReference":closed,"separateLiftSamples":lift,"openRetreatSamples":retreat,
    "guard":"No A motor coupling; no parked pin retention; no independent X/Z path; no locked open state; no implied mesh, physical validation, or controller output.",
}
print(json.dumps(result,ensure_ascii=True,separators=(",",":"),sort_keys=True))
