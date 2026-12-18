# Original B collar asymmetry: direction discriminator only

**HOLD.** To avoid another split-gap key experiment, this checks the original protruding 32054 in the jaw between its two fasteners and exactly one unmodified 40490 as a directional gauge. It retains the original high tray and native 979-part background. No equipment operation, slot alteration, physical retention or outside procurement.

## Separate the symmetric rear from the asymmetric front

- In native coordinates the old rear entry region `X−80…−20.01, Y±4.5, Z−99.6…−92.4 mm` sees the same B moving triangles at 0° and 180° in both jaw endpoints. The only moving candidates in it are B96/B97/B114 at 0° and B106/B105/B114 at 180°; their unordered triangles match to 0.000001 mm numerical resolution. Original material on the fixed side is unchanged. A profile wholly within this narrow region has no nominal geometric signal available to distinguish 0° from 180°; this is **not** a whole-head symmetry claim.
- The original positive-Y end of the jaw really is asymmetric. B141 (32054) reaches X+16 with a negative side limit of −8 at B0. At 180° the B150 counterpart reaches X−16, with a positive limit of +8. The shoulder's Y and Z move with jaw opening. This is a true existing material difference, not a new visual marker or the rear key's depth.

## Real stock 40490 gauge does not give a working lock

Put the 40490 in the model at `(−16,16,−40)`, vertical in Y, and test a straight X path from `(−64,16,−40)`. Its virtual terminal pose is free at B0 but collides with the existing B150 collar at 180° in both jaw endpoints. In the *B-only* model, each ±65° position blocks the geometric translation along this specified X line even though the terminal pose of the bar can be clear; do not infer that a different approach to the same endpoint is excluded.

**The valid case cannot be approached either.** With the full original background, true B0 on that same straight path hits an original left-arm body in both adjacent ±65° open parks. The JSON identifies the native part, strict continuous interval and witness point; no sample interpolation is used for that obstruction. No installed alternative guide, root or angular latch is present. The bar's Y16/24 row is 72 mm in Z away from the original B40 Y16/24 anchored row, and its B0 shape has no strict B contact at either ±0.1° test. A locally readable asymmetric collar is not a bidirectional rigid work lock.

## Old work shoes cannot supply missing zero permission

The previously modeled −X work shoes remain geometrically separate at the gauge's floating terminal pose. They have the same signed witness coordinates at −0.1°/+0.1° about B0 as at 179.9°/180.1° against B109. Thus those shoes could continue to be assessed as a separate reaction stage, but they cannot back up an orientation gate by telling B0 from 180°, nor make this gauge reachable or positively held.

The smallest next requirement is a mechanically accessible, asymmetric interface registered to the frame, away from the blank rear slab, or independent orientation readback plus genuine bilateral restraint. In either case actual physical passage and axial retention are distinct from whether the interface distinguishes orientations. This evidence is not an operating or modification instruction.

```sh
python -B audit.py /path/to/frozen-quadcuber > /tmp/b-asymmetric-collar.json
cmp result.json /tmp/b-asymmetric-collar.json
```

Uses only the SHA-locked native repository sources and the shared affine strict edge/face computation. It includes no external mesh.
