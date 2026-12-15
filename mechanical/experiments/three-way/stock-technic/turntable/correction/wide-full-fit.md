# 448 件 8.8 mm 转台整机 CAD 备选

[可旋转 LDraw 整机](wide-full-fit/turntable-wide-option.mpd) · [BOM](wide-full-fit/turntable-wide-option-bom.csv) · [改件整机干涉](wide-full-fit/turntable-wide-option-fit.json) · [五段部件对机架](wide-full-fit/turntable-integrated-dynamics.json) · [原杯六段](wide-full-fit/dual-apq-machine-envelope.json)

与 434 件基准分开保存。24 项新增/改位 CAD 件与保留零件形成 10,422 个待核对配对；592 个选定位形、100 个窄相对，无非配合严格交线。明确排除已另行核对的两侧夹头牵引销配合与原厂齿面。对固定架/两座 EV3 的五段活动扫描，以及对原杯和转台 EV3 的六段连续几何检查均未检出非配合交线；检查范围内最紧为夹方翻转，保守间隔 0.623204 mm。

这是刚性 CAD，不是连续整机物理证据。夹座回主架的受力闭环、Geekservo 实物固定、两侧防向内浮动预压、机械驻留和接方反馈，以及带载三驱动均未验；不得上电或把数字求解算作实机成功。原厂双摇臂不依赖齿相，是另一路候选。

复算：`QC_FROZEN=/path/to/quadcuber-dd9887f OPENBLAS_NUM_THREADS=1 python -B build_wide_rack_full_fit.py --extended`。整机 MPD SHA-256：`11c83e9177f069e96dc3956f9ee847e5731ebb972aee514bebb203d19745ddf1`。
