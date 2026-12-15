"""Datum-checked 8184d9f twin output vs real 48.8 base and legacy fork; no release.
python twin_stock_8184_install.py --baseline /path/to/frozen/Git --out witness.json
Git must contain 8184d9f plus the cdd8e07 stock source checkout. No network, writes
only --out. Python 3 + NumPy/SciPy. Does not require any unpublished scratch CAD.
"""
import argparse, hashlib, json, math, os, subprocess, sys
from itertools import product
from pathlib import Path
import numpy as np

COMMIT='8184d9f06438a79e61b1a0ea0e2d4e50962d1ad6'
STOCK='mechanical/experiments/three-way/stock-technic/four-arm'
PATH=STOCK+'/axial/narrow-root/housing-129/twin-axial-port-3L-experiment/twin-axial-seated-1.mpd'
Y180=np.diag([-1.,1.,-1.])

def source(repo,current):
    os.environ['QC_STOCK_BASE']=str(repo)
    sys.path[:0]=[str(current/x) for x in ('axial','checks','b4','nose16')]
    import coordinator_native_housing as H
    import two_oem_stop48 as F
    import two_short_locator as Hole
    import b51_head as Jaw
    return H,F,Hole,Jaw

def pose(raw,H):
    sections=[];name=None;ls=[]
    for line in raw.decode('utf-8-sig').splitlines():
        if line.startswith('0 FILE '):
            if name: sections.append((name,ls))
            name=line.removeprefix('0 FILE ').strip();ls=[]
        else:ls.append(line)
    if name:sections.append((name,ls))
    for k,ls in sections[1:]:
        H.N.C.files.setdefault(k,ls)
    out=[];name=''
    for line in sections[0][1]:
        if line.startswith('0 '):name=line[2:]
        elif line.startswith('1 '):
            a=line.split()
            out.append(dict(id=name,part=a[14],xyz_mm=(.4*np.asarray(a[2:5],float)).tolist(),rot=np.array(a[5:14],float).reshape(3,3).tolist()))
    if len(out)!=137:raise ValueError(f'137 expected, got {len(out)}')
    return out

def rot(ax,ay,az):
    x,y,z=np.deg2rad([ax,ay,az])
    a,b=np.cos(x),np.sin(x);r=np.array([[1,0,0],[0,a,-b],[0,b,a]])
    a,b=np.cos(y),np.sin(y);s=np.array([[a,0,b],[0,1,0],[-b,0,a]])
    a,b=np.cos(z),np.sin(z);t=np.array([[a,-b,0],[b,a,0],[0,0,1]])
    return t@s@r

def direct(C,H,x0,degrees):
    T=rot(degrees,0.,0.)@Y180
    # World x remains unchanged by clock rotation about roll axis.
    out=[]
    for p in C:
        xyz=T@np.array(p['xyz_mm'])+[x0,0.,0.]
        M=T@np.asarray(p['rot'])
        out.append((p['id'],p['part'],H.N.mesh(p)@T.T+[x0,0.,0.],xyz,M))
    return out

def hole_table(rows,Hole):
    # Dimension contract from 4F's four actually specified W-axis shafts.
    # This recovered script does not claim it rebuilt the entire old 4F CAD.
    out=[]
    for s,t,span in [('P',48.,(24.,56.)),('N',-56.,(-64.,-24.))]:
        for y in (-40.,-32.):
            matches=[]
            for id,n,_,o,r in rows:
                for u,d in Hole.holes(n):
                    c=r@u+o;a=r@d
                    if not np.allclose(c[:2],[88.,y],rtol=0.,atol=1.e-6) or abs(a[2])<.999999:continue
                    if span[0]+4.-1.e-6 <= c[2] <= span[1]-4.+1.e-6:
                        matches.append(dict(donor=id,stock_part=n,bore_centre=c.tolist(),axis=a.tolist()))
            out.append(dict(foot_side=s,round_axis_foot_line=[88.,y,t],shaft_stock_W_interval_mm=span,coaxial_full_depth_bore=matches))
    return out

def body_connection(rows,base,Hole):
    id,n,_,o,r=next(x for x in rows if x[0]=='dock-side-5L-riser-rear-P')
    bor=[]
    for u,d in Hole.holes(n):
        c=r@u+o;a=r@d
        if abs(a[1])>.9999: bor.append(dict(point_mm=c.tolist(),axis=a.tolist(),body=id,part=n))
    basebores=[]
    for p in base.frame_parts():
        for u,d in Hole.holes(p.name):
            v=p.rot@u+p.pos*.4;a=p.rot@d
            if np.allclose(v[[0,2]],[96.,-32.]) and v[1] in (112.,120.,128.) and abs(a[1])>.99999:
                basebores.append(dict(point_mm=v.tolist(),id=p.note,part=p.name))
    assert {i['point_mm'][1] for i in basebores}=={112.,120.,128.}
    return dict(clocked_lower_donor_Y_holes=bor,existing_base_Y_at_X96_Wminus32=basebores,
                status='No shaft/support in donor. First line exists geometrically only. A second independent load path requires an anchored mechanical bridge.')

