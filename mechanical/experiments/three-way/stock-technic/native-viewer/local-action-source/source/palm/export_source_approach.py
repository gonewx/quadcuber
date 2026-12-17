#!/usr/bin/env python3
"""Replay original cassette contacts, adding only an export of its exact 14 checked approach placements."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile
ZIP="4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9"
CACHE="26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063"
ORIG_MPD="d733513d043fa84b3b9ca9e1cca2c3738a32149a9fe1e20848e5b969fdc99c66"
GOLD_JSON="af68752cfaa5923f79dfbc67524715e45ab60038a8830465a6322cb92627f7e7"
HANDOFF_DEP_SHA="dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119"
NAMES=("C40-closed-stock-coupon-HOLD.ldr","C20-open-box-approach-plus16.ldr",
       "C50-no-carrier-pins-escape-plus8.ldr")
STATIONS=[72.,56.,40.,32.,24.,16.,12.,8.,4.,2.,1.,.4,.1,0.]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def parts(data):
    z=re.split(r"(?m)^0 FILE ",data)
    return dict((s.split("\n",1)[0],s.split("\n",1)[1]) for s in z[1:])
def rows(s):
    out=[]
    for line in s.splitlines():
        if line.startswith("1 "):
            p=line.split(maxsplit=14)
            out.append((p[1],tuple(float(x) for x in p[2:5]),tuple(float(x) for x in p[5:14]),p[14]))
    return out
def main():
    p=argparse.ArgumentParser()
    for k in ("zip","root","embedded","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    root=a.root.resolve()
    need(sha(a.zip.read_bytes())==ZIP,"cassette evidence ZIP changed")
    need(sha((root/"mechanical/experiments/three-way/viewer/meshes.js").read_bytes())==CACHE,"native audited cache changed")
    old=a.embedded.read_bytes()
    need(sha(old)==HANDOFF_DEP_SHA,"licensed MPD closure changed")
    with tempfile.TemporaryDirectory() as scratch:
        w=Path(scratch)
        with ZipFile(a.zip) as z:
            # Fixed local paths, no archive path traversal.
            names=("roof-cassette/cassette-trial.py","roof-cassette/ear-native.cjs",
                   "roof-cassette/cassette-native.cjs","roof-cassette/cassette-trial.json",
                   "roof-cassette/cassette-three-local-poses.mpd","roof-cassette/true-32526.json",
                   "dock/stock-endpoint-audit.py","oem-dog-closure/true-dog-mesh.json")
            for name in names:
                q=w/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(name))
        d=w/"roof-cassette"; p=d/"cassette-trial.py"; raw=p.read_text()
        original=(d/"cassette-three-local-poses.mpd").read_bytes();need(sha(original)==ORIG_MPD,"original visual rows changed")
        proof=(d/"cassette-trial.json").read_bytes();need(sha(proof)==GOLD_JSON,"original audit proof changed")
        need(old.startswith(original),"the licensed geometry container has other raw poses")
        dep=old[len(original):]
        # Append an observation output only: same env, unit and transform call the source uses
        # for the original +16 picture; offsets are the source's own collision-tested list.
        # Original returned proof/3 archived views must still match byte-for-byte.
        anchor=" return ({'status':'HOLD_GEOMETRY_MOUNT_AND_TWO_STOPS_CANDIDATE_NOT_DYNAMIC_DRIVE'"
        inject=''' import os
 path=pathlib.Path(os.environ["QC_EXPORT_CASSETTE_STATIONS_ONLY"])
 path.write_text(ldraw_seq([(f"C-approach-{i:02}.ldr",env+[(posed(m,[0,d,0]),1 if m is shaft else 71) for m in unit])
                              for i,d in enumerate(offsets)]))
'''
        need(raw.count(anchor)==1,"original source reporting boundary changed")
        staged=d/"cassette-source-with-extra-exports.py";staged.write_text(raw.replace(anchor,inject+anchor))
        for script,out in (("ear-native.cjs","ear.json"),("cassette-native.cjs","context.json")):
            with (w/out).open("wb") as f:subprocess.run(["node",str(d/script),str(root)],stdout=f,check=True)
        need((w/"ear.json").read_bytes()==(d/"true-32526.json").read_bytes(),"native 32526 shape changed")
        env=os.environ.copy(); extra=w/"fourteen.mpd";env["QC_EXPORT_CASSETTE_STATIONS_ONLY"]=str(extra)
        with (w/"source-audit.log").open("w") as log:
            subprocess.run([sys.executable,"-B",str(staged),str(root),str(w/"context.json"),str(w/"ear.json"),
                str(w/"oem-dog-closure/true-dog-mesh.json"),str(w/"replayed-audit.json"),str(w/"replayed-original.mpd")],
                stdout=log,env=env,check=True)
        need((w/"replayed-original.mpd").read_bytes()==original,"three visual anchors differ on replay")
        need((w/"replayed-audit.json").read_bytes()==proof,"original native collisions replay changed")
        pred=json.loads(proof)
        check=pred["same_motion_full_cassette_vertical_insertion_before_side_pins"]
        need([c["offset_above_work_mount_Y_mm"] for c in check]==STATIONS and
            all(not c["strict_crossings"] and c["all_parts_translate_together"] for c in check),
            "only actual successfully sampled positions may be shown in the nominal route")
        text=extra.read_bytes(); shapes=parts(text.decode()); o=parts(original.decode())
        need(len(shapes)==14,"wrong native pose output count")
        r16=rows(o[NAMES[1]]); rfault=rows(o[NAMES[2]]); rclosed=rows(o[NAMES[0]])
        need((len(r16),len(rfault),len(rclosed))==(35,35,39),"wrong archive final contexts")
        need(rows(shapes["C-approach-05.ldr"])==r16 and rows(shapes["C-approach-07.ldr"])==rfault,
             "known visual crosscheck at +16 or deliberately identical +8 geometry failed")
        a.out.mkdir(parents=True,exist_ok=True)
        (a.out/"cassette-approach-14.mpd").write_bytes(text)
        (a.out/"cassette-original-3.mpd").write_bytes(original)
        (a.out/"source-audit.log").write_bytes((w/"source-audit.log").read_bytes())
        composite=text+original+dep
        (a.out/"cassette-approach-and-hold-evidence-embedded.mpd").write_bytes(composite)
        ids=[]
        for i,(dd,item) in enumerate(zip(STATIONS,check,strict=True)):
            n=f"C-approach-{i:02}.ldr"; r=rows(shapes[n])
            need(len(r)==35 and r[:22]==r16[:22],"fixed context moved in nominal approach")
            for x,b in zip(r[22:],r16[22:],strict=True):
                need(x[0]==b[0] and x[2:]==b[2:] and math.isclose(x[1][1]-b[1][1],(16-dd)/.4,abs_tol=1.e-8)
                     and x[1][0]==b[1][0] and x[1][2]==b[1][2],"unexpected pose change outside the real guided axis")
            ids.append(dict(offsetAboveYmm=dd,root=n,instances=len(r),fixedNativeInstances=22,rigidCassetteInstances=13,
                        carrierPinsInserted=0,strictCrossingCount=len(item["strict_crossings"])))
        q0=rows(shapes["C-approach-13.ldr"])
        need(q0==rclosed[:-4] and all(r[-1]=="3673.dat" for r in rclosed[-4:]),"reference closed must add only the known carrier pins")
        out=dict(status="HOLD_LOCAL_NATIVE_APPROACH_NOT_LOADED",
                 originalZipSHA256=ZIP,originalSourceProofSHA256=GOLD_JSON,originalVisualMPDSHA256=ORIG_MPD,
                 sourceReplayedExact=True,withAllDependenciesSHA256=sha(composite),replayedNativeMPDSHA256=sha(text),
                 stations=ids,normalStop={"index":13,"pinsVerified":0,"reason":"four carrier pins not inserted; no automated transfer"},
                 fault={"root":NAMES[2],"role":"independent no-pin extraction refusal","sameGeometryAsNormalOffsetYmm":8.,
                    "presentedAsNominalSuccessor":False},
                 closedReference={"root":NAMES[0],"authority":"independent static inspection, not control or next frame"},
                 noNativeRouteFor=["carrier insertion end-to-end","retained dog engagement","U turn","whole cube rotation"],
                 inventedFrames=0,noForgedTimers=True,browserValidated=False,physicalAcceptance=False)
        (a.out/"fourteen-source-binding.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
        print("Original proof and 3 MPDs identical. 14 sampled render roots; q=0 only unclipped stop. +8 independent failure geometry separately labeled.",flush=True)
        print("Embeddings SHA256",out["withAllDependenciesSHA256"])
if __name__=="__main__":main()
