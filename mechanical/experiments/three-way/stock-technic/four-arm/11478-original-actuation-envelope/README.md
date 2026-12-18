# Original servo/rocker is not a directly compatible gross carrier

Same pinned native `dd9887f` original mechanical R posture and unchanged R fixed components. The new non-rolling pressure model is an actual OEM component set imported from the aft keeper, not a rebuilt CAD stand with a fictional rocker. It is transformed **counterfactually** rigid to the old hinge movement to test necessity, not installed/motor-operated.

- Matrix-verified original R output R156 world U71.750716→58.827645 mm is 12.923071 mm **toward cube**, not in the retreat direction. Its same drive shows original crank 149.26083°→38.98814° in source, not measured operating range. The mathematical dead-center 15.41948 mm is not spare permitted travel. With an ideal one-for-one direction change the normal-only gross 13.25 mm is short 0.326929 mm, and a one-for-one serial 8.75+10 mm route is short 5.826929 mm and must reverse the existing U direction for withdrawal. Kinematically different transmissions are not excluded.
- Old OEM jaw R122/R130 hinges do supply distal points moving 14.22473 mm normal, but the same leaf point gains 3.65781 mm U and rotates ±21.15831°. Thus old travel being longer or shorter does not prove either geometry or clamping ability of the new pressure fixture.
- Counterfactual same-rocker mounting first shows strict collision in the tested values at 45% original push, after 40% verification point: new 32523 V100/U88 against original fixed R3 64179 at [108.108247, 98.828428, −0.106128]. Full throw produces new 40490 vs old fixed 18939 and another 64179, so keeping the existing old fixed frame layout unchanged cannot use this exact same-arc rigid mounting. Different bridges/shafts not decided.
- Ten static sample angles for ideal own cube empty return did not give a true strict witness; negative conservative bound is uncertainty, not proof of cube impact or proof of clearance. The already observed old fixed housing collision rejects the route on its own. New straight primary V frame, independent local contact compensation/load and actuator are further stages.

Replay with same inputs as the other aft files, no changes to either repo and no device:
 
```bash
set -o pipefail
sha256sum -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -B audit.py \
  --base ../root-quadcuber-qa/frozen-dd9887 --stock ../five-cad-next/baseline-c5835d | cmp - report.json
```
