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
    module = z.read("parts/s/64781s02.dat").decode()
assert len(refs(module.splitlines(), "toothr.dat")) == 1

answers = {}
for name, lines in [
    ("87761", items(sources[1].read_text(), "87761.dat")),
    ("64781", long_rack.splitlines()),
]:
    centers = sorted(D(r[2]) for r in refs(lines, "64781s02.dat"))
    assert len(centers) == {"87761": 6, "64781": 22}[name]
    assert all(b-a == 8 for a,b in zip(centers, centers[1:]))
    pitch = D("0.4") * 8
    span = (centers[-1] - centers[0]) * D("0.4")
    answers[name] = {
        "actual_tooth_modules": len(centers),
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
    "not_verified": ["installed continuous mesh", "clearance and end support", "actual servo travel", "independent lock drive", "load", "inventory"],
}
assert result["ideal_rotation_for_48mm_deg"] == "225"
assert [r["tooth_center_span_mm"] for r in answers.values()] == ["16.0", "67.2"]
print(json.dumps(result, indent=2, sort_keys=True))
