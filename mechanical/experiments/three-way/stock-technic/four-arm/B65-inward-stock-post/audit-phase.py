"""Independent signed tooth ratio of the original F drive; no installed phase claim."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import json,math,sys
import numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[5]
used={f'mechanical/parts/{x}.dat'for x in ('23948','60483','60483s01','6538s01')}
used|={'mechanical/candidate.py','mechanical/inputs/baseline_model.py','mechanical/inputs/baseline-machine-899.mpd',
       'mechanical/inputs/assembly132.json','mechanical/inputs/assembly-integrated-R1.json',
       'mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'}
assert {p.relative_to(root).as_posix() for p in (root/'mechanical/parts').glob('*.dat')}=={x for x in used if x.startswith('mechanical/parts/')}
checked=set()
for row in (here/'SOURCE-SHA256SUMS').read_text().splitlines():
    h,rel=row.split('  ',1)
    if rel in used:
        assert sha256((root/rel).read_bytes()).hexdigest()==h,rel
        checked.add(rel)
assert checked==used
path=root/'mechanical/candidate.py'
sc=importlib.util.spec_from_file_location('frozen_phase_baseline',path)
C=importlib.util.module_from_spec(sc);sc.loader.exec_module(C)
M=C.m
source=root/'mechanical/experiments/three-way/stock-technic/turntable/correction/native_check.py'
kern={};exec(compile(source.read_text(),source.name,'exec'),kern)
strict=kern['crossing']
arms=C.state_parts(dict(B=(M.OPEN_S,0),F=(M.OPEN_S,0),R=(M.OPEN_S,65),L=(M.OPEN_S,65)),True)
f=[p for p in arms if p.arm=='F']; large=f[114]; small=f[27]
assert large.name=='18938.dat' and small.name=='3648b.dat'
def ref(filename,ending):
 return [line.split() for line in C.files[filename] if line.strip().startswith('1 ') and line.lower().endswith(ending)]
big_tooth_blocks=ref('18938.dat','18938s02.dat')
small_tooth_calls=ref('s/3648s01.dat','tooth24.dat')
assert len(big_tooth_blocks)==12 and '5 Teeth' in C.files['s/18938s02.dat'][0]
assert len(small_tooth_calls)==24
block_angs=[math.degrees(math.atan2(float(v[7]),float(v[5])))%360. for v in big_tooth_blocks]
small_angs=[math.degrees(math.atan2(float(v[3]),float(v[2])))%360. for v in small_tooth_calls]
assert np.allclose(sorted(block_angs),np.arange(0,360,30),atol=.0005)
assert np.allclose(sorted(small_angs),np.arange(0,360,15),atol=.002)
nL,nS=5*len(big_tooth_blocks),len(small_tooth_calls)
axis=M.ARM_ROT['F'][:,0]
aL,aS=large.rot[:,1],small.rot[:,2]
assert abs(axis@aL)==1 and abs(axis@aS)==1
CL=large.pos*.4; CS=small.pos*.4
delta=CS-CL
assert abs(axis@delta)<1e-7 and abs(float(np.linalg.norm(delta))-40)<1e-7
rows=[]
for fdeg in range(65,-1,-5):
 dL=fdeg-65
 dS=-nL/nS*dL
 assert nL*dL+nS*dS==0
 rows.append(dict(F_nominal_deg=fdeg,large_delta_from_F65_deg=dL,
      small_required_delta_same_signed_axis_deg=dS,
      small_tooth_relative_modulo_15_deg=dS%15,
      counterfactual_old_model_keeps_small_angle_deg=0))
G0=C.world(small);F0=C.world(large)
raw=strict(F0,G0)
assert raw is not None
print(json.dumps(dict(status='KINEMATIC CONSTRAINT ONLY: absolute tooth phase and installed fit HOLD',
 source='same frozen original F arm at full-open; no loaded grasp, movement or machine instrumentation',
 same_signed_world_axis=axis.astype(int).tolist(),native_axes_LDraw=dict(ring=aL.astype(int).tolist(),pinion=aS.astype(int).tolist()),
 centres_mm=dict(turntable=CL.tolist(),pinion=CS.tolist(),projected_distance=float(np.linalg.norm(delta))),
 counts=dict(turntable=nL,turntable_repeated_five_tooth_subparts=len(big_tooth_blocks),pinion=nS),
 signed_relation='60*(F-65) + 24*(pinion-pinion_at_F65) = 0 when external teeth engaged without slip; candidate offset still unknown, tooth contact phase modulo 15 degrees',
 tooth_spacing_deg=dict(ring=360/nL,pinion=360/nS,quarter_cross_axis_shift_preserves_tooth_phase=True),
 digital_trace=rows,
 old_frozen_small_gear_raw_only=dict(F_angle_deg=0.,strict_intersection_xyz_mm=raw,
   interpretation='nominal model does not propagate drive angle. This sole fixed-tooth point is incompatible as CAD, not an installed gear collision or a calibrated phi. Set no index from this.'),
 missing=['installed absolute engaged phase and both signed backlash at the original 40 mm mount',
          'positive bidirectional load path and full applicable external-flank and own supports certification'],
 servo_or_motor_commands=0),indent=2,allow_nan=False))
