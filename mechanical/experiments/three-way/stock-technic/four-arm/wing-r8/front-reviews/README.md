# R8 原厂双轴前置与止退研究（并非 W24）

基准是已冻结的 R8 四翼，原供体固定于 8184d9f06438a79e61b1a0ea0e2d4e50962d1ad6 的真 3L 双轴和已验证 MPD blob e8c045908b44e3ed7369b3601cfe5e7fb39ec13e。新试验没有更改旧夹指、安装预压或馈入指令，不与另一支 R2 W24 混用。均为离线 CAD，没有任何实际夹持、拉拔、扭力、实搭或电机许可。

## 几何硬门、止退门分开

- **外展 41677 + 真6536/45590 否决。** 三个实际 s 站分别为0缩回、8中位、16伸出。裸41677的±180°、每5°采样为50/73、20/73、12/73未配合硬接触；装上真6536、45590和短轴后为73/73、60/73、12/73。全伸也遇41677/3708，不只是缩回问题。三点装入：s16所有独立喂入段无新硬碰；s8其中一侧45590及其横短轴各8/33阻挡；s0两侧6536各8/33阻挡，胶件及横短轴各33/33阻挡。固定 β53.657°从未在硬件锁住；名义约0.30mm几何压入只是比对（两片胶接触目标面相对边块，V约±21.08–23.81、W±4）。独立方体U/W±1mm及两轴±2°共16符号样，只有8组两垫均接触；极端离面1.362mm或压入2.309mm。不是夹紧力，禁止通过加大PWM遮住它。
- **30°内收41677否决。** 裸片各档0/73，接完整真夹接件为73/73、34/73、0/73，且真实十字键错相；三个独立横剖面均见 184 个双实体采样点（离两侧材料边界都超过0.020mm）分别出现在4519和24316。0/90°同截均无此错相。把两片直接转90°向心又会让两片占同一个中心孔；真片相交见证 (61.67732,−3.44092,−0.80000)。不可强插。此前3D奇偶辅助表在开放网格有伪点，剖面清单是键相判据。
- **正交向心错层真键仍HOLD。** 两片真41677沿U错4mm，截面按原十字孔相位，不能再复用30°假装配；三档片间严格相交为0。全伸最前硬轴到56mm方名义仅1.4mm。独立臂U±1mm、方U/W±1mm和两个方角±2°，每档32组；全伸有8组真正硬入，解析全角最坏−0.7337mm，s0/s8没有入。没有降低原胶件预压、没有靠弯折改装。连续全角外场：0–16mm真实轴位下681个轴向重合的件对均有严格正离隙，最小包络0.8000mm（41677对旧32524）。仅R8真低盘、旧套和静止的三个裸邻翼；同轴共同旋转配合须另审。不能用空域通过覆盖硬方失败。
- **后向止退有独立纯原厂候选：窄32123a＋真24316，方向仅−U。** 规则轴各向+U置0.8mm，模制前肩反向受力把原半套压向原32523，实共面17.04166mm²/侧，套到32523再有8.32736mm²/侧。三档每10°全角合计111样没有新增肩轴未配合碰。正向+U仍无独立硬挡；P原后键仅3mm名义浸入，+U滑1/2mm时余2/1mm。未实测肩、套、轴、塑胶退让或拉拔，不能称双向已锁。41677版也有向后肩17.13937mm²的接触见证，但它自身碰架，不作为夹头首选。

坐标U向魔方，V/W为截面，单位mm。CAD压入是数学几何相交，并非通过力控制。所有MPD为断电研究图；不得把“已装入某档”或几何无碰当作供电、自动动程或传扭许可。

## 复算与相对文件

已发布的 R8 原厂源位于当前目录的父目录；在独立检出复算时亦可放在相邻 R8-frozen 目录。库存件采用同一基准所含原装件和原生Part库；两个原生轴补包由父目录 oem/（或相邻 R8-frozen/oem）提供。给定 cdd8e07 的 mechanical/experiments/three-way/stock-technic/four-arm 和包含 mechanical/candidate.py 的原项目树，Python3 + NumPy/SciPy，命令无远程操作。建议限制OPENBLAS_NUM_THREADS=1。

    BASE=/path/to/quadcuber
    STOCK=$BASE/mechanical/experiments/three-way/stock-technic/four-arm
    export OPENBLAS_NUM_THREADS=1
    python -B -m unittest test_front -v
    python -B r8_front_three_stage_insert.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B r8_front_batched_sweeps.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B key_section_validate.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B r8_rear_bare_24316.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B r8_staggered_signed_sweep_fast.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B r8_staggered_cube_signed_and_angles.py --baseline "$BASE" --stock-sources "$STOCK"
    python -B r8_front_native_views.py --baseline "$BASE" --stock-sources "$STOCK"

父目录R8为四翼支架原始证据，本目录不修改、合并或推Git。
