# RK 力学止挡和实体读取：版本、源与复算

这是一个新架候选。**旧G24-R2仍HOLD**，以原R2的U4/U36同轴端销对负例更正，不能把完整旧帧的图标直接改成通过；RK另列，无夹头、无载、无动力、手动锁销。参见 `S1-G24-PORT-AND-STOPS.md`。

## 源冻结和依赖

- 机械冻结树：`dd9887f89cb694b91a218a5c93368be3f4a5aa34`，从它取原生候选脚架、闭托盘、短杠杆和原零件递归库。准备用测试树读取，不切用户工作树。
- 已发布原厂工作：`cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676`。`mechanical/experiments/three-way/stock-technic/four-arm/compact/models/S1-4F-foundation-bare-review.mpd` 是实际原始机架真件几何和四脚位置，`checks/two_oem_stop48.py` 定义真实的48.8硬止点和短托盘。
- 软件实际运行环境：Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、VTK 9.3.1。新增原厂99008及递归依赖在 `native/p1/`，精确文件SHA和官方来源在JSON中。3749及原厂夹口资源在 `native/parts/`、`native/p/`。
- 不需要任何工作站/固件能力。旧/新数字坐标的世界均为LDraw +Y下，U是在本机械臂中朝向方的轴。文档的+0.10/+0.80mm是**人为局部移动端件**的碰撞探针，绝不意味着日常额定追加行程。

## 最短复算清单

共享导入（同一目录）：`bare_s1_full.py`、`r3_pin_local.py`、`s1_3749_32054_isolation.py`。

旧铁证：`s1_g24_r2.py`、`s1_g24_r2_motion.py`、`s1_g24_r2_contact.py`、`s1_g24_r2_solid_axes.py`、`s1_g24_r2_axis_occupancy.py`、`s1_g24_r2_tip_ends.py`。可从这些直接复算旧端销名义共面和 +0.10mm 反例；不依赖新版数据。

新RK组合：再加 `s1_g24_r2_frontsplit.py`、`s1_g24_r2_rearbridge.py`、`s1_g24_p1_port.py`（加载额外原厂件）、`s1_g24_rk_model.py`、`s1_g24_rk_solid_check.py`。查看CAD的独立导出需要 `s1_g24_r2_export.py` 和 `s1_g24_rk_export.py`，新版MPD完全自含原厂递归定义。

```sh
PYTHONDONTWRITEBYTECODE=1 python s1_g24_r2_tip_ends.py --base /path/to/dd9887f
PYTHONDONTWRITEBYTECODE=1 python s1_g24_rk_model.py --base /path/to/dd9887f --arms RLFB
PYTHONDONTWRITEBYTECODE=1 python s1_g24_rk_solid_check.py --base /path/to/dd9887f --arms RLFB
PYTHONDONTWRITEBYTECODE=1 python s1_g24_rk_export.py --base /path/to/dd9887f
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_s1_g24_r2_port_and_rk.py test_s1_g24_rk.py
```

B5单独复现：从 `cdd8e07` git archive 取上述 stock-technic/four-arm 目录，将其传给 `s1_g24_r2_b5_envelope.py --published-b5`。若底盘未在默认路径，给 `QC_STOCK_BASE` 指向相同固定树。这个包与RK无未经声明的机械挂接。

## 能说与不能说

RK重建的是后中央**单一固定整梁**及前圆肩**两侧实物键孔锁**，不是删掉旧碰撞生成的空位。原前后梁止点仍处 U36/U12；RK端件的局部超界探针强调主止挡和销端两条反力路径已经分离，结果不可给固件设软限位。四台RK真几何 1,888个离散帧、16条裸架双向复闩结束无未配合硬穿。端点小组、六方向若干实体探针、正交有限胶囊界分别记录，不能合称连续体积扫描或实体实测。未闭合LDraw网格不能凭缺少见证判无交。P1在RK的16个裸轴端口快照见 `s1-g24-rk-p1-ports-only.json`，尚无方垫，反向半套未通过物理止退。

四翼同一组合架各13姿，合计2,536个关键轴销邻域候选。正交有限轴的物理包络下界2.000 mm；本筛选的非配合共轴项未发现未能分离的对。16处新架销端名义共面全为0，+0.10/+0.80 mm局部探针各16次、合计32次无严格三角或材料内球见证。按精确模型截面取样的空圆口径向最小余量后0.588 mm、前0.785 mm。动作的区间连贯不代表样间已闭合；实体拓扑检查中原始网格仍有开口，不能将0阳证当完全三维实体无碰撞。

附加负载路径读回：`s1_g24_rk_stop_reaction.py`／`s1-g24-rk-stop-reaction-faces.json` 对四台每侧分别取真共面承压多边形；后动座→43857→15L后框约9.920→27.608 mm²，前动下梁→60483→固定40490约8.327→26.968 mm²。两处都证实存在真实硬反力路径；未标注承载值。

另有环节不等于实测：`s1_g24_rk_front_assembly_probe.py`、同名 assembly-probe JSON 按四翼八处，分别逐步试装真99008→后60483→前6536→原厂侧2780，合计320个原生三角采样姿态，未配合穿入为零。后15L为需先退轴再换梁的实际装配设计，其拆旧架顺序、工具和手指空间未证明，也不能从这条前端路径推导。
