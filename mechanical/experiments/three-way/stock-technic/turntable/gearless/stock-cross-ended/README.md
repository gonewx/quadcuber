# 原厂校正版494支线 · 取代/禁止使用旧490

**动态结论更正：原 `coupled.py` 五阶段扫描结论暂撤。** 对比旧机架实体时，原始 LDraw 网格少了基准所需的 Y/Z 轴变换。改正并逐点校验以前，原本‘0 新严格交线’的五阶段结果不能用于选型或放行。该错误不影响各自独立的静态原生零件/签向检查、MPD 实体几何和离线能打开的结论，也不影响使用独立脚本的宽齿条 551/572/600 方案。

旧490使用了项目明确禁用的全圆孔薄梁32017，不得作为原厂方案或 viewer 输入。不是文件重命名：将四处真实定位尺改为 **11478（两端十字）**；原圆销不再硬塞该孔，改用真正32062十字轴，外接原厂32123a，实际薄梁端孔对轴键合。定位尺仍只是无载位置尺；实物壳尺寸、轴伸出量、轴向止退和耳座尚未验证。未声称11478有四片现存。用户与仓库约束禁止任何全圆孔薄梁，不允许补购绕过。

离线MPD资产读取也另外修复：原始单件DAT保留真正数字ID、原作者/许可，在MPD写入时按其实际资源路径显式添加0 FILE，规范Type-1依赖分隔；不是把禁件假改成另一ID。三份均494顶层件，265定义、所有内引用可达，精确含5713/15462/18654/11478，32017为零。详情见可复算的离线证据输出。侧壁支架另需真安装条件。

几何门：三HOME（0/6/12）原件检查0非配合和0名义供应商盒侵入；五段真正四连杆原始几何41个采样、1,415,484对宽相筛与精确狭相，0新严格几何证人。两种关键露出件与18654连续投影单元验证见文件，仅限两对；不外推到全机连续/公差/力、不供电、不标示真的解方。其他在做的径向双向保持、载荷和额外轴承不在此模型。

## Rebuild and offline validation

QC_FROZEN 指定 dd9887f89cb694b91a218a5c93368be3f4a5aa34 的独立检出，QC_TURNTABLE_NATIVE 指定 cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676 的 mechanical/experiments/three-way/stock-technic/turntable/correction。Python NumPy/SciPy；Node 运行旧真实四连杆和仓库内原始 LDrawLoader，不发起网络。用临时工作目录复算，避免覆盖冻结产物。
- python -B turntable-rocker-servo-gauge.py
- python -B turntable-rocker-coupled.py --mode servo-gauge-coupled --divisions 4
- node verify-compliant-mpd-offline.cjs rocker-servo-stock-cross-ended-q00.mpd rocker-servo-stock-cross-ended-q06.mpd rocker-servo-stock-cross-ended-q12.mpd
