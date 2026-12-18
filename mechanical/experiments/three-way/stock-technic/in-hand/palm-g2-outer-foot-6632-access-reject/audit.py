#!/usr/bin/env python3
"""Narrow witness: native right heel blocks a native link from +X."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("baseline", type=lambda p: Path(p).resolve())
a = parser.parse_args()
T = a.baseline / "mechanical/experiments/three-way/stock-technic"
assets = {
    "old": (a.baseline / "mechanical/inputs/baseline-machine-899.mpd",
            "5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56"),
    "narrow": (T / "four-arm/wing-r8/narrow-contact/R8-stock-narrow-pad-B-s16-closed.mpd",
               "7329ce6d37e5270bcd388b8e672ba1f558ead9c68da9f3ec2aaa54f1edfc55be"),
}
def lib(path, checksum):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"not the exact native source: {path.name}")
    return {key.lower(): body for key, body in
            (s.split("\n", 1) for s in data.decode().replace(chr(92), "/").split("0 FILE ")[1:])}

D = {**lib(*assets["narrow"]), **lib(*assets["old"])}
@lru_cache(None)
def native_triangles(key):
    out = []
    for line in D[key].splitlines():
        atoms = line.split()
        if not atoms:
            continue
        if atoms[0] == "1":
            matrix = np.array(atoms[5:14], float).reshape(3, 3)
            out.extend(native_triangles(" ".join(atoms[14:]).lower()) @ matrix.T + np.array(atoms[2:5], float))
        elif atoms[0] in ("3", "4"):
            v = np.array(atoms[2:], float).reshape(-1, 3)
            out.append(v[[0, 1, 2]])
            if atoms[0] == "4":
                out.append(v[[0, 2, 3]])
    return np.array(out).reshape(-1, 3, 3)

X, Y, Z = np.eye(3)
L = np.array([-Z, Y, X])
A = np.diag([1., -1., -1.])
checker = T / "turntable/correction/native_check.py"
if hashlib.sha256(checker.read_bytes()).hexdigest() != "85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb":
    raise ValueError("not the exact native triangle-check helper")
crossing = runpy.run_path(str(checker))["crossing"]
heelC = [64., -48., 16.]
heel = native_triangles("32523.dat") * .4 @ A + heelC
results = []
for z in (8., 24.):
    center = [76., -46., z]
    link = native_triangles("6632.dat") * .4 @ A @ L + center
    for u in np.linspace(16., 0., 129):
        p = crossing(link + u * X, heel)
        if p is not None and len(p) > 0:
            results.append({"beam_home_mm": center, "first_strict_sample_distance_to_target_mm": float(u),
                            "point_mm": np.array(p, dtype=float).tolist()})
            break
    else:
        raise RuntimeError("expected hard obstruction not reproduced")
assert [w["first_strict_sample_distance_to_target_mm"] for w in results] == [11.125, 11.125]
print(json.dumps({
    "proposed_motion": "native 6632 approaching from +X; does not move the original G2 foot",
    "only_compared_parts": ["6632.dat", "32523.dat"],
    "heel_datum_mm": heelC,
    "native_inputs_sha256": {k: h for k, (_, h) in assets.items()},
    "checker_sha256": hashlib.sha256(checker.read_bytes()).hexdigest(),
    "sample_mm": .125, "sampled_not_continuous_onset": True,
    "witnesses": results, "mechanism_or_assembly_accepted": False,
    "physical_accepted": False, "hardware_commands": 0,
}, indent=2, sort_keys=True))
