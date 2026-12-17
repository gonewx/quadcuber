#!/usr/bin/env python3
"""From frozen Git CAD only: prove two upper 32054 key paths do not sense F/B grip state."""
import argparse,hashlib,importlib.util,json,subprocess
from pathlib import Path
import numpy as np

OLD="mechanical/experiments/three-way/four-arm/"
PIN={
 OLD+"build.py":"3a694d83966e61914265a09652c120293c828bbc552818889a21f73a5c2a7ec0",
 OLD+"fixtures-validation.json":"4637fc728dabe76aba3c6dc9f9401c39083cc55491a72c0e366d5b8f8f5f470e",
 OLD+"runtime.js":"1838cafc3331f48a4ca154876544dac205473be2e1bbce0297cb7273f7b41730",
}
CASES=("FB_CLOSED_COMMAND_ONLY","FB_FULLY_OPEN_NO_HANDOFF")

def need(condition,message):
    if not condition:raise ValueError(message)

def load_original(p):
    spec=importlib.util.spec_from_file_location("frozen_979_key_original",p)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

def round8(x):
    return round(float(x),8)

def tube_bound(model,p,travel=0):
    t=model.C.world(p)
    lo,hi=t.min((0,1)),t.max((0,1))
    lo[2]+=min(0.,travel)
    hi[2]+=max(0.,travel)
    return lo,hi

def gap(A,B):
    a,h=A
    b,k=B
    return float(np.maximum(a-k,b-h).max())

def nearest(model,cases,keybounds):
    data=[(gap(keybounds,tube_bound(model,p)),p.note,p.name) for p in cases]
    q=min(data)
    return dict(count=len(data),lowerBoundMm=round8(q[0]),limitingPart=q[1],limitingPartType=q[2],
                notSeparatedByAABB=count_overlap(data))

def count_overlap(data):
    return sum(v<=1.e-8 for v,_,_ in data)

JS=r"""
const {initial,advance}=require(process.argv[1]);
let s=initial();
for(const k of [{type:"index-keys",in:true},{type:"insert"},{type:"empty-roll",end:{F:0,B:0}}])s=advance(s,k);
const clear={type:"index-keys",in:false};
let refused=false;
try { advance(s,clear); } catch(e) { refused=e.message.includes("F/B承重"); }
s=advance(s,{type:"grip",arms:["F","B"],closed:true});
const run=h=>advance({...s,physicalHoldWitnessOutsideExistingContract:h},clear);
const left=run(false), right=run(true);
delete left.physicalHoldWitnessOutsideExistingContract;delete right.physicalHoldWitnessOutsideExistingContract;
console.log(JSON.stringify({openJawCommandRejected:refused,
closedCommandAcceptedRegardlessOfUnconsumedHoldSidecar:JSON.stringify(left)===JSON.stringify(right)&&left.keys===false,
noSensorAttachedOrTested:true}));
"""

def audit(w):
    w=w.resolve()
    for p,h in PIN.items():
        need(hashlib.sha256((w/p).read_bytes()).hexdigest()==h,"source hash differs: "+p)
    def j(p):return json.loads((w/p).read_text())
    b=load_original(w/(OLD+"build.py"))
    f=j(OLD+"fixtures-validation.json")
    hosts=f["indexed_upper_travel"]
    still=b.frame_parts()+b.pivot_parts()+[p for p in b.C.core_parts() if b.ROLE[p.note]!="lever"]+b.lever(0.)
    arms=b.C.state_parts
    keys=b.index_parts()
    need(len(keys)==2 and {k.name for k in keys}=={"32054.dat"},"wrong index key family")
    swept={k.note:tube_bound(b,k,24 if k.pos[0]>0 else -24) for k in keys}
    rows=[]
    for tag,s in zip(CASES,(0.,b.M.OPEN_S),strict=True):
        same=arms({"R":(b.M.OPEN_S,50.),"L":(b.M.OPEN_S,50.),"F":(s,0.),"B":(s,0.)})
        fb=[p for p in same if p.arm in {"F","B"}]
        rl=[p for p in same if p.arm in {"R","L"}]
        for case in keys:
            own=swept[case.note]
            t=hosts[case.note]
            keep=[p for p in still if p.note not in t["through"]]
            need(len(still)-len(keep)==2 and t["withdraw_mm"]==24,"unexpected source names")
            g=[nearest(b,z,own) for z in (fb,rl,keep)]
            need(all(not x["notSeparatedByAABB"] for x in g),"a non-host obstacle needs narrow phase")
            # X interval only; cube is held on the centred upper tray in both cases.
            cubeSep=max(own[0][0]-28,-28-own[1][0])
            other=next(v for n,v in swept.items() if n!=case.note)
            need(cubeSep>0 and gap(own,other)>0,"key trajectories reach across the nominal cube or other key")
            rows.append(dict(case=tag,key=case.note,originalNativePart=case.name,
                movingAxisW=1 if case.pos[0]>0 else -1,actuatorTravelMm=24,
                sameNamedHoleHostsExcluded=list(t["through"]),
                sweptWholeBBoxUVWmm=[[round8(v) for v in p] for p in own],
                nearestFBWholeSweepBBoxGapMm=g[0]["lowerBoundMm"],
                nearestNamedNonHostOriginalPartBBoxGapMm=g[2]["lowerBoundMm"],
                separateGroupProof={"FB":g[0],"RL":g[1],"originalStillNonHost":g[2]},
                distanceToCentered56CubeByXmm=round8(cubeSep),
                distanceToOtherKeyFullSweepEnvelopeMm=round8(gap(own,other))))
    for a,z in zip(rows[:2],rows[2:],strict=True):
        need(a["key"]==z["key"] and a["sweptWholeBBoxUVWmm"]==z["sweptWholeBBoxUVWmm"] and
          a["sameNamedHoleHostsExcluded"]==z["sameNamedHoleHostsExcluded"],"pose-dependent lock not excluded")
    jsgate=json.loads(subprocess.check_output(["node","-e",JS,str(w/(OLD+"runtime.js"))]))
    return dict(caseTags=list(CASES),keyMotion=rows,nominalJS=jsgate,
      passiveExclusionOfWrongHandoffProved=False,partFamilyNotInTest="U96 3707 index; separate proposal",
      falseState="tray high with both upper 32054 keys and nominal cube still seated; F/B is not a proven support",
      unsafeStateNotSelectivelyObstructedInCurrentRigidGeometry=True,
      caveat="no mating escape friction, force, hands or loaded play simulated; selective latch must act on actually acquired support, not jaw command")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True,help="Local worktree or Git archive of frozen dd9887f")
    print(json.dumps(audit(p.parse_args().repo),indent=2))
