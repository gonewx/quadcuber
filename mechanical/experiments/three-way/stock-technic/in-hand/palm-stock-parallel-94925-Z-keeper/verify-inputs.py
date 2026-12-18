#!/usr/bin/env python3
from hashlib import sha256
from pathlib import Path
from sys import argv

assert len(argv) == 4, 'expected fixed c5835d root, extractor, and geometry helper'
r, extract, helper = (Path(a).resolve() for a in argv[1:])
T = r / 'mechanical/experiments/three-way'
S = T / 'stock-technic'
offaxis = Path(__file__).resolve().parent.parent / 'palm-stock-parallel-94925-offaxis/audit.py'
sources = {
    r/'mechanical/inputs/baseline-machine-899.mpd': '5cca7bad1c805721a38065e0834d7741e020ada15a6ab960021b82d7b8fb6d56',
    S/'turntable/correction/native_check.py': '85b37458f1191b2094f511cbe0b9765a0472f88e0223844c6ab7a93b929eeabb',
    S/'turntable/correction/dual-APQ-opposed-12.mpd': '23461658501f9c891edc58d8441968fe74bbb61b8205489df7af59323457d168',
    S/'four-arm/axial/narrow-root/four-stators-horizontal-both.mpd': '6e1ecf56589b9263e2a631f41d43210eb1933497dd690cfb06f437af9e49ce2f',
    S/'four-arm/wing-r8/narrow-contact/R8-stock-narrow-pad-B-s16-closed.mpd': '7329ce6d37e5270bcd388b8e672ba1f558ead9c68da9f3ec2aaa54f1edfc55be',
    S/'four-arm/axial/ldraw/94925.zip': '6ef499040006252e8bfdf2359143be3d9a44d7d2d0e833803abb2eecef544e70',
    T/'viewer/meshes.js': '26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063',
    T/'in-hand/model.js': '839c13b20781fe0957757dce6ef35bb2628720456091ea3df83e546b8b431c86',
    extract: '6d588e7aad39127273ff6f3e4d345cea6047768993bc6e710b9dd9a7aa479510',
    helper: '0bf8b2358969853b3edcffe2c7b54dd765a15d27668fddc59381d2decea99ba6',
    offaxis: '7431011ffcbac58785114c8004d0328c5f8cf71c1aab1b70b3f1171514aa2691',
}
for path, expected in sources.items():
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f'missing or wrong frozen input: {path}')
print(f'{len(sources)} fixed source fingerprints; no physical acceptance')
