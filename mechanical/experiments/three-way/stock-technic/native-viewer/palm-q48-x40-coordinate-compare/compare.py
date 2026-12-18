#!/usr/bin/env python3
"""Render two pinned CAD investigations as separate, read-only AABB projections."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import hashlib
import io
import json
from math import isclose
from pathlib import Path
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np

THREE = Path("mechanical/experiments/three-way")
STOCK = THREE / "stock-technic"
X40 = STOCK / "in-hand/palm-fixed-u-x40-local-return"
NATIVE = STOCK / "native-viewer/first-same-revision-diagnostics"
EXPERIMENT = {
    X40 / "x40-direct.py": "28e0aa96f41b0f132c5859cf1c0829e82915af62c0eac279082ef536be969319",
    X40 / "witness.txt": "e1871aef0b3cbe1b90772c94c2f61e9dc82d560f29cc892d91a8185645bf5998",
    NATIVE / "palm-q48-reference-audit.json": "50ba540bbf45b814a2a283a7f6acdcd00d99eb78c02d9e5b025a0bb60a92a685",
    STOCK / "in-hand/palm-64781-slide-sweep/extract.cjs": "6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510",
}
HISTORY = {
    Path("mechanical/inputs/baseline-machine-899.mpd"): "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56",
    STOCK / "turntable/correction/dual-APQ-opposed-12.mpd": "23461658501f9c891edc58d8441968fe74bbb61b8205489df7af59323457d168",
    STOCK / "turntable/correction/native_check.py": "85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb",
    THREE / "in-hand/model.js": "839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86",
    THREE / "viewer/meshes.js": "26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063",
}

def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(root, manifest):
    for name, digest in manifest.items():
        f = root / name
        require(f.is_file(), f"required source absent: {name}")
        require(hashlib.sha256(f.read_bytes()).hexdigest() == digest,
                f"source identity failed: {name.name}")


def vec(a):
    return [round(float(x), 6) + 0. for x in a]


def box(g):
    a = np.asarray(g).reshape(-1,3)
    require(a.size and np.isfinite(a).all(), "invalid geometry for nominal bounds")
    lo, hi = a.min(0), a.max(0)
    require(np.all(hi > lo), "degenerate nominal part bounds")
    return [vec(lo), vec(hi)]


def stock_right(k):
    if k == "D_ground_frame":
        return "39790.dat", "plate"
    if "keeper" in k:
        end = k.split("_", 1)[1]
        return (("32278.dat", "keeper") if end == "beam" else
                ("43093.dat", "keeper") if end == "stop" else ("2780.dat", "keeper"))
    if "angle6536" in k:
        return "6536.dat", "frame"
    if "Upright32316" in k or k.startswith(("D_upper_", "D_lower_")):
        return "32316.dat", "frame"
    if "32523" in k or k == "D_pad":
        return "32523.dat", "frame"
    if "pin43093" in k:
        return "43093.dat", "pin"
    if "6558" in k:
        return "6558.dat", "pin"
    if "2780" in k:
        return "2780.dat", "pin"
    raise ValueError(f"unknown audited right-branch part: {k}")


def compare(exp, base):
    pin(exp, EXPERIMENT)
    pin(base, HISTORY)
    old_ref = json.loads((exp / NATIVE / "palm-q48-reference-audit.json").read_text())
    old = old_ref["body"]
    require(old["case"] == "palm-q48-fixed-u-wrist-base-REJECT" and old["motionKey"] is None,
            "wrong legacy case")
    script = exp / X40 / "x40-direct.py"
    stdout = io.StringIO()
    argv = sys.argv
    try:
        sys.argv = [str(script), str(base), str(exp / STOCK / "in-hand/palm-64781-slide-sweep/extract.cjs")]
        with redirect_stdout(stdout):
            m = runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.argv = argv
    require(stdout.getvalue().encode() == (exp / X40 / "witness.txt").read_bytes(),
            "X40 independent witness changed; no comparison emitted")
    # The original script reuses its extraction argv variable d as a stage distance.
    # Read the pinned named extractor again; do not change the frozen CAD program.
    source = json.loads(subprocess.check_output([
        "node", str(exp / STOCK / "in-hand/palm-64781-slide-sweep/extract.cjs"), str(base), "48"
    ]))
    parts = {p["id"]: p for p in source["inherited"]}
    require(len(parts) == 198 and source["axis"] == "RH_Y_UP millimetres", "wrong inherited basis")
    require(all(source["pose"][f"{s}-slide"] == 48 for s in ("x-p","x-n","z-p","z-n"))
            and source["pose"]["layer-roll"] == 0, "not q48/U0")
    q = m["q"]
    show_old = []
    for p in old["placements"]:
        ident, stock = p["id"], p["stock"]
        centre = np.array(p["posLDU"]) * [.4,-.4,-.4]
        require(np.allclose(centre, parts[ident]["center"], atol=1e-8, rtol=0)
                and parts[ident]["part"] == stock, "old frozen refs differ from the native q48 cache")
        show_old.append(dict(id=ident, stock=stock, role="pin" if "pin-" in ident else "frame",
                             boundsMm=box(q[ident]), nativeOriginMm=vec(centre)))
    crossings = []
    for p in old["strictCrossingsStillPresent"]:
        a,b = p["left"],p["right"]
        point = m["cross"](q[a], q[b])
        require(point is not None and np.allclose(point, p["sourceRH_XYZmm"], atol=1e-6, rtol=0),
                "legacy strict-crossing witness changed")
        crossings.append(dict(pair=[a,b], pointMm=vec(point)))
    new, stored = m["new"], m["added"]
    require((len(show_old),len(crossings),len(new),len(stored)) == (5,5,28,8),
            "unexpected native part or witness count")
    require(not ({p["id"] for p in show_old} & (set(new) | set(stored))),
            "legacy component moved into different right-branch study")
    show_right = []
    all_right = {**new, **stored}
    for ident, g in all_right.items():
        stock,role = stock_right(ident)
        show_right.append(dict(id=ident, stock=stock, role=role, boundsMm=box(g)))
    side = m["side"]
    gap, a, b = min((m["boxgap"](g,t), name, ident) for name,g in all_right.items() for ident,t in side.items())
    lo,hi = m["bb"](all_right[a]); other_lo,other_hi = m["bb"](side[b])
    separating = np.maximum(lo-other_hi,other_lo-hi)
    require(str("XYZ"[int(np.argmax(separating))]) == "Y", "q48 separating axis changed")
    # The outer pin vs the old side ring is a local AABB comparison, not a complete palm comparison.
    y_gap = min(box(g)[0][1] for g in m["roll"].values()) - max(box(g)[1][1] for g in all_right.values())
    require((a,b) == ("D_outer6558_-1", "x-p-shell-rim0-h-1") and isclose(gap,.4,abs_tol=1e-8)
            and isclose(y_gap,12.,abs_tol=2e-6), "known separating-coordinate witnesses changed")
    caps = [box(q[k])[1][1] for k in m["Caps"]]
    require(caps == [-28.]*4, "original four central cap heights changed")
    report = dict(
        coordinateSystem="RH_Y_UP_XYZ_mm", commonNominalPostTopYmm=-28.,
        browserVerified=False, geometryAssetIncluded=False, staticEnvelopeProjectionOnly=True,
        stageLinks=[], sourceRevision="f33d4ae843828331ca854ae96c9e0d5a9eb96144",
        nativeRevision="c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f",
        sourceSHA256={str(p):h for p,h in {**EXPERIMENT,**HISTORY}.items()},
        studies=[
            dict(id="legacy-q48-wrist-foot-reject", motionKey=None, physicalAcceptance=False,
                 oldWristFootFullModelRepaired=False, parts=show_old, strictCrossings=crossings),
            dict(id="x40-local-right-return-hold", motionKey=None, physicalAcceptance=False,
                 fixedCommonReturnKnown=False, parts=show_right, sharedSourceCentralCaps=4,
                 nominalConstructionStages=24, nominalConstructionRequiresOriginalUServiceGroupPlusYmm=8.,
                 parkedSideSeparatingCoordinate=dict(pair=[a,b], axis="Y", gapMm=round(gap,6), targetBoundsMm=box(side[b])),
                 UOnlyVerticalBoundsGapMm=round(y_gap,6), opposedBranchVerified=False,
                 upperPinPositiveRetention=False, lowerKeeperHasOnlyElasticSelfRetention=True,
                 fullSideClosure48To0Verified=False, mediumMotorRemountVerified=False)
        ])
    return report


def add(parent, tag, attrs=None, value=None):
    el = ET.SubElement(parent, tag, {} if attrs is None else {k:str(v) for k,v in attrs.items()})
    if value is not None:
        el.text = value
    return el


def svg(report):
    root = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg", "viewBox":"0 0 1110 1374",
                             "width":"1110","height":"1374","role":"img","data-motion":"none"})
    add(root,"title",value="单掌旧腕足与 X40 右枝：独立名义 CAD 坐标")
    add(root,"desc",value="共尺度二维轴向包围盒示意；两项独立静态调查，不是修复前后、实物验证或动作。")
    add(root,"rect",dict(x=0,y=0,width=1110,height=1374,fill="#f2f4f8"))
    def label(parent, x,y,value, size=14,color="#18253f",weight=500):
        add(parent,"text",dict(x=x,y=y,fill=color,**{"font-size":size,"font-weight":weight,"font-family":"sans-serif"}),value)
    label(root,24,40,"单掌：旧腕足红证 / 独立 X40 右枝",29,weight=700)
    label(root,24,68,"同刻度、同原始坐标；左右不是可切换状态。矩形是原生网格轴向包围盒，不是零件轮廓。",16)
    label(root,30,114,"原腕足 q48 / 5 件原始截取",20,"#9f292a",700)
    label(root,572,114,"新 X40 / 36 件局部右枝（无共同锚座）",20,"#084c64",700)
    for pi,case in enumerate(report["studies"]):
        origin_x = [35,577][pi]
        col = ["legacy","x40"][pi]
        for axis, suffix, low, high, oy in [(1,"xy",-176,48,133),(2,"xz",-72,72,820)]:
            scl=3
            g = add(root,"g",{"id":col+"-"+suffix,"data-mm-scale":scl})
            x0,x1 = -84,84
            def point(p):
                return [round(v,4) for v in (origin_x+scl*(p[0]-x0), oy+scl*(high-p[axis]))]
            def xy(x,z):
                p=[0,0,0];p[0]=x;p[axis]=z;return point(p)
            bw,bh=scl*(x1-x0),scl*(high-low)
            # XY has different vertical extent than XZ; scale is identical across all four panels.
            add(g,"rect",dict(x=origin_x,y=oy,width=bw,height=bh,rx=6,fill="#ffffff",stroke="#94a4bd"))
            def line(a,b,color,dash=None,w=1):
                d={"x1":a[0],"y1":a[1],"x2":b[0],"y2":b[1],"stroke":color,"stroke-width":w}
                if dash: d["stroke-dasharray"]=dash
                add(g,"line",d)
            for x in range(-80,81,16):
                u,_ = xy(x,high); line([u,oy],[u,oy+bh],"#e1e8f0" if x else "#91a1b5")
                if x % 32 == 0: label(g,u-8,oy+bh-5,str(x),10,"#485c76")
            for y in range(-160 if axis == 1 else -64,33 if axis == 1 else 65,16):
                _,v=xy(x0,y); line([origin_x,v],[origin_x+bw,v],"#e1e8f0" if y else "#91a1b5")
                if y % 32 == 0: label(g,origin_x+3,v-2,str(y),10,"#485c76")
            label(g,origin_x+14,oy+21,f"X–{'Y' if axis == 1 else 'Z'} · mm",13)
            label(g,origin_x+bw-38,oy+bh-7,"→ +X",10,"#485c76")
            if axis == 1:
                _,v=xy(x0,-28.); line([origin_x,v],[origin_x+bw,v],"#64748b","4 4")
                label(g,origin_x+18,v-5,"四柱帽共同源读数：Y −28",11,"#485c76")
            colours={"plate":"#246385","frame":"#057887","keeper":"#a95e13","pin":"#7650a1"}
            order={"plate":0,"frame":1,"pin":2,"keeper":3}
            for p in sorted(case["parts"],key=lambda a:order[a["role"]]):
                A,B = p["boundsMm"]
                require(x0 <= A[0] <= B[0] <= x1 and low <= A[axis] <= B[axis] <= high,
                        "bounds exceed plot; no clipped nominal geometry allowed")
                x,y=point([A[0],B[1],B[2]])
                X,Y=point([B[0],A[1],A[2]])
                c = colours[p["role"]] if pi else ("#ac4040" if p["role"]=="pin" else "#8a5d5d")
                node=add(g,"rect",dict(x=x,y=y,width=round(X-x,4),height=round(Y-y,4), fill=c,
                       stroke=c,**{"stroke-width":1.25,"fill-opacity":.10 if pi else .14}))
                add(node,"title",value=f'{p["id"]} · {p["stock"]}')
            if pi == 0:
                for n,w in enumerate(case["strictCrossings"],1):
                    x,y=point(w["pointMm"])
                    for s in (-1,1):
                        line([x-5,y-5*s],[x+5,y+5*s],"#c51717",w=2)
                    z=add(g,"g")
                    add(z,"title",value=f'{n}: {w["pair"][0]} × {w["pair"][1]}')
            else:
                x,z=xy(40,-40 if axis==1 else 0)
                line([x,z-20],[x,z+20],"#084c64","3 2",1.5)
                label(g,x+6,z-12,"X40",11,"#084c64",700)
    label(root,30,1282,"左：5 对严格网格穿入。红叉是原 CAD 的实际命中，不是实机判断。",14,"#8f292a",700)
    label(root,572,1282,"右：q48 与侧杯部件 Y 界 0.40 mm；与 U 原构件 Y 界 12.0 mm。",14,"#084c64",700)
    label(root,572,1305,"只对已审范围。固定回力、卡销防脱、q48→0 未验。",14,"#084c64")
    label(root,30,1351,"HOLD · 不授权接管、不拼两组合件、不复原魔方；非三维、非动画、非现场测量。",14,weight=700)
    ET.indent(root)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("experiment","baseline","output"):
        cli.add_argument("--"+key, type=Path, required=True)
    args=cli.parse_args()
    try:
        require(not args.output.exists() and not args.output.is_symlink(), "output must be a new path")
        report=compare(args.experiment.resolve(strict=True), args.baseline.resolve(strict=True))
        image=svg(report)
        args.output.mkdir()
        (args.output/"palm-q48-x40-coordinates.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (args.output/"palm-q48-x40-coordinate-compare.svg").write_bytes(image)
    except (ValueError, OSError, KeyError, AssertionError, subprocess.CalledProcessError) as e:
        print(f"COMPARISON_HOLD: {e}",file=sys.stderr)
        return 3
    print("HOLD: old 5 parts/5 strict hits, X40 28 + 8 audited parts; static AABB only; no motion")
    return 0

if __name__ == "__main__":
    sys.exit(main())
