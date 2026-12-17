#!/usr/bin/env python3
"""Native 50945 belt seat and finite same-repository rim inventory. No HW interfaces."""
from pathlib import Path, PurePosixPath
import argparse
import collections
import hashlib
import io
import json
import math
import re
import subprocess
import zipfile

import numpy as np

import geometry as g

STOCK = 'c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f'
STOCK_SUB = 'mechanical/experiments/three-way/stock-technic/'
OEM_50951_LOCATION = STOCK_SUB+'turntable/correction/ldraw/'
SUFFIXES = ('.dat', '.mpd', '.ldr', '.zip')
KEYWORD = r'\b(?:wheel|rim|hub|pulley|tyre|tire|tread)\b'
HEAD = re.compile(KEYWORD, re.I)
NATIVE = re.compile(r'^(?:[0-9][0-9a-z_-]*|u[0-9a-z_-]+)\.dat$', re.I)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])

def inventory(repo, commit):
    # Each observation links to a content-addressed Git blob. No untracked asset or online lookup.
    rows = git(repo, 'ls-tree', '-r', '-z', commit, '--', 'mechanical', 'generated/mechanical').decode().split('\0')
    index = collections.defaultdict(list)
    manifest = []
    count = collections.Counter()
    def sections(raw, locator, blob):
        suffix = PurePosixPath(locator).suffix.lower()
        count[suffix] += 1
        if suffix == '.zip':
            with zipfile.ZipFile(io.BytesIO(raw)) as arc:
                for name in sorted(arc.namelist()):
                    if name.lower().endswith(SUFFIXES):
                        sections(arc.read(name), locator+'!'+name, blob)
            return
        name = PurePosixPath(locator.split('!')[-1]).name if suffix == '.dat' else None
        first = True
        for line in raw.decode(errors='replace').splitlines():
            if line.startswith('0 FILE '):
                name = PurePosixPath(line[7:].strip().replace('\\','/')).name
                first = True
                continue
            if name and first and line.strip():
                first = False
                if NATIVE.fullmatch(name) and line.startswith('0 ') and HEAD.search(line[2:]):
                    key = (name, line[2:])
                    index[key].append((locator, blob))
    for row in rows:
        if not row:
            continue
        info, path = row.split('\t', 1)
        _, _, blob = info.split()
        if path.lower().endswith(SUFFIXES):
            b = git(repo,'cat-file','blob',blob)
            manifest.append(blob+' '+path+'\n')
            sections(b,path,blob)
    return dict(commit=commit, path_scope=['mechanical','generated/mechanical'],
                scanned_file_including_zip_members=dict(sorted(count.items())),
                selected_tracked_source_paths_sha256=sha(''.join(manifest).encode()),
                native_named_radial_asset_header_candidates=[
                    dict(part=n,description=d,first_source=sorted(s)[0][0],source_blob=sorted(s)[0][1],duplicate_scan_occurrences=len(s))
                    for (n,d),s in sorted(index.items())])

def ray_mesh(o,d,T):
    p=T[:,0];e=T[:,1]-p;b=T[:,2]-p
    a=np.cross(d,b);det=np.einsum('ij,ij->i',e,a)
    t=o-p; f=np.cross(t,e); den=np.where(abs(det)>1e-10,det,1.)
    u=np.einsum('ij,ij->i',t,a)/den; v=f@d/den
    w=np.einsum('ij,ij->i',b,f)/den
    z=(abs(det)>1e-10)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(w>=0.)
    return np.unique(np.round(w[z],8)).tolist()

def radius_range(P,a):
    V=P.reshape(-1,3)
    C=np.delete(V,a,axis=1)
    q=np.max(np.linalg.norm(C,axis=1))
    return dict(axial_range_mm=[float(V[:,a].min()),float(V[:,a].max())],
                axial_width_mm=float(np.ptp(V[:,a])), maximum_vertex_radius_mm=float(q))

