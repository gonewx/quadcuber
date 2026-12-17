#!/usr/bin/env python3
"""Recreate only frozen local viewer prerequisites. No fetch, export, or hardware."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

BASE = "c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f"
TIP = "7529f2838619e0c7df78b5420e632decf3ae2c97"
THREE = Path("mechanical/experiments/three-way")
STOCK = THREE/"stock-technic"
ZIP_NAME = "OPEN-ROOF-CASSETTE-EVIDENCE.zip"
ZIP_TRACKED = STOCK/"round-2026-12-16"/ZIP_NAME
ZIP_BLOB = "0fa488b1adaef66605a0056adb7aa911851c6b32"
ZIP_SHA = "4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9"
RAW_NAME = "roof-cassette/cassette-three-local-poses.mpd"
RAW_SHA = "d733513d043fa84b3b9ca9e1cca2c3738a32149a9fe1e20848e5b969fdc99c66"
CACHE_SHA = "26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063"
EMBED_SHA = "dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119"
EMBED = "cassette-three-local-poses-embedded.mpd"
EXTRA = tuple(STOCK/p for p in (
    "turntable/correction/turntable-stock-integrated-study.mpd",
    "in-hand/five-x-direct-v4.mpd",
    "in-hand/five-x-heel-short-inspection.mpd",
    "in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd",
))
EXTRA_CLOSURE = STOCK/"in-hand/five-x-level-shoe-stock-outboard-inspection.mpd"
EXTRA_ARGS = tuple(n+".dat" for n in ("32269","3706","6536","15100","6558","42610","32140","87083"))
FAMILIES = ("four-arm","in-hand","turntable")
# Source-only transitive imports exercised by the original cassette-trial.py
# when the final 14-frame viewer is regenerated from this exact slim tree.
PALM_AUDIT_CODE = tuple(STOCK/"in-hand"/name for name in (
    "five-x-level-shoe-band-install-path.py", "five-x-heel-belt-tube.py",
    "five-x-heel-audit.py", "five-x-module-audit.py", "five-ev3-medium-audit.py",
    "five-native-audit.py", "five-native-v3-audit.py",
))
ARTS = ("web/native-presentation.json","web/candidate-colors.ldr","web/vendor/THREE-LICENSE",
        "generated/mechanical/models",THREE/"viewer",*(THREE/k for k in FAMILIES),
        *EXTRA,EXTRA_CLOSURE,*PALM_AUDIT_CODE)
FILE = re.compile(r"(?im)^0\s+FILE[ \t]+([^\r\n]+)[\r\n]+")
ROOTS = ("c40-closed-stock-coupon-hold.ldr","c20-open-box-approach-plus16.ldr",
         "c50-no-carrier-pins-escape-plus8.ldr")

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def key(s):
    return s.strip().replace(chr(92),"/").lower()

def git(repo, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git","--no-replace-objects","-C",str(repo),*map(str,args)], env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout

def blocks(text):
    starts = list(FILE.finditer(text))
    return [(key(m[1]),text[m.start():starts[i+1].start() if i+1<len(starts) else len(text)])
            for i,m in enumerate(starts)]

def refs(block):
    for line in block.splitlines():
        if line.lstrip().startswith("1 "):
            fields = line.split(maxsplit=14)
            need(len(fields)==15, "invalid LDraw reference row")
            yield key(fields[-1])

def palm_closure(root, raw):
    # Same first-defined source precedence and depth-first traversal as the frozen
    # local six-frame audit's closure (d22381442f78aadcdc1e25d825360c51cc8e03a2a6d327b0ccdce98108264300).
    paths = sorted((root/"generated/mechanical/models").glob("*.mpd"))
    for family in FAMILIES:
        paths.extend(sorted((root/THREE/family).glob("*.mpd")))
    paths.extend(root/p for p in (*EXTRA,EXTRA_CLOSURE))
    library = {}
    for p in paths:
        text = p.read_bytes().decode("utf-8-sig").replace("\r\n","\n")
        for name,block in blocks(text)[1:]:
            library.setdefault(name, block if block.endswith("\n") else block+"\n")
    add = {}
    active = set()
    def visit(name):
        need(name not in active, f"cyclic native reference: {name}")
        if name in add:
            return
        need(name.endswith(".dat") and name in library, f"missing attributed native reference: {name}")
        block = library[name]
        need("0 !LICENSE" in block and "0 !LDRAW_ORG Unofficial" not in block,
             f"not an attributed frozen part: {name}")
        add[name] = block
        active.add(name)
        for child in refs(block):
            visit(child)
        active.remove(name)
    source = blocks(raw.decode("utf-8"))
    need(tuple(name for name,_ in source)==ROOTS and raw.endswith(b"\n"), "unexpected original roots")
    for _,block in source:
        for name in refs(block):
            visit(name)
    embedded = raw+"".join(add.values()).encode("utf-8")
    need(len(add)==128 and sha(embedded)==EMBED_SHA, "closure identity differs")
    return embedded

def prepare(repo, dest, supplied):
    need(not os.path.lexists(dest), "output already exists")
    if supplied is None:
        original = git(repo,"show",f"{TIP}:{ZIP_TRACKED.as_posix()}")
    else:
        original = supplied.read_bytes()
    blob = hashlib.sha1(f"blob {len(original)}\0".encode()+original).hexdigest()
    need(sha(original)==ZIP_SHA and blob==ZIP_BLOB, "ZIP identity differs from frozen Git blob")
    with zipfile.ZipFile(io.BytesIO(original)) as f:
        raw = f.read(RAW_NAME)
    need(sha(raw)==RAW_SHA, "unexpected three-root MPD identity")
    need(dest.parent.is_dir(), "output parent must already exist")
    with tempfile.TemporaryDirectory(prefix=".quad-native-preflight-",dir=dest.parent) as stage:
        work = Path(stage)/"inputs"
        work.mkdir()
        tree = work/"c5835d"
        tree.mkdir()
        clean = git(repo,"archive",BASE,"--",*ARTS)
        with tarfile.open(fileobj=io.BytesIO(clean)) as f:
            f.extractall(tree,filter="data")
        viewer = tree/THREE/"viewer"
        env = dict(os.environ, QC_EXTRA_MPD=os.pathsep.join(str(tree/p) for p in EXTRA))
        env.pop("NODE_OPTIONS",None)
        mesh_run = subprocess.run(["node","--max-old-space-size=4096",str(viewer/"build-assets.cjs"),*EXTRA_ARGS],
                                  cwd=tree, env=env, text=True, stdout=subprocess.PIPE, check=True)
        need(mesh_run.stdout.strip()=="54 LDraw part meshes, 0 network requests", "unexpected frozen mesh generation report")
        need(sha((viewer/"meshes.js").read_bytes())==CACHE_SHA, "mesh cache identity differs")
        (work/EMBED).write_bytes(palm_closure(tree,raw))
        (work/ZIP_NAME).write_bytes(original)
        need(not os.path.lexists(dest), "output already exists")
        shutil.move(str(work), str(dest))
    print(mesh_run.stdout.strip())
    print(f"meshes.js sha256 {CACHE_SHA}")
    print(f"{EMBED}: 128 attributed blocks; sha256 {EMBED_SHA}")
    print("Local source prerequisites only. Browser, asset publication and hardware are not approved.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("repo","output","palm-zip"):
        p.add_argument("--"+flag,type=lambda a:Path(a).absolute(),required=flag!="palm-zip")
    a = p.parse_args()
    try:
        prepare(a.repo,a.output,a.palm_zip)
    except subprocess.CalledProcessError as e:
        print(f"PREPARE_HOLD: local build failed (exit {e.returncode}): {(e.stderr or b'').decode(errors='replace') if isinstance(e.stderr,bytes) else (e.stderr or '')}",file=sys.stderr)
        return 1
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:
        print(f"PREPARE_HOLD: {e}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
