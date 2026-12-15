"""Stock cams and close-of-slot counterexamples for precharge isolation; no actuation."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import math,json
import numpy as np
from scipy.spatial import ConvexHull
import reserve as S
import front_lock as G
H=Path(__file__).resolve().parent
A,L,Q=S.A,S.L,S.Q
for src in (H/'ldraw').glob('*.zip'):
    with ZipFile(src) as z:
        for n in z.namelist():
            k=n.split('/',1)[1]
            if k not in A.C.files or k==src.stem+'.dat':A.C.files[k]=z.read(n).decode('utf-8-sig').splitlines()
def cam(n):
    t=A.C.mesh(n+'.dat').reshape(-1,3)[:,:2]*.4
    # Genuine cross axle center native (0,-10,0) LDU; cam axle along Z.
    p=t-[0,-4];h=ConvexHull(p);p=p[h.vertices]
    travel=np.max(np.linalg.norm(p,axis=1))+max(h.equations[:,2])
    ts={}
    for tag,x0,x1 in [('charge16_24',16,24),('remaining_24_32',24,32),
                       ("same_shaft_extra_window",32,32)]:
        # Actual free outboard phases explicitly compared below.
        if tag=='same_shaft_extra_window':
            a,b=map(math.radians,(G.O.END,G.O.FRONT))
        else:a,b=(L.angle(x1,24),L.angle(x0,24))
        for q in (0,90,180,270):
            w=np.linspace(a,b,1001)+q*math.pi/180
            y=np.max(np.column_stack([np.cos(w),np.sin(w)])@p.T,axis=1)
            ts[tag+'-index'+str(q)]={'span_mm':float(y.max()-y.min()),'physical_angle_window_deg':math.degrees(b-a)}
    assert max(y['span_mm'] for y in ts.values())<=float(travel)+.00001
    return dict(part=n,full_exact_flat_follower_lift_mm=float(travel),real_sectors=ts)
def direct_slot():
    # R24 source keeps moving in +z after delivering the last positive spring stroke.
    # Slot already bears on its +z end, so no lost motion is available in that direction.
    block=A.C.mesh('41665.dat')*.4
    ax=A.C.mesh('32062.dat')*.4
    r=[]
    for a in (24.,24.05,24.1,24.15,24.20,24.25,25.,28.,31.9,32.):
        for phase in (0.,45.,90.):
            mesh=ax@A.M.rot_x(phase).T+[0.,0.,8.+a-24.]
            p=S.F.mesh_cross(block,mesh)
            r.append(dict(source_a_mm=a,index_deg=phase,slot_pin_center_Z_mm=8+a-24,
              original_stock_hard_point_mm=None if p is None else p[0].round(7).tolist()))
    return r
def plunger():
    aperture=.10310633179079431
    # r=P-T is residual free shortfall at release; sign E lies in [-E,+E].
    rr=[]
    for e in (0.,.025,.05,.10,.20):
        r=[e,aperture-e] if e<aperture/2 else None
        rr.append(dict(total_signed_error_mm=e,compatible_release_residual_halfopen_interval_mm=r))
    return dict(note='preserve existing rigid front stop. A plain protruding stop plunger P releases after T travel; P-T>0 trips before end, P-T<0 cannot trip. Preload does not change logic.',
       no_early_or_missed_against_real_minimum_mm=aperture,strictly_allowed_error_below_mm=aperture/2,
       posed_rows=rr,force_only_staging_does_not_prove_contact=True)
def run():
    d=dict(status='HOLD: no cam can certify actual fixed physical stop or replace an unmounted spring keeper',
      cam_sources={p.name:sha256(p.read_bytes()).hexdigest() for p in (H/'ldraw').glob('*.zip')},
      cams=[cam(n) for n in ('6575a','6575b')],
      direct_closed_slot=direct_slot(),contact_plunger=plunger(),
      load_budget=dict(spring_eye_mm=[52,60],original_natural_eye_mm=64,compression_mm=[12,4],
          minimum_loaded_output_force=None,stored_energy_if_linear_symbolic='64*k N mm, k measured N/mm; not an OEM stiffness/force',
          max_available_after_enclosure_front_mm=0.,no_additional_drive=True,
          minimum_12mm_keeper_gearing_over_auxiliary_0p419_before_work=12./.41897813619080804,
          minimum_20mm_keeper_gearing_over_auxiliary_0p419_before_work=20./.41897813619080804))
    (H/'mechanical-limits.json').write_text(json.dumps(d,indent=2)+'\n')
    for y in d['cams']:
        print(y['part'], y['full_exact_flat_follower_lift_mm'], {k:round(v['span_mm'],6) for k,v in y['real_sectors'].items()})
    print([q for q in d['direct_closed_slot'] if q['source_a_mm'] in (24.,24.15,24.25)],flush=True)
if __name__=='__main__':run()
