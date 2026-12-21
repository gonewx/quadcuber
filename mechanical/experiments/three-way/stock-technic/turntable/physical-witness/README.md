# Single-arm turntable: offline bench evidence witness (HOLD)

This is an inspector of an independently recorded, calibrated bench trace, not a PLC/sensor driver and not a solver demo. It emits **no commands**, no GPIO or PWM, and hard-codes physicalAcceptance false even after successful trace validation. Synthetic tests exercise rejection; they are not bench logs or proof of robot safety. An offline validated trace is not cryptographic provenance; the person running the bench must check the real acquisition channels and identify the independent scanner. In particular, copied motor PWM, commanded coordinates, duplicated flags and a video render are not valid contact observations.

Inputs expected:
- A measured calibration and distinct real left grip, right grip, cup-seat, cup-angle and independent scanner channel identifiers. The current stock prototypes do not supply or prove those sensors. Measured allowed angle, settling sample count and max timestamp gap are to be signed by the bench operator; the example test constants are not project/LEGO tolerances.
- Monotone cycle ID/epoch/frames; a fresh independent legal 54-facelet scan before and after every checked layer. The contact flags must come from the respective actual readbacks, not a shared servo value. Existing synthetic planner events are not reclassified even if their nominal final angle is correct.
- For this dry bring-up evidence focus: a cube supported in the verified cup, both jaws independently observed open, a new verified bilateral close and settle, correct signed full travel whilst closed and seated, then both stable with the cube supported before verified release. No test of unsupported flipping or failed retention is authorized by this tool. Fault is latched as an observer result, never issues a safety command. If the true state becomes unknown, do not blindly release/retry: verify support, home locally under a safe physical process, and rescan.
- The actual observed 54-facelet delta must match the legal intended move through the existing independently implemented sticker transition, so a short motor motion, stalled cube and nominal game animation cannot commit. A solve is only an observed legal final state, and this inspector still does not sign off the robot.

Reproduce with a clean dd9887f89cb694b91a218a5c93368be3f4a5aa34 checkout supplying the established cube3.js through QC_FROZEN:
  node --test test-physical-witness.cjs

No source edits to older mechanisms; this experiment narrows what still must be measured for a physical demonstration, while leaving the existing offline viewer and synthetic solver unaffected.

## V2 pressure and time provenance
This is an alternate stricter revision of the same inspector, not a separate solve system. Each input channel must include its own measured acquisition timestamp, within a calibrated skew window and not older than the beginning of this physical cycle, and must not wind backwards. Newly labeled frames are not a substitute for current samples. Independent readbacks for each active contact require their own signed physical force window; a commanded closed flag with too little/too much force or an apparently open flag still carrying force is an immediate rejection. No OEM force values were assumed: every supplied number in the tests is synthetic, and a pure servo position channel does not meet this requirement. Scanner capture IDs may not be replayed from prior cycles even if someone rewrites timestamps. Test coverage is 25 observer cases; zero are physical device tests. Never attach this inspector to outputs or use it to issue commands.

## Rigid transfer witness
The same directory contains a distinct observer for the existing turntable's original +90° world X (flip) and world Y (cup) rigid transfer shapes. It sees real, independent before/after center-face orientation against a proper rigid rotation and requires the *intrinsic* 54 facelets to stay unchanged. The X transfer requires two fresh independently observed holds before the cup unloads, continued bilateral readback, and a verified stable passive seat before releasing. Y requires the cup seat and physically open jaws throughout. Failed or missing evidence returns unknown / no commits, no motor control or fallback arming. Its input booleans need a real labelled bench acquisition and separately measured contact-force calibration; the observer itself does not certify either. This complements, but does not replace, the signed per-jaw pressure windows on actual layer movement.

Run both isolated checks with:
  node --test test-{physical-witness,whole-transfer}.cjs
34 fixture tests are synthetic, not physical measurements or proof that the cube was caught.

## 夹层与失持离线检查（HOLD）

[复算脚本](qc-contact-pose-frozen-replay.cjs)只覆盖转台固定 D 轴的一次 `D` 或 `D′` 循环。在仓库根目录运行：

```sh
node mechanical/experiments/three-way/stock-technic/turntable/physical-witness/qc-contact-pose-frozen-replay.cjs
```

需要 Node.js 20+、Git，以及本地历史提交 `5a8ff1d9105ad455d52b531b47dac928615194ac`。若历史在另一份本地仓库，可将其路径作为最后一个参数；脚本不会联网补取。

预期 49 项通过（25 项原有合成用例、24 项新增，含 D／D′ 两方向）。明确跨层、中途失去支承或姿态超限会失败；缺少可信采集、错版或无法判清接触位置时保持 HOLD。时间采样不能证明帧间的连续状态；当前没有实机采集接入。合成结果仅为 QA，不发设备命令，不提交贴纸，不批准带载运行，也不覆盖 D2、换抓或完整解方。
