#!/usr/bin/env python3
"""Read-only independent custody requirements against the original 600 measured CAD positions."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('original_pose_witness',type=Path);a=p.parse_args();raw=a.original_pose_witness.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='b58d51664dca62f8fd66da62cd029b493b629ebf3dabd9c9b17d35f689f2f093'
j=json.loads(raw);assert j['source_stock_count']==600
poses=j['pose_proofs'];far=poses['[landing_hold_closed]'];op=poses['[landing_same_joint_released]'];pre=poses['[landing_approach]'];home=poses['[home_D_prehold]']
assert pre['vertical_gap_to_cup_floor_mm']>1.78 and far['vertical_gap_to_cup_floor_mm']==0
assert len(far['true_world_D_band_overlaps_not_sweep'])==2 and not home['true_world_D_band_overlaps_not_sweep']
assert len(op['all_net_moving_piece_cube_overlaps'])==0
contact={}
for k,v in home['nominal_pad_report'].items():
  m,M=v['effective_band']['machine_yz_range_mm'];z=(m[1],M[1]);s=v['side'];assert z[0]*z[1]>0
  assert set(v['effective_static_world_layers'])=={'M','U'}
  contact[k]={'Ymm':[m[0],M[0]],'Zmm':z,'nominalRadialXNormalSign':-s,
   'yawMomentSignPerInwardNormal':-s*(1 if z[0]>0 else -1),
   'leverArmLowerBoundMm':min(abs(q) for q in z),'reportedRawMeshCompressionIsNotPreloadMm':v['native_plane_intrusion_mm']}
pairs={}
for ts in (-1,1):
  row={k:v for k,v in contact.items() if v['yawMomentSignPerInwardNormal']==ts}
  assert {v['nominalRadialXNormalSign'] for v in row.values()}=={-1,1}
  pairs[str(ts)]={'pair':list(row),'forEqualNominalForceEachTangentLeverageNmPerNewton':sum(v['leverArmLowerBoundMm'] for v in row.values())/1000.}
print(json.dumps({'status':'HOLD_CUSTODY_NOT_ESTABLISHED_BY_LOWER_GEAR_OR_SOFTWARE','native600InputSHA256':j['source_mpd_sha256'],
 'threeDifferentMechanicalGates':{'beforeTrueSeatingGapMm':pre['vertical_gap_to_cup_floor_mm'],
  'atLandingNominalContactTargetsD':sorted(far['true_world_D_band_overlaps_not_sweep']),
  'atReleasedLandingNoAUpperContact':not op['all_net_moving_piece_cube_overlaps'],
  'atHomeDPrepContactBandsNotIndependentActualRetention':contact},
 'frictionlessNormalOnlyAnalysis':{'opposedYawSignsConditional':pairs,'upperTyreSheetCanOnlySupplyInwardRadialXWhenActuallyInContact':True,
  'unrestrainedTranslationsAlongZandYForThisSubset':True,'physicalDUpperReactionAndMotorOffCustodyStillRequireSameVersionEvidence':True},
 'handoffOrder':['Prove actual load is seated at cup corners and an independent passive catch is present before removing the current holder.','Prove lower layer path can take either drive sign and no X/Z walk, without using gear motor torque as a substitute for cup support.','Prove both actual upper layers held by two independent signed contact/reaction paths to static frame; lower seam remains clear.','D only after those facts; allow whole yaw only after independent receiving path already supports and upper release actually verified.','On lost power or any loss of evidence, no sheet submission. Preserve actual support without relying on brake current, do not assume correct cube state or rephase'],
 'observationOnly':'World-referenced cup, at least two lower markers, independent middle/upper side markers. Positive and negative half-turn require intermediate signed evidence; identical end states and motor angles alone are inadequate.'},indent=2))
