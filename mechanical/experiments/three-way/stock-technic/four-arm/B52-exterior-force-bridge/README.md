# Exterior B52 two-port return: local mounting geometry only

**HOLD.** This is a new exterior interface, not another attempt to retain the original transverse B shaft. All old fixed parts and the existing B0 shoes stay in the model. Native X/Y/Z coordinates are in mm, with +Y down. No hand access, physical snap force, load, frame deflection, production fit or power-on acceptance is claimed.

| Gate | Native CAD evidence |
|---|---|
| Two genuine shallow ports | The old B52 `32278` bores at X−32, Z−160 and −128 span Y28–36. A true Y-directed 32062 can finish flush at Y28 in each, against the old `B50 64179` face (1.270912 mm² true projected planar contact per gauge). Nose +/− identification is by world coordinate, not a viewed handedness. A further 0.05 mm inward causes true native interference with B50 in either bore in both B-open and B-closed cases. The four center-ray crossings are Y27.6/26.4 and 21.6/20.4, from B50's orthogonal interior section; this is not a usable third through-bearing. |
| One useful local mounting fragment | Stock 32524 at (−32,40,−144) lines up both original holes, is supported by a +Y normal from the old B52 face at Y36 (124.00995 mm² nominal coplanar polygon overlap on the two parts, not an effective pressure measurement), and can approach and retreat in the 24 mm Y interval with no swept rigid interference; only intended nominal terminal contact is allowed. Two unheaded 3705 gauge keys each withdraw out toward +Y in 97 samples; neither has a positive keep. The three snap-pin checks are single-clock native shape witnesses only. Nominal lip interference is not a model of elastic insertion or failure. |
| Actual path to the old working wall | The same 32524 reindexed one Z pitch forward, to (−32,40,−136), still aligns both roots and reaches the Z−112 wall row. It hits the original B40 `40490` at the first positive sampled 0.50 mm of the −Y installation movement (0.25 mm last clear sample), at (−28.4,59.5456,−112.2736). In the terminal pose it still intersects B40 and original `B42 2780`. Merely seeking a different entry direction cannot clear its invalid final pose. The local acceptable body ends at Z−116.4, separated from B40 by at least 0.8 mm. X-directed probes of the existing Y32/40/48/56 holes at Z−112 hit B41/B42/B43/B1, respectively, not new anchoring holes. |
| Both old signs, not new signs | At B=0 both existing 32523 shoes have true coplanar faces against B100 at X−36, about 11.51195 mm² each; their opposite Y bands give opposite moments about the B Z-axis. At −0.1° only the −Y shoe shows strict impact; at +0.1° only the +Y shoe does. This holds in both original jaw endpoints. The local trial bridge does not touch either old shoe or the working return wall, so neither reaction is available through the new bridge. |
| Old-arm sweeps vs. the *local* bridge | The analytic bounding tubes for the original arm bodies include the rotary angle sweep and the continuously parameterized jaw; servo links are handled by the existing planar source motion. These lower bounds isolate the local carrier and same-bore gauges only, not any hypothetical link to the B0 shoes. The old tray is high. |

A nominal compression pad at Y36 is not an anti-lift attachment. Consider the candidate's two root axes as point reactions on a line parallel to Z. Their 32 mm separation gives no moment about that same line. To turn the positive compression sheet into a viable bidirectional return, there must be a real, independently held −Y reaction at the attachment, or a third captured off-axis station. If all tensile reaction is on X−32 and pressure acts no farther than 3.6 mm from that line, the ideal pure moment requires at least `|Mz| / 3.6` total Y-direction tension (N when Mz is N·mm). This is a necessary ideal force couple, not a part or service rating.

**Narrow result:** preserve the usable B52 aperture and local bracket facts, but reject the direct one-piece bridge and do not mark B working restraint or safe disassembly as verified. The prior transverse shaft is not modified or re-evaluated. The actual earlier shaft Z envelope [−92.8,−69] is disjoint from both new bridge placements and the bore gauges.

## Reproduce

The optional argument is the path to a frozen repository root containing the files hashed in `SOURCE-SHA256SUMS`; if run in place it defaults to this checkout. The audit only reads and writes its JSON to stdout.

```sh
python -B audit.py /path/to/frozen-quadcuber > /tmp/b52-shape.json
cmp result.json /tmp/b52-shape.json
```

The source uses NumPy and the existing repository's native mesh crossing routine. Strict native crossings and area projections do not validate physical ease of seating, removal, stress or wear.
