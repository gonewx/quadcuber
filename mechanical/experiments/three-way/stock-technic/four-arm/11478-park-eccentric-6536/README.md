# Real 6536 offset body with an independent W-axis pusher

**HOLD.** One new stock construction at the already verified Vd+48 service corridor: native **6536** transverse body and separate **43093** along the established W-axis seat. Original short 43857 keeper, native opposing keys 24316, relaxed roof, other wings and both shoes at W8 unchanged. No lower-rail or otherwise different build combined; no new native asset, machine movement, load or friction assumption.

## Stop only on one usable angular sign

The 6536 true axle hole is along W at U=±24,V=d+48,W16. Its native round eye is 8 mm eccentric and perpendicular to W. The 43093 axle end projects W12..19.8 and is separate from the body. The nominal 87° clock on both mirrored sides is a *held CAD pose*, not a true stationary torsional reaction mount. Seek two physical faces in the prior keeper window 6.25..14.75°, not a position report. Check ordinary 45° indexed poses and 0.25° clock samples 84..90° for this **one** body. At ±87° the short keeper sits nominally clear at 10° and first reaches true 6536 mesh at 12.25° in the closing sign, but not from 10° down to 6.25° on opening. With the offset body held and the pin entirely absent, opening first runs into that body at **4.25°**, outside the useful parking window. Other indexed geometries either clash already or have no effective hold; no original structure or the forbidden weak friction is made into a stop.

## Geometrically ordered release witnesses (not a captured mechanism)

Both sides and h0/d20 plus h13.25/d32 reproduce the same first sampled outcomes, using exact mesh and fixed original force-path identities.

1. Hold the 6536 body independently while drawing just the 43093 along −W: 32 mm, **161 poses** with no unexpected crossing. No such attach/hold fixture exists in the model; the extraction of the pin alone does not release the keeper (4.25° witness above).
2. The remaining adapter body cannot go directly along −W: at 10° the first **−0.2 mm** pose touches/crosses the old fixed tower. Moving it alone +W gets a bounded interval at the retained 10° park angle. At **+7.8** its subsequent path first intersects the opening keeper at **−6.5°**. At **+8.0/+8.2/+8.4** the full 10°→−90° opening presents no unexpected crossing in 401 poses each; +8.2 has just **0.20 mm** nominal axial projected separation. At **+8.6 mm** the adapter already interferes with the original W32 key tower/root pin before the keeper moves. This is a discrete test, not a tolerance or interference-free continuum certificate.
3. From the separately held **+W8.2**, with the short keeper now at −90°, moving only the adapter **+V (down) 32 mm** gives a further 65 clean sampled poses; −V first collides at 0.5 mm and either U movement at 1.0 mm. The clean route is only a same-scene, zero-load, fixture-held CAD segment. The 43093 no longer even overlaps the body on +W8.2 (nominal W19.8 vs W20.2). A true retained guide, controlled directional transition, deliberate reverse assembly, anti-opening face and capacity would be needed before claiming a maintenance path or safe angular lock.

The useful new fact is the narrow **W first, then down** passage. It does not solve first-wall interference in straight W, the opening-sign angle requirement, or physical attraction/hold. The existing short keeper remains unchanged.

## Replay

Python 3/NumPy. The immediate sibling sealed `qc-four-arm-11478-park-direct-lock` supplies the matching earlier branch and the same frozen relaxed-roof/original subassembly chain. No new downloaded mesh. Run:

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
