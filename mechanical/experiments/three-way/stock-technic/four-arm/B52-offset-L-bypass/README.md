# One exterior B52 offset thin-L bypass: veto

**HOLD.** The old B52 short-carrier geometry remains useful, but this single stock add-on does not assemble or carry either sign of B0 work torque. Existing frame, diagonal brace, shoe placements, and high tray are unchanged. CAD only; no physical pin snap, fit, stiffness, wear, disassembly force or powered movement validated.

## Exact assembly trial

- Keep the isolated 32524 carrier at native `(−32,40,−144)` on the shallow B52 axes Z−160 and −128. Put one 4 mm thick stock 32056 on its outward Y side at `(−32,46,−120)`, with local +X and +Z pointing toward native −X and −Z. The branch offsets its true side aperture to X−48, Z−120; the two Y-facing key axes on the short carrier row are at Z−128 and −136. The opening sign is the original B jaw coordinate, not arm roll.
- The unheaded 3705 and 32062 gauges fit the intended bores *nominally* without strict mesh crossing at the final coordinates. Their fit is not load support, positive axial retention, or a proof that the short carrier itself is attached. The hypothetical coplanar Y44 sheet overlap is 46.412735 mm². It cannot function because another old solid occupies the final shape.
- In B closed, halfway and open states (other heads all open +50°), the candidate hits the retained **B85 32524 diagonal**, at e.g. `(−36.674,44.1931,−121.3777)`. Because the seated pose is infeasible, a different way of entering is insufficient. As supplementary location evidence, all six axis-aligned straight approaches at fixed orientation see an actual old obstruction. First strict sample after 0.25 mm stepping, measured from 32 mm outside:

| Start side relative to final pose | First travel, mm | First hit |
|---|---:|---|
| −X | 16.50 | B85 |
| +X | 16.50 | B85 |
| −Y | 4.25 | B50, B55 and B56 |
| +Y | 27.00 | B85 |
| −Z | 25.25 | B85 |
| +Z | 1.00 | B40 |

## Why lifting the plate is not a fix

On the *real* shared vertical line at X−43.937, Z−116.447, the thin plate is solid between local Y−2 and +2; B85 has solid Y47.84670–49.16475. These open material intervals necessarily overlap for any plate-center Y in **(45.84670, 51.16475)**. This is a continuous true-volume counterexample on at least that line, not inferred from the six sweep samples. Y51.15 has a true crossing and Y51.20 is the first clear pose in the separately examined local 0.05 mm boundary samples; neither establishes the global minimum clearance nor manufacturing tolerance. At Y51.20 the plate is 5.20 mm clear of the short carrier's required Y44 pressure face. This raised test is floating by design and is not an alternative submission.

Both genuine original B0 stop reactions remain in the model: a −0.1° disturbance contacts only the old negative-Y shoe, a +0.1° disturbance only the old positive-Y shoe. This plate cannot carry either. Its front edge stops at Z−116.4, 40.8 mm short of the old shoe envelope even before vertical and interface constraints. The original work return frame's nearest geometric Y gap is 16 mm at the rejected Y46 trial. Two bare parallel keys and one compression face are not a captured outboard reaction station. The next frame-level design would need a genuine captured off-axis support or hard opposed Y reaction beyond the diagonal, and an independently connected return to the two old shoe paths. Do not add a float spacer, remove B85, or promote the root fragment into an installed lock.

## Reproduce

From this directory, run with NumPy and the same repository sources listed in `SOURCE-SHA256SUMS`:

```sh
python -B audit.py /path/to/frozen-quadcuber > /tmp/b52-offset-l.json
cmp result.json /tmp/b52-offset-l.json
```

The frozen plate and braces are actual LDraw meshes; model scope and each limiting old part are listed in `result.json`.
