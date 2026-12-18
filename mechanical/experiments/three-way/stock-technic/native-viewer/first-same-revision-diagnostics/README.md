# 单掌与转台：最早可复核的两个同版静态引用（HOLD）

只新增两份**可以进入独立只读诊断**的坐标候选。生成 .ldr 只含原厂 Type 1 引用、原生 ID 与数字位姿，不含三角、WebGL 网格、视频或新 HTML。不要接上现有单掌齿面页、239 升销页或五页浏览器验收。两候选的 motionKey 都是 null；若以后加入查看器，只能按同版静态键选择和转相机，不能对帧排序产生动作。

| 候选 | 真正可显示的范围 | 不能补的证据 |
| --- | --- | --- |
| 固定 U 单掌 q48，原腕足红态 | 原 198 源根只截取五件原腕足、柱、横梁、上/下原销。原报告的五对严交保留：两销各打原脚和原柱，脚又打原梁。24316 试验轴和新 L 止挡不画，四柱只在源证据中保留，没删任何机械源件。 | 不是“新下足修好”。不能把旧数字干涉直接归到用户硬件，也不能把最新 X40／39790 重构、48 mm 齿面试片或新端挡放进旧 q48 画面。 |
| 独立低杯 74，B0／空／六短套停位 | 原独立 51 竖直降 16，固定 21、随杯 47 在 B0 冻结，另六个 32123a 停位中心 Y−38 mm。原 51 源 MPD 的 51 行逐一核对，74 件原厂三角用 refs 往返核对，实际最高舍入误差在报告。 | 无方且无原厂输出，不能推出真实停稳、坐到底、A 同步、套防拔、上两层接管或 D。另有同数字 74 的旧低桥装配不是此 74；87 HOME 销、压杆、88 外视尺与临时对齐鞋各自独立，不移入。 |

**不放进诊断的动作**：单掌移交需补双杯实体接重/原柱卸载；原脚红态本身没有新固定根。转台虽有同一 74 六套名义 +4 的样点，但未证实座、B 真零速/抱定、撤销许可及正止退，本叶不导成从空杯到升套的交互动作。原始五页与其真实浏览器/实机标准均未改，本叶未运行浏览器。

## 精确源与许可

- 单掌：本机 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f 工作树，保留前置真 stock-cache SHA 26016ee6…（原已有可重建流程），仓内 palm-64781-slide-sweep/extract.cjs 和 palm-fixed-u-foot-conflict/report.json。缓存原转换每轴圆整至 0.001 mm，refs 对原始几何的最大顶点残差 0.000644 mm，在逐轴圆整的几何界内；不是夹具公差。五个报告穿入点与独立原几何重放均复核。
- 转台：本机独立 51 的获准原始包（bowl94-subassembly.mpd、verify_bowl94.py、dock_geometry_v2.py，精确 SHA 在脚本），dd9887f89cb694b91a218a5c93368be3f4a5aa34 和 b02261da3c4a692feac8583e2d0aa5838958e2e1 的冻结 correction；当前实验树的 independent-51-raised-deck-retains-collars、independent-57-four-way-D-guide、independent-68-D-two-stage-limits、independent-68-D-keyed-Z-sleeves 四份 witness。已在实际本地冻结源双复算；原独立 51 的三份精确输入已存在同仓 [carrier51-and-94-rejection.zip](../../turntable/independent-dock/carrier51-and-94-rejection.zip)。可把脚本校验的三份文件解到一个新的本地临时目录，供下方 --dock 使用；无需下载或发布原件。单独浅克隆仍缺前述冻结 worktree 与单掌本地缓存。不使用同件数近似替代。
- 两帧只输出 Type 1 与坐标。若用户在自己已许可的 LDraw 渲染器打开，须使用对应原厂库；任意不同版本零件只作阅读，不能代替本报告的精确几何。附 native CPU/几何，不当成 WebGL、拖动或硬件结果。

## 复算用法

使用本机已有 Python 3/NumPy/SciPy、Node、Git。以下 stdout 为审计数据，目标 .ldr 必须不存在；所有路径按已获准本机输入自行指定。

    v=mechanical/experiments/three-way/stock-technic/native-viewer/first-same-revision-diagnostics
    stock=mechanical/experiments/three-way/stock-technic
    python3 -B "$v/export-native-refs.py" palm --stock /exact/c5835d       --extractor "$stock/in-hand/palm-64781-slide-sweep/extract.cjs"       --witness "$stock/in-hand/palm-fixed-u-foot-conflict/report.json"       --output "$HOME/palm-q48-fixed-u-wrist-base-REJECT.ldr"
    python3 -B "$v/export-native-refs.py" table --base /exact/dd9887 --dock /local/authorized/independent-dock       --correction /exact/b02261/turntable/correction       --prior57 "$stock/turntable/independent-51-raised-deck-retains-collars/witness.json"       --prior68 "$stock/turntable/independent-57-four-way-D-guide/witness.json"       --xsleeves "$stock/turntable/independent-68-D-two-stage-limits/witness.json"       --witness "$stock/turntable/independent-68-D-keyed-Z-sleeves/witness.json"       --output "$HOME/independent-74-b0-six-parked-empty-HOLD.ldr"

期望：单掌 5 条 Type 1、哈希 9ceb8e5e…；转台 74 条 Type 1、哈希 7f01bbb1…；不允许附加 type 3/4 网格。详见两报告的完整 SHA。脚本对错误报告、其它变体和现有输出直接拒绝，不改变任何源或之前的生成物。实机仍按原验收层级，不拿这两帧换通行。
