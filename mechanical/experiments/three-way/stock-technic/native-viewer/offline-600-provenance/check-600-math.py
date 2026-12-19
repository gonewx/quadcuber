#!/usr/bin/env python3
"""Recheck the existing frozen 600 review; no UI, motion, or acceptance output.

Usage: python3 check-600-math.py 600-offline-trace-review.html
Fixture: repository historical 5a8ff1d, turntable/offline-trace/review.
Only the legacy nominal-pose predicate is checked, not the CAD itself.
"""
import base64
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

PIN = "4e5298bdb4e0dca1a708cdac5382bbf500cba154fe49efad0c2620e307006e6c"
FIXTURES = {
    "a": ("59250ceae15cb540eaa0b583de68be01079089b299aa7cb5491ac25c97b58f38",
          ((115, "R", 90), (15, "U'", -90), (77, "F2", 180))),
    "b": ("4e2c2fc3df08b899d95337bf685c380b69a71a8f3f478bf4635264f5cd7ad9af",
          ((28, "F", 90), (44, "L'", -90), (14, "R2", 180))),
}
FACES = "URFDLB"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY, NZ = (-1, 0, 0), (0, -1, 0), (0, 0, -1)
# Each face has outward normal, printed-right, printed-down in URFDLB order.
BASIS = ((Y,X,Z), (X,NZ,NY), (Z,X,NY), (NY,X,NZ), (NX,Z,NY), (NZ,NX,NY))
STICKERS = [(n, tuple(n[i]+c*u[i]+r*v[i] for i in range(3)))
            for n,u,v in BASIS for r in (-1,0,1) for c in (-1,0,1)]
SOLVED = "".join(c*9 for c in FACES)


def require(value, context):
    if not value:
        raise ValueError(context)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def close(a, b):
    return abs(a-b) < 1e-7


def quaternion_rotate(q, v):
    # XYZW convention; returns continuous values before axis snapping.
    x,y,z,w = q
    a,b,c = v
    t = (2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a))
    tx,ty,tz = t
    return (a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx)


def same_orientation(a, b):
    return any(all(close(x, sign*y) for x,y in zip(a,b)) for sign in (1,-1))


def snapped(q, v):
    raw = quaternion_rotate(q, v)
    rounded = tuple(map(round, raw))
    require(all(close(a,b) for a,b in zip(raw, rounded)), ("noncardinal", q, v))
    return rounded


def replay(facelets, quaternion, signed):
    # Build sticker keys in world coordinates; rotate only the world -Y layer.
    keys = [(snapped(quaternion,n), snapped(quaternion,p)) for n,p in STICKERS]
    after = {}
    for (n,p), color in zip(keys, facelets):
        if p[1] == -1:
            for _ in range((signed//90) % 4):
                n = (n[2], n[1], -n[0])
                p = (p[2], p[1], -p[0])
        after[(n,p)] = color
    require(len(after) == 54, "sticker key collision")
    return "".join(after[k] for k in keys)


def main(html_path):
    blob = Path(html_path).read_bytes()
    require(sha(blob) == PIN, "unexpected frozen HTML SHA-256")
    matched = sampled = stage_count = 0
    for case,(expected_hash, wanted) in FIXTURES.items():
        payloads = re.findall(rb'id="case-'+case.encode()+rb'">([A-Za-z0-9+/=]+)</script>', blob)
        require(len(payloads) == 1, ("embedded case", case))
        gz = base64.b64decode(payloads[0], validate=True)
        require(sha(gz) == expected_hash, ("gzip SHA-256", case))
        data = json.loads(gzip.decompress(gz))
        require(data["schema"] == "quadcuber-600-trace/v1" and
                data["mode"] == "OFFLINE_ONLY_HOLD" and
                data["physical"] == dict(release=False, actuatorOutput=False,
                                         observationsIngested=0, stickersCommitted=0),
                ("HOLD scope", case))
        require(data["sources"]["parts"] == 600 and data["sources"]["auditedGridPoses"] == 592,
                ("CAD provenance", case))
        state, moves, found = data["input"]["facelets"], [], {}
        for stage_id,s in enumerate(data["stages"]):
            if s["name"] != "bottom_layer_turn":
                require("predictionOnly" not in s, (case,stage_id))
                continue
            frames, p = s["frames"], s["predictionOnly"]
            sign = -90 if p["move"].endswith("'") else 180 if p["move"].endswith("2") else 90
            last = abs(sign)*2
            q = frames[0]["cube"]["quaternion"]
            pos = frames[0]["cube"]["center"]
            require(s["seq"] == len(moves) and len(frames) == last+1 and
                    len(q) == 4 and close(sum(x*x for x in q),1) and
                    state == p["before"] and
                    snapped(q,BASIS[FACES.index(p["move"][0])][0]) == NY,
                    ("start",case,stage_id))
            hits = []
            for i,f in enumerate(frames):
                angle = i*sign/last
                j,m,c = f["joints"],f["model"],f["cube"]
                require(close(m["a"],0) and close(m["q"],0) and
                        close(j["jaw_left"],0) and close(j["jaw_right"],0) and
                        close(m["yaw"],angle) and close(j["table"],angle) and
                        close(j["drive"],-3*angle) and close(f["fraction"],i/last) and
                        c["center"] == pos and c["supportAssumption"] == "cup_projected" and
                        same_orientation(c["quaternion"],q), ("sample",case,stage_id,i))
                # Bottom-layer subset of the legacy predicate: a=0, q=0,
                # so only cup yaw 90 modulo 360 can match.
                hit = close(angle % 360,90)
                require(f["matches600NominalGrid"] is hit, ("CAD tag",case,stage_id,i))
                if hit:
                    hits.append(i)
            require(s["geometry"]["exactMatchingFrames"] == len(hits), ("CAD totals",case,stage_id))
            found[stage_id] = (p["move"], sign, len(frames), hits)
            state = replay(state,q,sign)
            require(state == p["after"], ("independent replay",case,stage_id))
            moves.append(p["move"])
        require(len(moves) == 22 and moves == data["algorithm"]["moves"] and
                state == SOLVED == data["algorithm"]["lastPredictedFacelets"], ("endpoint",case))
        stage_count += len(moves)
        for stage_id,move,signed in wanted:
            result = found[stage_id]
            require(result == (move,signed,abs(signed)*2+1,[] if signed == -90 else [180]),
                    ("signed representative",case,stage_id,result))
            _,_,n,hits = result
            matched += len(hits)
            sampled += n
            print(f"{case.upper()}[{stage_id}] {move} {signed:+d} deg: {len(hits)}/{n}, indices={hits}")
    require((stage_count,matched,sampled) == (44,4,1446), "summary")
    print(f"PASS {stage_count} mathematical D stages; {matched}/{sampled} representative samples")
    print("One shared nominal CAD pose (a=0,q=0,cup=+90 deg); no interval, 3D audit, or physical proof.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 check-600-math.py 600-offline-trace-review.html")
    main(sys.argv[1])
