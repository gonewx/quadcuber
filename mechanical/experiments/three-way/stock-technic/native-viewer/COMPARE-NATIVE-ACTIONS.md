# 三案同版 3D 对照：本地打开、可走的步骤、必须停的位置

统一的是**打开与核对方法**，不是把三台机构合成一个可解方的网页。这里有三个可从仓库源码重建的离线局部检查页。**三案都还没有经验证的同版整机动作和复原；当前没有一案可由这些页面放行上机。**

仓里的 [旧综合离线页](README.md) 和[旧动作索引 9/18](ACTION-POSE-COVERAGE.md)仍是独立历史对照。本页不替换它们，也不从其可下载 HTML 借出新的轴盒、外置轴或红图。GitHub 文件预览不会执行本地 3D。

## 三页各能看什么

| 方案及原料身份 | 在对应本地页可以手动查看 | 后续停在 HOLD |
|---|---|---|
| **四臂：R8 右翼单根3706**。不是912件四翼总装。 | 从距座 **72 → 40 → 39.5 → 35.5 → 11.5 → 0 mm** 逐站查看原厂轴。每站455件，454原位；原源上独立复算145个数字样点，只显示6个。 | **0 mm 停；Y58 的32123a半套没有经证实的装入帧。** 独立456件落位图不是下一步。四翼接管、夹持/反扭、外层转动及整机复原都未证。见 [R8 冻结源及实体限制](../four-arm/wing-r8/README.md)。 |
| **单掌：23件盒模块**。35件显示是22件环境+13件移动轴盒，不是整机。 | **14个确切原生高度，从+72到0 mm**。另可独立看 +8 mm 缺四销脱出拒证及39件静态闭合参考；不属于正常第15/16步。 | **0 mm 停；仍缺四枚3673盒销的真实装入和保持。** [首枚／四销名义顺序](../in-hand/cassette-pin-sequence/README.md)是同版 CAD 数值，不能当装入帧。四柱还在承托工位；39件只给盒连接，不证明双侧接方、U层、翻方或解方。 |
| **单臂转台：Outboard50**。固定34件＋活动16件，不是600，也不混20/60、另一版90°台架。 | **0／+32／+34 mm** 三个同步纯Y名义位置。+32 是与理想方顶零余量，+34 是名义撤出，不是保持；+40.25 撞销单独打开，不是下一步。另有独立单3708沿+Y的五个红色检查点，其他49件不动。 | **+34 停；真实A耦合、两侧断能保持、防掉方和B/D扭矩许可都缺。** [另案失保持红图源码](browser-ci/outboard50-hold-loss/README.md)可精确重导 +31.75 引用根，但仓内缺完整原生审计 proof，默认页不包含该红图或它的动作。五站退轴不是失保持。 |

“逐站”是局部的**离散真CAD引用**。能切相机或查一张拒证，不等于能控制电机、装机、自主播放连续动作或验证真实接触力。无匹配时保持当前图，不猜另一案姿态、不倒放静态参考。

## 从已授权同仓源码打开

- **只先做单掌：**照[单掌14站本地重建指南](OPEN-PALM-FROM-GIT.md)。同仓原 ZIP 和固定 c5835d 素材要齐。冻结 c741 的准备脚本需要指南中的七项同仓源补齐；含修复的较新准备脚本可自己归档。实际复验用的是匹配原Git blob的 ZIP 本地副本配真实 c5835d Git 对象；缺对象别用同名文件顶替。
- **三页一起重建：**沿[源码重放入口](local-action-source/README.md)和[原仓输入说明](preflight/OFFLINE-INPUTS.md)，备好 dd9887 原底盘及渲染文件、cdd8e07 四臂 stock 树、原 wing-r8 冻结包、c5835d 的缓存及掌闭包。前置脚本使用同仓历史；完整历史的默认 ZIP 取法在当前执行环境未复跑。缺7529对象时，只可显式提供同仓已知 Git blob/SHA 的授权副本。不要到网外补件或换版本。

下面仍是已有构建入口的串接。变量都指自己已授权的本地固定输入和新输出目录，不是机名或新构建器：

    repo=$(git rev-parse --show-toplevel)
    view="$repo/mechanical/experiments/three-way/stock-technic/native-viewer"
    python -B "$view/local-action-source/replay.py" --check-source
    python -B "$view/preflight/prepare_pinned_inputs.py" --repo "$repo" --output "$PREPARED_NEW"
    python -B "$view/local-action-source/replay.py" \
      --repo-dd9887 "$DD9887_BASE" --stock-four-arm "$CDD8E07_FOUR_ARM" \
      --r8-source "$WING_R8_FROZEN" --repo-c5835d "$PREPARED_NEW/c5835d" \
      --palm-zip "$PREPARED_NEW/OPEN-ROOF-CASSETTE-EVIDENCE.zip" \
      --palm-licensed-mpd "$PREPARED_NEW/cassette-three-local-poses-embedded.mpd" \
      --output "$VIEWER_NEW"

已有原同仓 ZIP 时，可在前置命令加 --palm-zip 指向其本地副本。哈希不符、对象不足或已有输出目录即停。验SHA后才从**本机文件管理器双击 HTML**打开；无需服务端、公开上传、CORS修改或关闭浏览器安全功能。下表是精确文件身份，GitHub 中的旧可下载成品不是这三个文件。

| 文件名（新目录出三页） | 精确 SHA-256 |
|---|---|
| R8-R3706-ORIGINAL-FEED-LOCAL-HOLD.html | 6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342 |
| PALM-CASSETTE-14-SOURCE-STEPS-HOLD.html | 403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e |
| QuadCuber-outboard50-shaft-fault-5-LOCAL-HOLD.html | 542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c |

若只想核转台源码，[同仓专用复跑](browser-ci/outboard50-hold-loss/README.md)验证旧候选、引用根及拒绝缺proof的 opt-in，但其临时结果结束即删，不是另一个公开下载入口。[资产署名](local-action-source/LICENSE-PROVENANCE.md)仍适用；在本机生成不等于有权再分发。

## 浏览器验收与真动作是两关

1. **已经做的数字 QA：**精确文件 SHA、原件索引、同版姿态键和拒绝例，以实际 Three CPU/内联 JS 复核；部分鼠标／触摸输入使用模拟事件和渲染边界，不能证明真实浏览器里能看到、拖动或缩放。
2. **未验这三个确切文件的真实浏览器。** [浏览器草案](browser-ci/README.md) 里的7529环境说明属历史；测试入口是 [real-browser-smoke.py](browser-ci/real-browser-smoke.py)。已有已授权且带沙箱与WebGL2的真实 Chromium、精确候选齐备时，验证真像素、拖/缩后视角确有变化、证据根键不变；红图必须锁住，明确退出才返回同版。--preflight 只验条件；实际产出 PASS_REAL_CHROMIUM_WEBGL_AND_INPUT 才算通过。旧页 Chromium、触控模拟均不代替这三页，更不是设备真实验收。
3. **真动作还要另验：**同版真实零件和夹紧、轴向保持、止挡、承载/反扭的证据齐了，再验证每条机械动作的实际触发、故障停机和退回；仅能转相机或看局部样点，不算三案中任何一案已经解方。
