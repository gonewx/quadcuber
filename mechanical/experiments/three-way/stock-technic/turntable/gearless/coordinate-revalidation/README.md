# 无齿相动态报告更正（真实网格查看基准）

**旧优化版整机动态报告应撤回，不是所有设计成果失效。** 旧机节点的旋转矩阵 Q、平移 t 属于右手viewer坐标；工件三角形来自LDraw。必须在应用Q之前把旧部件先从原LDraw基变到viewer：对行向量，世界顶点 = (0.4 × 原生顶点) @ diag(1,−1,−1) @ Q.T + t。旧局部优化器对旧目标忘了乘这个对角矩阵，错把原始体放在旧机RHS姿态比。新增件本身有明确的OEM局部转轴；MPD回写中把该固定基底折入了节点四元数。独立按仓库B.mv计算的HOME、局部静态、签向止挡、库存和实际Loader不受该误差；551/572/600另组验证不取本例脚本。

改后用三个真实四杆状态（开到夹闭、隔壁角度中位、翻终位）与六个不对称原生部件（包含两真实EV3壳、侧架和夹片）逐顶点与仓库B.mv比对，18组最大误差0.0mm；同输入省略CV可产生最高191.2mm表达偏差。动态脚本又对混合动作输入中的更多参考节点自断言，具体点集记录在各报告中。

下列复跑从实际摆位重新计算，不能以旧报告碰巧相同作为依据：
- 原厂修正版494：同五段41样品、1,415,484对筛、0新增严格网格跨越。
- 03短轴节点：同五段59样品、1,357,944对筛、0新增严格网格跨越。
- 563两薄叶：同五段41样品、2,578,203对筛、0新增严格网格跨越。

这是列举的名义采样/真实独立部件校对，不宣称连续清空、供应商的真实舵机外形、实际可组装、力量、公差、闭环或通过真实解算。旧动态文件不作凭证。

QC_FROZEN固定dd9887f89cb694b91a218a5c93368be3f4a5aa34，QC_TURNTABLE_NATIVE固定cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676的mechanical/experiments/three-way/stock-technic/turntable/correction。Python NumPy/SciPy，Node。
- python -B turntable-rocker-basis-regression.py
- python -B turntable-rocker-coupled.py --mode servo-gauge-coupled --divisions 4
- python -B turntable-rocker-coupled.py --mode integrated-low-v2 --divisions 6
- python -B turntable-rocker-coupled.py --mode dual-sign-v8 --divisions 4
