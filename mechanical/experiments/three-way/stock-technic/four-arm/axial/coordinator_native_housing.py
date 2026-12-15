"""Shared stock housing check; standalone from legacy B5.1 loader drivers."""
from __future__ import annotations

from pathlib import Path
import json
import importlib.util
from hashlib import sha256
import os
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
REPO_MODEL = HERE.parent
STOCK = REPO_MODEL if (REPO_MODEL/'nose16'/'nose24.py').is_file() else REPO_MODEL/'one'
NOSE = STOCK/'nose16' if (STOCK/'nose16'/'nose24.py').is_file() else STOCK/'nose24'
CHECKS = REPO_MODEL/'checks' if (REPO_MODEL/'checks'/'sweep_assembly.py').is_file() else REPO_MODEL/'two'
if "QC_STOCK_BASE" not in os.environ:
    for parent in HERE.parents:
        if (parent/'mechanical'/'candidate.py').is_file():
            os.environ['QC_STOCK_BASE']=str(parent)
            break
sys.path[:0]=[str(NOSE),str(CHECKS)]

reference=os.environ.get("QC_HOUSING_REFERENCE","current")
if reference not in ("current","105"):
    raise ValueError("Use QC_HOUSING_REFERENCE=current or 105.")
history=HERE/'narrow-root'/'housing-105'
historic_original=history/'nose24-source-original.py'
frozen=history/'nose24-frozen105.py'
if reference=="105" and frozen.is_file():
    spec=importlib.util.spec_from_file_location('stock_housing_reference_105',frozen)
    N=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(N)
else:
    import nose24 as N
    if reference=="105" and len(N.one(16.,0.,True))!=105:
        raise FileNotFoundError(f"Archived 105-part source not available: {frozen}")
import sweep_samples as SAT
import sweep_assembly as TREE

M = N.C.m
CUBE = np.full(3,28.)


def box(tri):
    return tri.min(axis=(0,1)),tri.max(axis=(0,1))


def first(a,b):
    bb=[(k,n,t,*box(t)) for k,n,t in b]
    if not bb:
        return None
    lo=np.array([v[3] for v in bb]); hi=np.array([v[4] for v in bb])
    for k,n,p in a:
        l,h=box(p)
        at=np.flatnonzero(np.all(lo<h,axis=1)&np.all(l<hi,axis=1))
        for j in at:
            kid,kn,mesh,*_=bb[j]
            out=TREE.mesh_cross(p,mesh)
            if out is not None:
                return {"parts":[k,kid],"ldraw":[n,kn],"point_native_mm":out[0].tolist(),
                        "triangles":[out[1],out[2]]}
    return None


def first_cube(seq):
    for p,n,x in seq:
        keep=np.flatnonzero(np.all(x.max(axis=1)>-CUBE,axis=1)&np.all(x.min(axis=1)<CUBE,axis=1))
        for j in keep[SAT.sat(x[keep],CUBE)<1e-8]:
            q=SAT.interior(x[j],CUBE)
            if q is not None and (d:=float((CUBE-np.abs(q)).min()))>1e-8:
                return {"part_id":p,"part":n,"depth_mm":d,"triangle_witness_mm":q.tolist()}
    return None


def moving_tray():
    # Housing-only publishing and AABB budgets deliberately don't need the old
    # loader or old head; load the specific native tray revision only for a
    # check that asks for it, and make a missing dependency fail rather than
    # silently pass.
    from two_oem_stop48 import fixture
    return tuple((a,b,c) for a,b,c,d in fixture(48.8) if d in ('moving','short-lever'))


def mpd(parts,path):
    N.CORE.mpd(parts,path)



def source_geometry():
    nose=Path(N.__file__)
    core=Path(N.CORE.__file__)
    origin=historic_original if reference=="105" and historic_original.is_file() else nose
    return dict(nose_source_sha256=sha256(origin.read_bytes()).hexdigest(),
                load_adapter_sha256=sha256(nose.read_bytes()).hexdigest(),
                core_source_sha256=sha256(core.read_bytes()).hexdigest(),
                docked_module_native_instances=len(N.one(16.,0.,True)),
                retracted_module_native_instances=len(N.one(0.,0.,False)))



def output_dir():
    """Never replace older evidence with a different input module revision."""
    meta=source_geometry()
    dest=HERE/'narrow-root'/f"housing-{meta['docked_module_native_instances']}"
    seal=dest/'SOURCE.json'
    if seal.is_file() and json.loads(seal.read_text())!=meta:
        dest=dest.with_name(dest.name+'-'+meta['nose_source_sha256'][:8])
        seal=dest/'SOURCE.json'
        if seal.is_file() and json.loads(seal.read_text())!=meta:
            raise RuntimeError(f'Refusing to overwrite a different geometry revision at {dest}')
    dest.mkdir(parents=True,exist_ok=True)
    if not seal.is_file():
        seal.write_text(json.dumps(meta,indent=2)+'\n')
    return dest
