# 单掌旧腕足与 X40 右枝：独立二维对照（HOLD）

图只画两个独立名义 CAD 调查的实际轴向包围盒和旧交点，同一世界坐标和刻度，**不是替换前后、装配步骤或完整 3D**。左图与右图没有共同动作键或可播放序列。生成的 SVG/JSON 只供本地检查，不进入仓库；不写旧查看页。

| 栏 | 实际来源 | 能看见什么；哪些不能推出 |
| --- | --- | --- |
| 旧 q48 腕足（红） | 原数字单掌 198 实例，四侧杯 q48；已签名的五件腕足诊断 | 三根 32278、两枚 2780。上/下销各和旧脚、旧柱严交，旧脚另与原横梁严交，共五个三角严交证据。只截取这五件，不能说原机拆件，不能把数字结果当用户实物。 |
| X40 右枝（蓝） | palm-fixed-u-x40-local-return 原核查；同一 c5835d 几何基准，独立布置 | 28 个本体/接合件和 8 个低位挡件。39790 的原生包围盒 X[−52,68] Y[−60,−52] Z[−44,44] mm。Q48 时新外销 D_outer6558_-1 与旧正 X 侧杯边 x-p-shell-rim0-h-1 的最小轴向包围盒分离是 **Y 0.40 mm**（两者 X/Z 仍重叠）；原 U 运动组对新低件的 **Y 12.0 mm** 是纵向范围分离，不替 U 供力或验证其它件。 |

原四柱帽在共同几何源中保留，Y−28 mm 只是绘图基准，没有卸载或接管结论。右枝 24 个名义装序样例的前提是原 U 检修组先 +Y8 mm，不是原机闭态的装配或运行许可。健康低挡只挡立脚外移；不锁上销，也没有独立锁住低挡自身。对侧、真正固定的共同回力架、介入的 EV3 安装、q48→0 杯路径、抗拔与承载均未闭合。既有图和 U 交接控制不更动。未进行实机或浏览器/WebGL 测试；没有魔方动画。

## 精确源和许可边界

- 试验源码取自 [f33d4ae…](https://github.com/gonewx/quadcuber/tree/f33d4ae843828331ca854ae96c9e0d5a9eb96144/mechanical/experiments/three-way/stock-technic)：native-viewer/first-same-revision-diagnostics/palm-q48-reference-audit.json，in-hand/palm-64781-slide-sweep/extract.cjs，以及 in-hand/palm-fixed-u-x40-local-return/{x40-direct.py,witness.txt}。四项字节 SHA 由 compare.py 强制，原 X40 过程的 stdout 必须和 witness.txt **逐字相同**，不会从报告数字凭空摆件。旧五对在同一实际 q48 缓存重新跑严交，并对照旧证据坐标。
- 历史原生资产来自 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f：899 MPD（SHA 5cca7bad…）、补充 43093 的 dual-APQ-opposed-12.mpd（23461658…）、原 native_check.py、in-hand/model.js、现有流程本机再生的 viewer/meshes.js（26016ee6…）。本包没有这些原件、缓存、Type 2–5 行、图片、网站或新 HTML；只将网格**在本机读取**求数值包围盒和严交点。
- 原 MPD 的 LDraw Part 标识与署名保持原状，不复制素材：39790/32316 Philippe Hurbain（CC BY 4.0），6558/6536 James Jessiman（CC BY 4.0），32523 Tim Gould（CC BY 4.0），2780 Guy Vivan、32278 Ishino Keiichiro（CC BY 2.0 与 CC BY 4.0），43093 Donald Sutter（CC BY 4.0）。图是二维测量数据，不用来显示原厂三维模型。

## 在同一个已授权 Git 工作树离线复算

需要 Git、Bash、Python 3/NumPy、Node；不下载、不 checkout、不安装东西，也不改仓库。使用 [现有仓内单掌指引](../OPEN-PALM-FROM-GIT.md) 的同仓前置（如本机缺历史 ZIP，可按其步骤指定已核固定 ZIP 副本），得到 inputs/c5835d 的精确缓存。准备脚本的瘦树不含下面三个历史文件，故补同一个原提交即可，不需要构建任何页面。若已有完全符合的 c5835d 本地只读工作树/缓存，可直接用它作 --baseline，跳过归档。

    set -euo pipefail
    export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
    repo=$(git rev-parse --show-toplevel)
    stock=mechanical/experiments/three-way/stock-technic
    view="$repo/$stock/native-viewer"
    work=$(mktemp -d)
    prep=(--repo "$repo" --output "$work/inputs")
    if [ -n "${QUADCUBER_PALM_SOURCE_ZIP:-}" ]; then
      prep+=(--palm-zip "$QUADCUBER_PALM_SOURCE_ZIP")
    fi
    python3 -B "$view/preflight/prepare_pinned_inputs.py" "${prep[@]}"
    base="$work/inputs/c5835d"
    git --no-replace-objects -C "$repo" archive c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f -- \
      mechanical/inputs/baseline-machine-899.mpd \
      "$stock/turntable/correction/dual-APQ-opposed-12.mpd" \
      "$stock/turntable/correction/native_check.py" | tar -xf - -C "$base"
    cmpdir="$view/palm-q48-x40-coordinate-compare"
    (cd "$cmpdir" && sha256sum -c SHA256SUMS)
    python3 -B "$cmpdir/compare.py" --experiment "$repo" --baseline "$base" --output "$work/comparison"
    python3 -B "$cmpdir/test-coordinate-compare.py" "$repo" "$base" "$work/comparison"
    printf '%s\n' "$work/comparison/palm-q48-x40-coordinate-compare.svg"

需用还原有相应历史对象的工作树，浅克隆不能替代。--experiment 在复验用组合树中仅需上述四个原始已追踪证据文件。输出目录必须不存在；错误输入不留输出。对照图片是静态本地文件，与网页拖动和真实 WebGL 验收无关。审完可自行清理临时目录。
