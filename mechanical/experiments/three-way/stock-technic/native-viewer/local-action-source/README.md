# QuadCuber 本地机构取证 · 3 个入口的源码重建

建议入仓位置仅一个：mechanical/experiments/three-way/stock-technic/native-viewer/local-action-source/。仅放本目录，不放生成页面、第三方网格、源输入压缩包或本地路径。page-markup.template 和 table-markup.template 是不能独立运行的构建模板；replay.py 在临时工作区还原源码原名。拟议目录不包含浏览器/设备，也不推动远端发布。

| 独立入口 | 本地生成页面 SHA-256 | 能复验 | 不证明 |
|---|---|---|---|
| R8 R翼3706馈入 | 6d490f755cf7be1dec955e4c4ea57729facc6d84dd7b45190f0b0c3168448342 | 原单R闭位逐字相同，145原生样点复跑；六帧仅3706移动，其余454件固定；0 mm未装Y58 | 四翼装入、正保持、夹具或带方 |
| 单掌开顶轴盒 | 403627b18f28c704812f6586f5fc6d9ec3674fa328f49a68e29121a288a0196e | 原审计和原3根逐字相同；14真站录入，0 mm盒销未装，独立+8缺销不当后续 | 安装四销、U层、生产运行 |
| 外置50单无肩轴 | 542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c | 三普通退出位和撞销独立红图保留；单根+Y五红站，49件固定；明确退出才回已审同版 | 此包从已签数值输入回放，不自带原225样点审计的旧加载链；不证明实物止退或生产行程 |

## 最小输入：自行提供已授权副本

- --repo-dd9887：gonewx/quadcuber 固定 dd9887f89cb694b91a218a5c93368be3f4a5aa34，含 mechanical/inputs/baseline-machine-899.mpd（5cca7bad…）与 web/native-presentation.json / candidate-colors.ldr / vendor/THREE-LICENSE（每个均由脚本验完整SHA）。运行时沿用 Three.js MIT notice。
- --stock-four-arm：cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676 的 mechanical/experiments/three-way/stock-technic/four-arm。锁定 donor 8184d9f06438a79e61b1a0ea0e2d4e50962d1ad6 的 Git blob e8c045908b44e3ed7369b3601cfe5e7fb39ec13e。不要用旧R6替R8。
- --r8-source：原冻结 R8 模块目录，提供 twin_8184_r8_install_route.py（ef3b96d0…）、相邻 stock loaders、oem 原件目录、原 evidence/。原 R8 冻结源 SHA256SUMS 文件为 673eacbd92fc430159dd71a32b60f182a877b495ffa805c297b1a791418c4094；请独立校验后使用，不能用只同名的模块填充。
- --repo-c5835d：gonewx/quadcuber 固定 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f。当时的 meshes.js 会验 SHA；它作为用户已有输入，不在本包。
- --palm-zip：原 OPEN-ROOF-CASSETTE-EVIDENCE.zip，SHA 4c600a80f4f2c3c9eea226fda45c7c0d0208daacd3eb01a61313382ff8c9e8a9。--palm-licensed-mpd：原三姿带署名 LDraw 闭包 cassette-three-local-poses-embedded.mpd，SHA dfea42024a68e581d37a1453dad5d63936d3f7d3f9ccac6f7d5daad054cb1119。未附这两件原输入。只有获得该已授权且匹配的输入才可重放；不拿其他网格替代。
- source/table-data 与 source/shaft 的 JSON 是无网格的冻结库存、原生取证数值和身份，不含轴轮廓三角面。回放能本地生成相同的 MPD 摆位引用和浏览器候选；原转台网格碰撞完整重算仍取原审计器及合法本地几何，不跟此包分发。

## 操作

    python -B replay.py --check-source
    python -B replay.py --repo-dd9887 CHECKED_BASE --stock-four-arm CHECKED_STOCK_FOUR_ARM       --r8-source CHECKED_R8_SOURCE --repo-c5835d CHECKED_PALM_BASE       --palm-zip TRUSTED_PALM_ZIP --palm-licensed-mpd TRUSTED_PALM_STOCK_MPD       --output NEW_LOCAL_OUTPUT --assetless-references

已用 Python 3.12 / NumPy / SciPy / Node.js 24 复测。不访问网络。三个生成 HTML 严格 SHA 校验通过后才复制到指定新空目录；生成的日志只验证真实内联 JS、原 Three CPU 网格、DOM边界插桩。未执行真实浏览器/WebGL验收，也不启动机构。--assetless-references 另生成 R8 六姿和外置轴五姿的无网格 type1 引用，不生成第三方资产替代品。

## 资产分发边界

见 LICENSE-PROVENANCE.md。保留旧头，不替换冻件、不改许可、不接入 88738 raw 或几何、不接近似 Geekservo。该源码入口不包含可恢复的零件几何，不授予外部发布生成 HTML 的权限。
