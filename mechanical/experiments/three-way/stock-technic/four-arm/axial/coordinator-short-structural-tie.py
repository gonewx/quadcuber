"""Actual two-axle stock correction for combined X104 vertical feed clearance."""
from __future__ import annotations

from hashlib import sha256
import json
from itertools import product
from math import radians, sin, sqrt
from pathlib import Path
import numpy as np
import coordinator_native_housing as H

P=Path(__file__).resolve().parent
X=104.
S=sin(radians(2.))
SHIFT=-4.
OLD='3708.dat'
NEW='23948.dat'


def native(s,phi,docked,shorten=True):
    rows=H.N.one(s,phi,docked)
    out=[]
    for p in rows:
        if shorten and p['id'].startswith('fixed-structural-tie-12L-'):
            if p['part']!=OLD or abs(p['xyz_mm'][0]-24.)>1e-8:
                raise RuntimeError('Source geometry changed: revalidate original stationary tie.')
            row=p.copy()
            row['part']=NEW
            row['xyz_mm']=p['xyz_mm'].copy()
            row['xyz_mm'][0]+=SHIFT
            out.append(row)
        else: out.append(p)
    return out


def parametric_points(shorten):
    # For genuine holder models open X parts are fixed or affine in s.
    # All angle-moving rows have exactly rX(phi) from native source.
    rows={}
    for s,dock in ((0.,False),(16.,True)):
        for p in native(s,0.,dock,shorten):
            q=H.N.mesh(p).reshape(-1,3)
            rows.setdefault(p['id'],(p['group'],[]))[1].append(q)
    for key,(kind,r) in rows.items():
        p=np.concatenate(r)
        side=(sqrt(2.)*np.linalg.norm(p[:,1:],axis=1) if kind in ('roll-input-manual','nose-slide-roll')
              else np.abs(p[:,1:]).sum(axis=1))
        yield key,np.maximum(p[:,0],0.),side


def budget():
    result={}
    for label,shorten in (('original',False),('shortened',True)):
        row={}
        for axis,b,cube in (('X',S+S*S,28.*(1.+2*S+2*S*S)+1.),('Z',S,28.*(1.+2*S)+1.)):
            # Signed mount Euler Rz Ry Rx Euler angles each ±2 degrees:
            # inward axis diagonal 0<d<=1, and transverse axes absolute
            # coefficients <=b. Longitudinal translation error separately <=1.
            part_per_vertex=max((float(np.max(u+b*t)),k) for k,u,t in parametric_points(shorten))
            body_plane=X-part_per_vertex[0]-1.
            row[axis]={"limiting_part_id":part_per_vertex[1],
                       "max_forward_projection_of_any_housing_vertex_mm":part_per_vertex[0],
                       "housing_floor_plane_after_signed_mount_error_mm":body_plane,
                       "signed_cube_plus_position_max_mm":cube,
                       "joint_clearance_lower_mm":body_plane-cube}
        result[label]=row
    return result


def own_contact():
    records=[]
    meshes={}
    pair_cache={}
    def signature(p):
        return p['id'],p['part'],tuple(p['xyz_mm']),tuple(np.asarray(p['rot']).ravel())
    def mesh(p):
        k=signature(p)
        if k not in meshes:
            t=H.N.mesh(p)
            meshes[k]=(t,t.min((0,1)),t.max((0,1)))
        return meshes[k]
    def crossing(a,b):
        k=signature(a),signature(b)
        if k not in pair_cache:
            aa,alo,ahi=mesh(a)
            bb,blo,bhi=mesh(b)
            pair_cache[k]=(None if np.any(ahi<blo) or np.any(bhi<alo) else H.TREE.mesh_cross(aa,bb))
        return pair_cache[k]
    for s,phi in product((0.,8.,16.),(-90.,-45.,0.,45.,90.)):
        rows=native(s,phi,s==16.)
        old={p['id']:p for p in H.N.one(s,phi,s==16.)}
        for a in (q for q in rows if q['id'].startswith('fixed-structural-tie-12L-') and q['part']==NEW):
            lim=a['xyz_mm'][2]
            for part in (b for b in rows if b is not a):
                out=crossing(a,part)
                if out is not None:
                    prev=crossing(old[a['id']],part)
                    # Mark only real geometric named existing clamp parts,
                    # even if the local bevel triangulates differently.
                    mounting_piece=part['id'].startswith('fixed-guide-') and part['part']=='32524.dat'
                    axial_bush=('structural-tie-spacing' in part['id'] or part['id'].startswith('fixed-tie-collar')) and abs(part['xyz_mm'][2]-lim)<1e-8
                    records.append(dict(travel=s,local_phi=phi,parts=[a['id'],part['id']],
                           measured_mesh_point=out[0].tolist(),expected_nominal_pin_bore_or_spacer_fit=bool(mounting_piece or axial_bush),
                           same_pair_in_old_12L=prev is not None))
    return records


def export(out):
    for label,s,phi,k in [('withdrawn',0.,-90.,False),('seated',16.,-90.,True),('seated-roll45',16.,-45.,True)]:
        rows=native(s,phi,k)
        f=out/f'11L-tie-{label}.mpd'
        H.mpd(rows,f)
        x=f.read_text().splitlines()
        f.write_text('\n'.join([x[0],'0 Stock 11L shortened tie geometric candidate. NOT a loaded robotic result.',*x[1:]])+'\n')


def main():
    c=own_contact()
    m=budget()
    out=H.output_dir()/'short-tie-11L-candidate'
    out.mkdir(exist_ok=True)
    sig=H.source_geometry()
    raw='\n'.join(H.N.C.files[NEW]).encode()
    result={"status":"HOLD_REAL_TIE_REACTION_FEET_AND_GRIP",
      "base_source_geometry":sig,"part_23948_geometry_sha256_canonical_lines":sha256(raw).hexdigest(),
      "change":"Two stationary 3708 structural through-ties replaced by OEM 23948 at local U20 rather than U24; no guide, snap mount, collar, actuator or bare output moved or removed.",
      "mounts":"Original 23948 end limit U[-23.8,63.8] reaches both physical collars U[-8,-4] and U[52,56]. No bending or extraction trial was performed.",
      "boundary_conditions":"All three mount Euler angles each ±2° and approaching-axis inward translation ≤1mm plus separate all three cube angles ±2° and outward ≤1mm, worst signed sum; continuous slide and full spin taken from exact original roles. No new bridge/feet/cord.",
      "cases":m,"own_cad_checked_named_poses":15,
      "unexpected_crossings":[v for v in c if not v['expected_nominal_pin_bore_or_spacer_fit']],
      "raw_named_joint_pairs":c}
    (out/'true-X104-two-tie-signed-joint.json').write_text(json.dumps(result,indent=2)+'\n')
    export(out)
    print(json.dumps({"cases":m,"sampled_strict_pair_records":len(c),"unexpected":result['unexpected_crossings'][:10]},indent=2))
    assert not result['unexpected_crossings']
    assert min(q['joint_clearance_lower_mm'] for q in m['shortened'].values())>1.

if __name__=='__main__':main()
