# One O.E.M. short horizontal stop nose, separate attempted root: HOLD

One new single-sided narrow stop, not the sum of the previous two independent face windows. The aim was to intercept the stock 32054 while the side of the existing ±9° clock piece moves outward toward 8.25°, holding the old short keeper at 10° and leaving both original fixed assemblies and the keeper's own release sequence unchanged.

## Exact OEM geometry and two distinct first failures

- Proposed base root was the real old U±16/W24 V-facing hole of the original low 32278 at V128. Two stock 32525 ties and 6558 roots were intended to transfer the side reaction through a vertical 3706 and original spacer stack, then through a 6536's perpendicular U-facing round eye. That eye is U±32, Vd+64, W16; the removable original 32002 points inward, ends at |U|=24 and is meant to carry side pressure to the separate base. The bore mates of only new parts and their intended original host were excluded from incidental raw mesh overlap; no neighbouring old parts masked or removed.
- **Independent prop failed before A moves.** W24's real hole is not an empty installation corridor: at both heights the new lower bridges and root pins cross the old side 32316 towers, and the old lower 15100 roots also appear as unwanted crossing pairs. A nominal hole coordinate is no waiver for the actual shank. Friction, root deformation, changing the old bolts, or removing the old tower cannot be counted as a force path.
- **Even the isolated nose fails independently.** Its stock inner tip already intersects the true 32054 with A at 9° in the complete preserved pose. Low right witness **[24.00000, 84.40000, 14.11294] mm** (native 32002 triangle against native 32054 triangle). High adds twelve down V, same signed result. A nose already occupying that volume cannot be used to arrest a later angle nor can its previously intended release begin at that pose; no attempted physical withdrawal.

## Single-face metrology (not a fitted plane)

For the narrow actual region of interest Vd+63.6..64.4 and W15.6..16.4, clip original 32054 mesh triangles and compare the outward U extent between 9° and 8.25°. The signed magnitudes are **25.12647355→25.23949421 mm**, giving only **0.11302066 mm** ideal endpoint interval for this outward plane at either height/side. A nominal line through the nose axis gives a similar 0.11837732 mm; the finite patch is used. Neither passes the requested single-surface 0.2-mm screen. It is not a bound on every possible short contact topology, not an actual clearance, and not added to either result from a different face.

Static/angle gates failed, so no later assembly or disassembly sequence is reported. No deleted old objects, no original keeper changes, no electrical or hardware activity and no publication.

## Replay

Python 3/NumPy. Immediate sibling frozen `qc-four-arm-11478-park-opposed-short-faces` is provenance only; that rejected pair is not assembled here. All meshes come from the same pinned assets. No new mesh archive.

```bash
set -o pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
sha256sum -c SHA256SUMS
python -B audit.py | cmp - report.json
```
