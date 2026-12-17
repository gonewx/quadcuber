# B 工位输入，纯仓离线再生（仅源码）

固定输入提交 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f；需要 Node、Python、NumPy。执行：

    sh regenerate.sh /path/to/clean-qc-checkout /tmp/B-opposed-locators-proof.mpd

目的文件必须不存在、且在所读检出之外。过程不开浏览器、不联网、不建 viewer/meshes.js、不写或改仓。含一份五工位摆位的 JSON，仅实例、原厂件号及刚体矩阵，无网格。它是历史冻结工位的注册数据，不是假设新动作可闭环。所读原厂 LDraw 网格来自原仓内指定 MPD，保留原 LDraw 署名与 CC 许可于再生的本地模型内；当前源码包不发布任何 MPD 或几何库。

已用只包含提交中文件的干净 git archive 复算并逐字比较原历史模型：

- 原下架204模型 SHA256 db04cb3231dcb973518e680ac2c977b1d1d04f1980a1229280705add250b1da9。
- B模型 SHA256 c3d1361da182a6b67051773318b797b2f9d5db5cd9a172f07cb2ae53fdaa2d48，Git blob 87ffcf1c1a0a6b7ef563671d8d37059e10e8d9ed。
- 5 个216件无方工位；每站旧204件逐三角等于下架原件，另12件严格复核各工位注册。由此只证明依赖可复现，不证明承载、驱动、层转或安全。

最小输入是 c5835d5 的 mechanical/experiments/three-way/in-hand/model.js、generated/mechanical/models 目录，以及 stock-technic 的4个封闭参考MPD路径（由 build-original-lower-mpd.cjs 中 rootMpds 明列）。
