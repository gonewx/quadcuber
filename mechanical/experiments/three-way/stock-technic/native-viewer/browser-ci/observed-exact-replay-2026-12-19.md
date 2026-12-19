# Exact three-viewer replay — 2026-12-19

Local reproducibility only. No browser gestures or pixels were observed; no published assets, powered movement, hardware acceptance, or solve is evidenced here.

## Pinned source and build

An authorized read-only remote fetch supplied the exact Git objects `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f` (historical base), `dd9887f89cb694b91a218a5c93368be3f4a5aa34`, and `cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676`. No branch was checked out or modified by the fetch. The raw Palm archive recovered from this repository has SHA-256 `4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9`.

The unmodified `../preflight/prepare_pinned_inputs.py` reconstructed and hash-checked 54 part meshes without fetching assets (meshes.js SHA-256 `26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063`) and the 128 attributed MPD blocks (SHA-256 `dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119`). The unmodified `../local-action-source/replay.py` checked 34 source/metadata entries, ran the inline JavaScript with DOM/WebGL boundary instrumentation, and reconstructed all three exact artifacts:

| Candidate (HOLD) | SHA-256 |
|---|---|
| R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html | `6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342` |
| PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html | `403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e` |
| QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html | `542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c` |

## Separate browser gate

`real-browser-smoke.py` independently re-verified the three input hashes and returned exit 3, `BLOCKED_NOT_A_PASS`. The installed Chromium wrapper's standard version probe exited 127 because its backing executable is missing. No real browser window executed. No WebGL pixels, actual mouse drag, scrolling, simulated touch, or browser pose switching were accepted. Do not substitute the JavaScript instrumentation or an older browser run for this gate. To remove the block, run the unmodified gate on an authorized runner with a real working Chromium executable, sandbox, WebGL2, and Playwright. Generated source/HTML and private runner paths are not part of this record.
