"""Stock rack tooth-center budget; this does not model mesh or clearances."""
from decimal import Decimal as D
from pathlib import Path
import json, sys
from zipfile import ZipFile
from hashlib import sha256

root = Path(sys.argv[1])
mechanical = root / "mechanical"
stock = mechanical / "experiments/three-way/stock-technic"
sources = [
    mechanical / "inputs/baseline-machine-899.mpd",
    stock / "turntable/correction/dual-APQ-opposed-12.mpd",
    stock / "four-arm/axial/ldraw/64781.zip",
]

def items(text, name):
    sought = f"0 file {name}"
    lines = iter(text.replace("\\", "/").splitlines())
    for line in lines:
        if line.strip().lower() == sought:
            break
    else:
        raise ValueError(name)
    for line in lines:
        if line.startswith(("0 FILE ", "0 NOFILE")):
            break
        yield line

def refs(lines, name):
    tokens = (line.split() for line in lines)
    return [
        row for row in tokens
        if row and row[0] == "1" and row[-1].replace(chr(92), "/").rsplit("/", 1)[-1] == name
    ]


gear = len(refs(items(sources[0].read_text(), "s/3648s01.dat"), "tooth24.dat"))
assert gear == 24
with ZipFile(sources[2]) as z:
    long_rack = z.read("parts/64781.dat").decode()
    long_end = z.read("parts/s/64781s01.dat").decode()
    module = z.read("parts/s/64781s02.dat").decode()
assert len(refs(module.splitlines(), "toothr.dat")) == 1

def point(row):
    return [D(v) for v in row[2:5]]

def apply_axis(row, local):
    return (D(row[2]) + sum(D(a)*b for a,b in zip(row[5:8], local))).normalize()

short_mpd=sources[1].read_text()
short=list(items(short_mpd,"87761.dat"))
short_end=list(items(short_mpd,"s/87761s01.dat"))
# The reusable module places its actual tooth at local X0/Z-4;
# the short end instead models one tooth directly: its tip uses
# the centered rectangle between the two named flank faces.
tooth=refs(module.splitlines(),"toothr.dat")
tip=refs(short_end,"rect3.dat")
tip=[row for row in tip if point(row)==[28,D("-7.5"),0]]
assert len(tip)==1
assert "4 16 31 -2.5 -10 29 -7.5 -10 27 -7.5 -10 25 -2.5 -10" in short_end
assert "4 16 25 -2.5 10 27 -7.5 10 29 -7.5 10 31 -2.5 10" in short_end
eye=refs(long_end.splitlines(),"connhole.dat")
assert len(eye)==1 and point(eye[0])==[0,0,-50]
eyes=sorted(apply_axis(row,point(eye[0])) for row in refs(long_rack.splitlines(),"64781s01.dat"))
assert eyes==[-120,120]
# The end-hole exterior cylinder has radius 10 LDU (see end primitive).
long_length=(eyes[-1]-eyes[0]+20)*D("0.4")
assert long_length==104
answers = {}
for name, lines in [("87761", short), ("64781", long_rack.splitlines())]:
    module_centers = sorted(apply_axis(row,point(tooth[0])) for row in refs(lines,"64781s02.dat"))
    ends = sorted(apply_axis(row,point(tip[0])) for row in refs(short,"87761s01.dat")) if name=="87761" else []
    centers=sorted(module_centers+ends)
    assert len(centers)=={"87761":8,"64781":22}[name]
    if name=="87761":
        assert ends==[-28,28] and module_centers==[-20,-12,-4,4,12,20]
    assert all(b-a == 8 for a,b in zip(centers, centers[1:]))
    pitch = D("0.4") * 8
    span = (centers[-1] - centers[0]) * D("0.4")
    answers[name] = {
        "actual_tooth_count": len(centers),
        "integral_end_teeth": len(ends),
        "reused_tooth_modules": len(module_centers),
        "pitch_mm": str(pitch),
        "tooth_center_span_mm": str(span),
        "candidate_center_span_remaining_after_48mm": str(span-48),
    }

pitch = D("3.2")
result = {
    "sources_sha256": {str(p.relative_to(root)): sha256(p.read_bytes()).hexdigest() for p in sources},
    "3648b_native_tooth_count": gear,
    "ideal_rotation_for_48mm_deg": str(48 * D(360) / (pitch * gear)),
    "ideal_travel_in_270deg_mm": str(270 * pitch * gear / D(360)),
    "rack_center_only": answers,
    "64781_nominal_outer_length_mm": str(long_length),
    "64781_if_rack_translates_48mm_swept_axis_span_mm": str(long_length+48),
    "not_verified": ["installed continuous mesh", "clearance and end support", "actual servo travel", "independent lock drive", "load", "inventory"],
}
assert result["ideal_rotation_for_48mm_deg"] == "225"
assert [r["tooth_center_span_mm"] for r in answers.values()] == ["22.4", "67.2"]
print(json.dumps(result, indent=2, sort_keys=True))
