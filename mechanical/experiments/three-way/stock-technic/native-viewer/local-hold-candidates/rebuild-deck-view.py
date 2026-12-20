#!/usr/bin/env python3
"""Rebuild the 138-instance HOLD preview from pinned references and local LDraw."""
import argparse, base64, gzip, hashlib, json, math, struct, sys
from functools import lru_cache
from pathlib import Path, PurePosixPath

MPD="fe3ed2b2ba09bb803f4224d46cfd7bc5d66be2ec1ef05eb89f1d843567b28a8b"
TEMPLATE="8a2e9a84229ea329857b35331f8a5bbbc5227f650cf5fb1a43474e2d09251e2e"
CAPTURE="9ce6877b1d2f1417eb2d394deb07cce7aea7e5205ff0a339e31821ff58d00dd1"
FLOOR,DECK="qc-r5-floor.ldr","qc-deck-only.ldr"
IDENTITY=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
POSES={"home":(0.,0.,0.),"lowered":(0.,18.,0.),"parked":(-36.,18.,0.)}
LDU=.4
def check(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p).hexdigest()
def canon(n):
    p=PurePosixPath(n.strip().replace(chr(92),"/").lower())
    check(p.parts and not p.is_absolute() and ".." not in p.parts and ":" not in str(p),"invalid LDraw name")
    return str(p)
def row(l):
    q=l.split(maxsplit=14);check(len(q)==15 and q[0]=="1","invalid type 1")
    z=tuple(map(float,q[2:14]));check(all(map(math.isfinite,z)),"nonfinite placement")
    return (canon(q[14]),int(q[1]),z[:3],z[3:])
def point(v,M,t):
    x,y,z=v
    return tuple(M[i]*x+M[i+1]*y+M[i+2]*z+t[i//3] for i in (0,3,6))
def placements(blob):
    check(sha(blob)==MPD,"unrecognized reference MPD")
    D={}; name=None
    for l in blob.decode().splitlines():
        if l.startswith("0 FILE "):
            name=canon(l[7:]);check(name not in D,"duplicate subfile");D[name]=[]
        elif l=="0 NOFILE": name=None
        elif l.startswith("1 "):
            check(name is not None,"write outside subfile");D[name].append(row(l))
    check(set(D)=={FLOOR,DECK}|{f"qc-deck-r5-{k}.ldr" for k in POSES},"wrong scene list")
    for k,o in POSES.items():
        a=D[f"qc-deck-r5-{k}.ldr"]
        check(len(a)==2 and a[0]==(FLOOR,16,(0.,0.,0.),IDENTITY),"wrong floor instance")
        n,c,t,M=a[1]
        check((n,c,tuple(LDU*v for v in t),M)==(DECK,16,o,IDENTITY),"wrong deck pose")
    check(len(D[FLOOR])==120 and len(D[DECK])==18,"wrong stock instance count")
    return {n:[[p,c,*[LDU*v for v in o],*M]for p,c,o,M in D[n]]for n in (FLOOR,DECK)}
def local_reader(root):
    root=root.resolve(strict=True);check(root.is_dir(),"LDRAW root is not a directory")
    def read(n):
        for parent in ("parts","p"):
            q=root/parent/n
            if q.is_file(): return q.read_bytes()
        raise FileNotFoundError("Missing local LDraw dependency: "+n)
    return read
def flatten(read):
    hashes={};active=set()
    @lru_cache(None)
    def mesh(n):
        n=canon(n);check(n not in active,"cyclic LDraw type 1 references");active.add(n)
        raw=read(n);hashes[n]=sha(raw);T=[]
        for l in raw.decode("utf-8-sig",errors="replace").splitlines():
            s=l.split()
            if not s:continue
            if s[0]=="1":
                child,_,o,M=row(l)
                T.extend(point(v,M,o) for v in mesh(child))
            elif s[0] in ("3","4"):
                N=int(s[0]);Z=tuple(map(float,s[2:]));check(len(Z)==3*N and all(map(math.isfinite,Z)),"invalid LDraw polygon")
                V=[Z[j:j+3]for j in range(0,len(Z),3)];T.extend(V[:3])
                if N==4:T.extend((V[0],V[2],V[3]))
        active.remove(n)
        return tuple(T)
    return mesh,hashes
def verify_moving_bound(bygroup):
    pairs=[]
    for a,lo,hi in bygroup[DECK]:
        lo=(lo[0]-36.,lo[1],lo[2]);hi=(hi[0],hi[1]+18.,hi[2])
        for b,L,H in bygroup[FLOOR]:
            q=max(max(L[i]-hi[i],lo[i]-H[i])for i in range(3));pairs.append((q,a,b))
    return len(pairs),min(pairs)
def rebuild(mpd,tpl,read):
    check(sha(tpl)==TEMPLATE,"unrecognized viewer template")
    refs=placements(mpd);mesh,files=flatten(read)
    names=sorted({row[0]for rows in refs.values()for row in rows})
    check(len(names)==11,"unexpected stock inventory")
    G={};world={};total=0
    for n in names:
        T=[tuple(LDU*x for x in v) for v in mesh(n)]
        check(T and len(T)%3==0,"empty/non-triangular part "+n)
        G[n]=base64.b64encode(b"".join(struct.pack("<fff",*v)for v in T)).decode("ascii")
        world[n]=T
    bounds={}
    for group,rows in refs.items():
        B=[]
        for i,(n,_c,*v) in enumerate(rows):
            Q=tuple(point(x,v[3:],v[:3])for x in world[n]);total+=len(Q)//3
            B.append((f"{group}:{i+1}:{n}",tuple(map(min,zip(*Q))),tuple(map(max,zip(*Q)))))
        bounds[group]=B
    count,binding=verify_moving_bound(bounds)
    raw=json.dumps({"geo":G,"parts":refs},separators=(",",":")).encode()
    exact=sha(raw)==CAPTURE
    check(count==2160,"wrong swept comparison membership")
    if exact:check(total==411048 and abs(binding[0]-16.4)<1e-10,"captured result changed")
    check(binding[0]>0,"no positive scoped floor separation from this local library")
    inner=base64.b64encode(gzip.compress(raw,mtime=0))
    check(tpl.count(b"PAYLOAD_TOKEN")==1,"placeholder ambiguity")
    html=tpl.replace(b"PAYLOAD_TOKEN",inner)
    return html,{"scope":"18 deck / 120 R5 only; HOLD", "geometry_sha256":sha(raw),"captured_geometry_match":exact,
        "dependencies":len(files),"dependency_manifest_sha256":sha(json.dumps(files,sort_keys=True,separators=(",",":")).encode()),
        "swept_pairs":count,"local_minimum_bound_mm_with_members":binding,"triangles":total,
        "browser_tested":False,"hardware_status":"not tested"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mpd",required=True,type=Path);p.add_argument("--template",required=True,type=Path)
    p.add_argument("--ldraw",required=True,type=Path,help="Installed LDraw root containing parts/ and p/")
    p.add_argument("--require-captured-geometry",action="store_true",
        help="Fail if the installed library does not reproduce the recorded float32 geometry hash")
    a=p.parse_args()
    try:
        html,report=rebuild(a.mpd.read_bytes(),a.template.read_bytes(),local_reader(a.ldraw))
        check(not a.require_captured_geometry or report["captured_geometry_match"],"local library differs from captured geometry")
    except (OSError,ValueError) as e: p.exit(2,f"Rebuild failed: {e}\n")
    print(json.dumps(report,sort_keys=True),file=sys.stderr)
    sys.stdout.buffer.write(html)
if __name__=="__main__": main()

