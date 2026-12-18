#!/usr/bin/env python3
"""Independent rounded Type-1 readback; never views, interpolates, or sends commands."""
import hashlib,json,sys
from decimal import Decimal as D
from pathlib import Path

first,target,report=map(Path,sys.argv[1:])
model=json.loads(report.read_text())
keys=("four-open-bed-h0-empty-W0","four-open-bed-h0-empty-W2")
assert model["interpolate"] is False and model["cube"] is False
assert not model["physicalMotionBound"] and not model["actualBrowserExecuted"]
assert not model["physicalIndependentFallbackBound"] and not model["physicalCustodyAccepted"]
assert model["actuatorCommands"]==0
assert model["allowedDigitalViewSelectionsOnly"]==[list(keys),list(keys[::-1])]
source=[]
for i,f in enumerate((first,target)):
    data=f.read_bytes(); tree={}
    meta=model["states"][keys[i]]
    assert hashlib.sha256(data).hexdigest()==meta["refsSHA256"]
    assert meta["motionKey"] is None and meta["nextKey"] is None
    assert not meta["physicalAcceptance"] and not meta["interpolation"]
    cur=None
    for l in data.decode().splitlines():
        assert l.startswith(("0 ","1 ")), "unexpected geometry primitive"
        if l.startswith("0 !QC_INSTANCE "):
            cur=l[15:]
        elif l.startswith("1 "):
            a=l.split()
            assert len(a)==15 and cur is not None and cur not in tree
            tree[cur]=(a[1],tuple(D(v) for v in a[2:5]),a[5:14],a[14])
            cur=None
    assert len(tree)==40==meta["rootReferences"]
    source.append(tree)
a,b=source
assert a.keys()==b.keys()==model["sameNativeParentIds"].keys()
moved=0
for k,v in a.items():
    w=b[k]
    assert (v[0],v[2],v[3])==(w[0],w[2],w[3])
    delta=tuple(y-x for x,y in zip(v[1],w[1]))
    if k.startswith("tray:"):
        assert delta==(0,0,5) # 2 mm = 5 LDU in the native +W direction.
        assert model["sameNativeParentIds"][k]==model["movingAuditOnlyParent"]
        moved+=1
    else:
        assert delta==(0,0,0)
        assert model["sameNativeParentIds"][k]!=model["movingAuditOnlyParent"]
assert moved==8
proof=model["nominalContinuousGeometry"]
assert proof["movingVsFixedPairs"]==10528 and not proof["anyNegativeSweptBound"]
assert len(proof["zeroMarginPairs"])==10
supports=model["independentFixedFootSupportPatches"]
assert set(supports)=={"b-8->land-8","b8->land8"}
assert all(p["sharedPatchAreaCertifiedLowerMm2"]>=.0789 and p["planeNormalOnlyNoLoadOrAntiLift"] for p in supports.values())
print("40 stable roots; 32 fixed, 8 translate +5 LDU; both certified patches; no runtime claim")