def radial(M, part, t):
    T=M.mesh(part)*.4
    f=np.asarray([math.cos(.11),math.sin(.11),0.])
    c=np.array([0.,0.,t])-20*f
    return [round(r-20,8) for r in ray_mesh(c,f,T) if r>20.0000001]

def min_seg(a,b):
    d=b-a
    q=np.dot(d,d)
    return np.linalg.norm(a+d*(np.clip(-np.dot(a,d)/q,0.,1.) if q else 0.))

def bore_min(T,z,r):
    # 16-sided source polygon, exact slice true segments; ignore larger faces outside target belt.
    nr=[]
    tris=[]
    for i,F in enumerate(T):
        s=[]
        for a,b in zip(F,np.roll(F,-1,axis=0)):
            x,y=a[2]-z,b[2]-z
            if x==0.: s.append(a[:2])
            if x*y<0.:s.append((a+(b-a)*(-x/(y-x)))[:2])
        if len(s)>=2 and max(np.linalg.norm(s,axis=1))<r:
            nr.append(min_seg(s[0],s[1]))
            tris.append(i)
    assert nr
    return float(min(nr)),len(tris)

def part_in_source(M,n):
    B='\n'.join(M.files[n]).encode()
    return dict(part=n,baseline_parsed_section_sha256=sha(B))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--stock',type=Path,required=True)
    x=p.parse_args()
    M=g.load(x.base)
    scanned=[inventory(x.base,g.BASE),inventory(x.stock,STOCK)]
    # Only geometry known to be nominal synthetic is stored under original BrickLink name.
    # Official alias 50951 and its dependencies are separately recovered without overriding the native fork.
    names=("50951.dat","t01o0556.dat","4-4ring7.dat")
    provenance=[]
    for n in names:
        b=git(x.stock,'show',f'{STOCK}:{OEM_50951_LOCATION}{n}')
        M.files.setdefault(n,b.decode().splitlines())
        provenance.append((OEM_50951_LOCATION+n,sha(b)))
    T=M.mesh('50945_nominal.dat')*.4; N=M.mesh('50951.dat')*.4
    R=M.mesh('42610.dat')*.4; B=M.mesh('32123a.dat')*.4
    C=M.mesh('54725.dat')*.4; E=M.mesh('41677.dat')*.4
    at=[0.,.2,.6,1.,2.,2.95,3.4,3.6,3.9,4.1]
    profiles={n:{str(i):radial(M,n,i) for i in at}
              for n in ('42610.dat','50951.dat','50945_nominal.dat','32123a.dat')}
    tyre_inner, count=bore_min(T,0.,5.)
    native_inner, count2=bore_min(N,0.,5.)
    b=radius_range(B,2)
    # Independently phased half-bush stays inside the real tire's closest point because its maximum
    # true vertex radius bounds every convex triangle of the part and the tire's minimum bore is uniform.
    assert tyre_inner-b['maximum_vertex_radius_mm']>.9 and native_inner-b['maximum_vertex_radius_mm']>.9
    assert radius_range(R,2)['axial_width_mm']==8. and radius_range(E,1)['axial_width_mm']==4.
    wheel=[(i,P)for i,P in enumerate(M.state_parts({'R':(0.,0.)}),1) if P.arm=='R' and P.head]
    A={i:(P.name,M.world(P),np.zeros(3))for i,P in wheel}
    keep=(144,145,153,154)
    K={i:A[i] for i in keep}
    assert len(A)==73 and tuple(A[i][0] for i in keep)==('42610.dat','50945_nominal.dat')*2
    rims=g.full_box(K,0.); orig=g.full_box(A,0.)
    assert all(y['all_parameter_domain_and_full_signed_quarter_half_union_clear'] for y in rims.values())
    assert not orig['-1:hard']['all_parameter_domain_and_full_signed_quarter_half_union_clear']
    assert sum(P.name=='39790.dat' for P in M.retained_base())==4
    Y=max(abs(A[137][1][...,1]).max(),abs(A[146][1][...,1]).max())
    s,c=math.sin(math.radians(g.TOL[2])),math.cos(math.radians(g.TOL[2]))
    wall=(g.SEAM-g.TOL[1]-s*Y)/c
    assert abs(wall-6.75178)<.001
    # Two meridian source sections explicitly demonstrate a tire-free shallow pilot in the old rim.
    pilot={str(w):dict(rim_solid_positive_R_interval_mm=profiles['42610.dat'][str(w)],native_tire_radial_intersections=profiles['50951.dat'][str(w)],nominal_tire_radial_intersections=profiles['50945_nominal.dat'][str(w)]) for w in (3.4,3.6,3.9)}
    assert all(len(k['rim_solid_positive_R_interval_mm'])==2 and not k['native_tire_radial_intersections'] and not k['nominal_tire_radial_intersections'] for k in pilot.values())
    out=dict(status='HOLD BEFORE ASSEMBLY: no qualified same-stock narrow 50945 rim; candidate 32123a lacks radial seat',
      repository_geometry_inventory_not_current_LEGO_catalog_or_stock_at_hand=scanned,
      excluded_4185b_not_used_for_geometry_or_motion=True,
      native_reference_42610=radius_range(R,2),
      native_reference_drive_internal_54725_nxt_not_standalone_rim=radius_range(C,0),
      untouched_50945_nominal_rigid_reference_dimensions=radius_range(T,2), native_50951_alias_bricklink_50945_model_dimensions=radius_range(N,2),
      supplied_catalog_alias_source_sha256=provenance,
      source_native_model_sections=[part_in_source(M,n)for n in ('42610.dat','50945_nominal.dat','32123a.dat','41677.dat','54725.dat')],
      radial_rays_same_angle_at_native_W_stations_mm=profiles,
      direct_narrow_stock_substitute={'part':'32123a.dat',
          'reference_as_existing_59895_alternative_not_a_50945_assembly':True,
          'native_width_and_radius':b, 'same_axis_nominal_tire_minimum_inner_radius_mm':tyre_inner,
          'official_model_tire_minimum_inner_radius_mm':native_inner,
          'native_or_nominal_z0_triangles_cut':[count2,count],
          'minimum_nominal_mid_belt_radial_gap_mm':tyre_inner-b['maximum_vertex_radius_mm'],
          'minimum_official_model_mid_belt_radial_gap_mm':native_inner-b['maximum_vertex_radius_mm'],
          'candidate_seat_and_wider_radial_capture_flange_absent':True,
          'does_not_center_or_carry_same_tread_load_at_same_closed_pose':True},
      non_inset_4mm_ear_only_width_bound={'screen_half_mm':wall,'original_nose_Yabs_source_vertices_mm':Y,
          'each_true_41677_ear_thickness_mm':4.,'rim_requires_width_at_or_below_mm':2*wall-8.,
          'original_rim_plus_two_ears_mm':16.0, 'not_a_necessity_for_radial_split_arrangement':True},
      separate_force_path_study={'possible_only_as_next_architecture_hypothesis':True,
          'retain_original_tire_rim_center_axis_material_without_using_old_through_axle_as_hard_dna':True,
          'current_spigot_is_thin_and_has_no_witnessed_capture_component':True,
          'true_tire_free_native_end_pilot_meridians':pilot,
          'separate_radial_support_from_two_real_axial_limits_at_remote_root':True},
      original_native_world_rim_axis_centres_mm={str(i):(P.pos*.4).tolist() for i,P in wheel if i in (144,153)},
      ideal_56_tolerance_box_not_physical=g.TOL,
      original_full_73_piece_neighbor_clearance_control=orig,
      unchanged_four_wheel_and_tire_components_only_full_signed_neighbor_quarter_and_half_sweeps=rims,
      no_cad_moving_assembly_candidate_after_radial_fit_rejection=True,
      unchanged_original_39790_qty=4,new_39790_qty=0)
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':
    main()
