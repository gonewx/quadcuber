# 三张新原厂静态引用（HOLD）

每份只导独立 Type 1 引用，**不登记到 viewer、不加按钮、不把相邻图片接成动作**。可以按同版原厂库在本地用 LDraw 查看；这个目录不含网格、HTML、实际装机说明或生成的引用。色号16是数字中性标记。

| 单独静态片段 | 来源和边界 | 本地可导 |
| --- | --- | ---: |
| 四臂开放托床：仅 h0/d20，V64 的落座数字对照 | [开床审计](../../four-arm/11478-open-seat-keeper/)实际生成的 dock() 32件和 compact() 原8件托。双脚名义平面 46.888228 mm²／侧，不能证明承载。**不显示也不闭扣**，R5/四翼和其它固定件仍在源审计，不是装机时移除。不同高度的 h13.25 工位不导，更不能顺序切换。 | 40引用，递归66个有作者/许可的块 |
| 单臂＋转台：纯低61的右拆耳固定件 | [低61拆耳审计](../../turntable/independent-61-right-split-drive-seat/)的 fixedSeat 精确位置和四元数，与 split.py 实际用于核查的15件三角逐件匹配。**只显示固定拆耳**，不显示60483、真舵机、轴、整个低61、其它支架或备选干涉件。曾有局部摇摆几何，不等于实际曲柄、传动、停位或实机通过。 | 15引用，递归35块 |
| 真单手：活动笼 +Z2.125 mm 侧偏红态 | [活动笼审计](../../in-hand/palm-g2-candidate-moving-cage/)原代码最终取样：完整四柱束相对两圈笼的虚拟偏位。整对原轴的承脚接触都失去，两处 Z 间隙均为0.125 mm，一个柱束偏位并没有被硬挡或产生严格体交。**这是故障扫点，不是可到达、可操作或可重复的正常状态。** 不并入固定U、原腕足或G2支撑。 | 32引用，递归81块 |

四臂和拆耳逐件回读偏差只在浮点舍入（各小于3e−14 mm）。活动笼回读最大0.000762103 mm，是旧 c5835d 缓存每维0.001 mm圆整在刚性换算中的差，低于 0.00087 mm 缓存界；不能当作零件实际公差。活动笼重跑源见证并逐字核对，摇摆与承力没有增加验证。

## 同仓精确复算

使用 Python 3、NumPy、SciPy、Node，现有授权源码和本机原厂库。不 fetch，不读外网、不改旧页、不启动浏览器、不发设备指令。以下 SRC 指包括这些已入仓源的实验树 stock-technic 目录；故障场景夹具使用 40ab105 的数据、开放托床使用 7f099c2 的数据，拆耳使用截至 e75ae0c 的原数据。脚本内严格锁关键源。B65/Dock 所需原始依赖沿拆耳自身的 README；同仓 carrier51-and-94-rejection.zip 可在本地临时目录仅解出 bowl94-subassembly.mpd、verify_bowl94.py、dock_geometry_v2.py。缺准确原件或检查失败就停止，不找别的变体。

    v="$SRC/native-viewer/late-static-fragments"
    d=$(mktemp -d)
    export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
    export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
    (cd "$v" && sha256sum -c SHA256SUMS)
    python3 -B "$v/static-fragments.py" bed --sources "$SRC" --stock "$C5835D" \
      --base "$DD9887" --output "$d/open-bed.ldr"
    QC_FROZEN="$DD9887" python3 -B "$v/static-fragments.py" seat --sources "$SRC" --stock "$C5835D" \
      --dock "$DOCK51" --correction "$B02261_CORRECTION" \
      --sweep "$SRC/four-arm/B65-FB-custody-geometry/audit.py" --output "$d/split-seat.ldr"
    python3 -B "$v/static-fragments.py" cage --sources "$SRC" --stock "$C5835D" \
      --extractor "$SRC/in-hand/palm-64781-slide-sweep/extract.cjs" --output "$d/cage-red.ldr"
    (cd "$d" && sha256sum -c <<'EOF'
    968c5a84fb5233213d5cf96a72caf18ca26eda804627f69e1d66dd471e0bbb5e  open-bed.ldr
    625ded33a346e436dbe70040b053001ffe4e17721f2bfb8c83123d737757adba  split-seat.ldr
    c002c64d01973d0b5aa134ea3b74b6c91400749fbc41b87e849cde6bc351c20f  cage-red.ldr
    EOF
    )

C5835D 的原厂缓存用[既有仓内前置](../OPEN-PALM-FROM-GIT.md)核到 26016ee6…；其瘦缓存树若没有原基线 MPD、native_check.py 或四臂构建所需历史输入，按同一 c5835d 固定 Git 归档恢复它们，不能放宽校验。DD9887 要用准确的原四臂固定输入；B02261_CORRECTION 为同一原转台纠正源。输出位置必须全新；不要添加到现有页面或动作表。真实 WebGL、实机承载与全部转层都不在此证据范围。
