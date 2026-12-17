# 原厂三案预览 · 本地离线构建输入门

**HOLD。** 这只核同版取证预览的离线输入，不是新的整机、WebGL 验收、实物放行或再分发许可。源胶囊和本前置脚本均为候审；到 `7529f2838619e0c7df78b5420e632decf3ae2c97` 为止，Git 树尚未包括清洁胶囊或本脚本。不要把它们塞进彼此的清单，或提交派生网格、HTML、重复原 ZIP、私有路径。

## 已有 Git 输入

`M=mechanical/experiments/three-way`，`S=$M/stock-technic`。以下记录为 Git blob（不是文件 SHA-256）：

| 用途、固定来源版本 | 已在仓路径 | Git blob |
|---|---|---|
| 旧基础 dd9887f | `mechanical/inputs/baseline-machine-899.mpd` | `9ea870fb6f97c9602452e3d921e5938b91e83e79` |
| loader、调色、Three MIT 文件，dd9887f | `web/native-presentation.json` / `web/candidate-colors.ldr` / `web/vendor/THREE-LICENSE` | `9ec0a92e8c4c2cb4ba015833b5bf118ddffd7a79` / `fcbb3f76fc6bad407433cb8184504699c58cd082` / `d33709fbf00f10b928bae20baf72a5c6da92d03a` |
| R8 donor（cdd8e07 的 `$S/four-arm`） | `axial/narrow-root/housing-129/twin-axial-port-3L-experiment/twin-axial-seated-1.mpd` | `e8c045908b44e3ed7369b3601cfe5e7fb39ec13e` |
| R8 程序、OEM 及证据（c5835d、7529f28 同 60 blob） | `$S/four-arm/wing-r8/SHA256SUMS`，与原冻结清单字节相同 | `8a72c744fefe91c7e2d63868fa9a3a8deff3ef6f` |
| 缓存生成器（固定 c5835d） | `$M/viewer/build-assets.cjs` | `351af7df7c27af06ec033c680dcedb0df4720aae` |
| 四个额外缓存 MPD（以下顺序固定，c5835d 与 7529f28 相同） | `$S/turntable/correction/turntable-stock-integrated-study.mpd` | `b800c45540e25257d5dc086b141fd641782f1223` |
| 同上 2 | `$S/in-hand/five-x-direct-v4.mpd` | `84d5c6e8adfd7b5254ab1134f38c131948231d58` |
| 同上 3 | `$S/in-hand/five-x-heel-short-inspection.mpd` | `267fe22d1d71821c6368d9362e437e1c29636605` |
| 同上 4 | `$S/in-hand/five-x-level-shoe-stock-band-x96-inspection.mpd` | `9c739d792bd23e0ca9aee7040322015886e0251c` |
| 只用于单掌递归闭包，追加在四个之后 | `$S/in-hand/five-x-level-shoe-stock-outboard-inspection.mpd` | `9fb47b734f9983b63b918b5607d9f7694c0cd6f9` |
| 单掌原证据 ZIP（7529f28，不在 c5835d） | `$S/round-2026-12-16/OPEN-ROOF-CASSETTE-EVIDENCE.zip` | `0fa488b1adaef66605a0056adb7aa911851c6b32` |

ZIP 内容经托管的 **7529f28 固定路径**独立读取，84,390 字节，SHA-256 `4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9`，与条件性实跑的本地副本相同。原 ZIP 内 `roof-cassette/cassette-three-local-poses.mpd` SHA-256 `d733513d043fa84b3b9ca9e1cca2c3738a32149a9fe1e20848e5b969fdc99c66`，是三根摆位引用，不是带网格的同一文件。

## 两个缺省生成物

缓存命令取自 ZIP 原 `roof-cassette/replay-cassette.sh`，以四路径（见上表）拼成 `QC_EXTRA_MPD`，严格保留 CLI 名义序列：

```text
32269.dat 3706.dat 6536.dat 15100.dat 6558.dat 42610.dat 32140.dat 87083.dat
```

- 干净 c5835d 漏掉原参数只生成 45 个网格，SHA-256 `3bdf6d43d8266221fa042e55821fca6779eef0f09685a4fe7600b1e1eb1290e0`；正确参数生成 **54 个**，加载器报告 **0 个外网请求**，`meshes.js` SHA-256 `26016ee6541b2e7ed62f226ec908edad540a0892180cf35397300b8ef26ea063`。不是从旧工作树复制缓存。
- 单掌闭包按原已冻算法取首定义，DFS 追加 **128 个带原署名/许可的原生段**，保留原 ZIP 三根字节作前缀；`cassette-three-local-poses-embedded.mpd` SHA-256 `dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119`，与被冻结输入逐字节一致。闭包严格同版，不引入替代几何，不改变机械结果。

## 前置调用与下游边界

```sh
python -B prepare_pinned_inputs.py --repo /path/to/project-git --output /existing/parent/new-inputs
```

该模式要求本地已经有 c5835d、7529f28 及其输入 Git 对象，不触发 fetch。若 7529f28 对象不可用，`--palm-zip /path/to/exact-existing-copy` 只允许同 Git blob 和 SHA 的已授权本地副本。正向重放以**真实 c5835d Git archive＋验证同 blob 的 ZIP 副本**通过；本机两份 Git 均无 7529f28 对象，默认无副本命令的成功仍待有完整对象的执行环境，不能从托管元数据代替。已有输出/错误 ZIP 均拒，不创建或覆盖用户文件。

输出 `new-inputs/c5835d` 供原 `replay.py --repo-c5835d`，`new-inputs/OPEN-ROOF-CASSETTE-EVIDENCE.zip` 和 `new-inputs/cassette-three-local-poses-embedded.mpd` 分别供原 `--palm-zip` 与 `--palm-licensed-mpd`。同时沿用其 dd9887f、cdd8e07、原 R8 wing-r8 输入；不改原胶囊的34文件 manifest。单独核过 `replay.py --check-source` 共34件及转台零网格引用的四根 × 50，每根34固定、16只沿Y，无自动动作。此轮没有重复生成三个HTML；浏览器及物理继续 HOLD。运行验证用到本机已有 Git 2.56.1 / Python 3.12.16 / Node 24.24.0，不打包解释器。
