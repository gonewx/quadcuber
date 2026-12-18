# Low 61 M-side short diagonal bridge: fixed fit and actual output key negative control

Independent 14-piece original-stock bridge on the same opposed 61 and split-ear test stations. Uses original X32/X48 empty holes, two short rails, native terminal beams, and the real 24–32–40 diagonal between the two stock hole centers. The old input and the same two M-side spring-ear roots stay in place. This is not the separate wide-ring candidate.

- The sampled stationary bridge against the unchanged reference parts reports no unexpected strict crossings; the two 15100 against the old bridge are the named factory pin fit locations.
- Incorrect assembly sequence has a real blocker: when the diagonal is already in its seat, advancing the X48 long pin from the upper approach collides with that diagonal. Therefore the clearance of an eventual arrangement does not prove its assembly order. Right now the witness does not certify the full correct assembly or opposite service-under-load.
- The distal crank's three virtual center poses are deliberately sampled **with the stationary output key**. The true drive-key mesh crosses the crank at the 39.5 and 40.5 mm input geometry but not at the center point. That is a raw stock triangle crossing, not an assertion that the intended shaft ought to remain fixed at the wrong phase in actual use. A real moving key must share the proper crank phase and real capture; it was not assessed or installed. No full physical rotation, no measured support or torque, no inward X clamp endpoint or release.

Same verified native donors as [M cross root](../independent-61-M-stock-shock-cross-root/README.md). Its script is hash-pinned; existing stock geometry consumed in place. From this directory:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B bridge.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