def stress(a,b,H):
    expr=list(product(list(product((-1.,1.),repeat=3)),list(product((-2.,2.),repeat=3))))
    vals=[]
    w=np.array([104.,0.,0.])
    for xyz,r in [((0.,0.,0.),(0.,0.,0.))]+expr:
        id,n,t,*_=a
        d=(t-w)@rot(*r).T+w+xyz
        row=H.first([(id,n,d)],[b])
        vals.append(dict(translation_xyz_mm=xyz,euler_extrinsic_XYZ_deg=r,witness=row))
    return vals

def run(repo,current):
    H,F,Hole,Jaw=source(repo,current)
    data=(current/Path(PATH).relative_to(STOCK)).read_bytes()
    blob=hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    if blob!='e8c045908b44e3ed7369b3601cfe5e7fb39ec13e':raise ValueError(f'8184 frozen file changed: {blob}')
    rows=pose(data,H)
    use=direct(rows,H,104.,90.)
    fixture=[(id,n,t) for id,n,t,_ in F.fixture(48.8)]
    a=next(q for q in use if q[0]=='fixed-guide-0.0-1')
    b=next(q for q in fixture if q[0]=='R_wall55615')
    tests=stress(a,b,H)
    old=Jaw.parts('R',0.,0.)
    old_body=[(p['id'],p['part_id'],p['triangles_mm']) for p in old if p['group']=='stock-front']
    donor=[x[:3] for x in use]
    out=next(x for x in use if x[0]=='twin-output-32523')
    shifted=[(b[0],b[1],b[2]+[0.,0.,d]) for d in (0.,4.,8.)]
    # Support wall translated only as a counterfactual. Attachment is absent.
    probes=[dict(W_shift_mm=i,wall_mesh_collision=H.first(donor,[w]),wall_remount_exists=False) for i,w in zip((0.,4.,8.),shifted)]
    mounts=hole_table(use,Hole); zero=hole_table(direct(rows,H,96.,0.),Hole)
    need=[p['origin_mm'].tolist() for p in old if 'B51-short-backbone' in p['id']]
    return dict(status='NOT_AN_OPERABLE_MOUNT',source_MPD_sha256=hashlib.sha256(data).hexdigest(),source_commit=COMMIT,
                tested_machine_datum='stock 129 + twin 3L variant; 137 native CAD parts in seated MPD; X104 with 90deg fixed orientation. Not 11272, S1 short rails or W24.',
                old_wall_nominal=tests[0]['witness'],combined_offset_cases=tests,
                crossed_count=sum(x['witness'] is not None for x in tests),
                static_4F_existing_pin_station_contract_clocked_X104=mounts,
                same_4F_pin_contract_unclocked_X96=zero,
                wall_not_reattached_when_shifted=probes,
                exact_unloaded_second_mount_targets=body_connection(use,F.B,Hole),
                legacy_fork_not_attachable_as_is=dict(actual_legacy_W_pivots_world_mm=sorted(need),
                   outlet_centre_world_mm=out[3].tolist(),stock_32523_front_mm=float(out[2][...,0].min()),
                   reach_from_stock_hub_to_cube_face_mm=float(out[2][...,0].min()-28.),
                   old_fork_first_strict=H.first(donor,old_body)),
                tolerances='±1 mm in each X/Y/Z and ±2deg extrinsic X/Y/Z independently on module about input datum; signed corner samples plus nominal, not LEGO tolerances nor proof throughout box.',
                scope='Only published geometry and prior shaft station dimensions. Does not include lost unpublished 4F meshes or copy any result from a different support design. Re-clocking and wall translation without wall retention are not a combined fix.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,required=True,help='original project tree with candidate.py and git object')
    p.add_argument('--stock-sources',type=Path,help='cdd8e07 stock folder if different checkout')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    ans=run(args.baseline.resolve(),(args.stock_sources or args.baseline/STOCK).resolve())
    temp=args.out.with_suffix('.tmp');temp.write_text(json.dumps(ans,indent=2)+'\n');temp.replace(args.out)
    print('native strict wall collisions:',ans['crossed_count'],'/',len(ans['combined_offset_cases']),flush=True)
    print('clocked case genuine mount bores found:',sum(len(c['coaxial_full_depth_bore']) for c in ans['static_4F_existing_pin_station_contract_clocked_X104']),flush=True)
