# 三种局部 3D 证据（HOLD）
仅在独立实验分支添加的证据入口。它们不是三台整机、完整解方、实物搭建或通电许可；不替代原方案和上一版预览。

| 项目 | 本目录已有 | 尚缺 |
| --- | --- | --- |
| 四臂 | [LDraw 引用模型](deck-r5-validation.mpd)，可在已有原厂零件库的 MPD 读者中选择初始、下降、停放。每个组合姿态只有 18 个底托件和 120 个 R5 底架件。另附 [本地渲染模板](deck18-r5-viewer.template.html)与[重建脚本](rebuild-deck-view.py)。 | 模板不自带原厂网格；从本地库重建后才有完整 HTML。没有完整 112/399 场景、夹持力或实测。 |
| 单臂＋转台 | 有[主齿轮对原厂件引用](turntable-direct-hold.ldr)及[相位生成／本地输入校验](turntable-gear-pair.cjs)。已在刚体 CAD 验证固定布局主齿轮对 0–18° 与双向 ±0.25 LDU；不包含整套换面、负载或完整解方。 | 带网格的整机对照生成器未入库。参考模型只含两只齿轮，不含 35 步支架。 |
| 单手 | [离线阅读器](palm-016-viewer.html)和 [HOLD 说明](palm-016-hold.json)和[本地数据生成器](palm-016-build.cjs)。阅读器不联网，导入本地 `.qcp` 后才有几何。目标范围是三种尺寸的七个手动维护静态快照。 | 数据包不入库；生成器读取本地、固定版本的原始输入；无防碰齿放行或整机解方。 |


## 四臂机械头：60 件原厂件局部止挡

[60 件 LDraw 引用模型](four-arm-keeper60-hold.mpd)与[逐件坐标、型号及配合清单](four-arm-keeper60-hold.json)可在本地 LDraw 阅读器中核对。只含同一机械臂的两夹头、双方向止挡，不含传动轴、整机，也不代表旧底盘装配图已修改。采用 32523 梁壁挡住轴端而非让轴端顶销，8 根原厂 32316（5L）短梁替换会与 R5 干涉的长导梁。

局部 CAD 双向止挡的模型余量至少 0.4 mm，且检查了 1,132 个夹持位置；旧坐标系中相对 R5 底架连续转动的保守净空下界为 11.8 mm。后续 112／399 版尚无可核对的完整坐标和零件清单。未测真实夹紧力、止挡强度、累积公差或连续解方；该模型不能作为装机或通电依据。

另有 [76 件近端三点固定模型](four-arm-keeper76-near-root-hold.mpd)和[新增 16 件及固定链路](four-arm-keeper76-near-root-hold.json)，保留 60 件版本作对照。在假定单侧轴向窜动 0.2 mm、无额外平移的区间模型中，保守倾斜上限由 0.270° 增至 0.395°；这是几何推算，不是 LEGO 实测公差或刚度。四组局部装入检查及旧 R5 底座、底托几何仍通过。没有新版整臂定位、夹层偏差或夹持力验收。

## 四臂机械头：旧硬叉与窄平面夹头的同坐标对照

[两个独立姿态的原厂件引用模型](four-arm-head-width-compare-hold.mpd)、[坐标、来源及筛查范围](four-arm-head-width-compare-hold.json)、[引用校验脚本](four-arm-head-width-compare-hold.py)。在有本地零件库的 LDraw 阅读器里用**同一机械臂坐标和同一相机**切换 8 件旧头与 10 件研究头，不把两者叠成一个装配。旧模型只显示硬件，省略名义轮胎与外部机构。

在历史 R 臂同姿态回放中，旧头最先跨层的是 32449 硬叉；硬件名义宽 16 mm，11478 平面研究头为 7.2 mm。另一组历史模拟扰动下，研究头对邻层的保守净空下界为 3.21 mm，不是实测余量。不能直接换装，局部模型不证明固定强度、实际夹层或转层反扭矩；仍为 HOLD。

## 单臂＋转台：11 件外置反向托架

[原厂件 LDraw 模型](turntable-raised-return-hold.mpd)和[坐标／装入顺序](turntable-raised-return-hold.json)只包括改动的 11 个原厂件；清单另列未包含的基准齿轮和机架。替代结构在 0°、17.5°、18° 停位各通过 13 步局部 CAD 装入检查。0–18° 对齿圈的名义连续净空下界 0.719 LDU（约 0.29 mm），不等于受力后的余量。薄梁跨距及变形仍待实测，不包含整机换面、传动控制或实体解方。

## 单臂＋转台：独立底架的 16 件固定基座

[固定基座零件模型](turntable-independent-floor16-hold.mpd)和[放置清单](turntable-independent-floor16-hold.json)只含 16 个新增原厂件；不含其基准 51 件旋转底座，也不与旧 600 件机架混装。16 步局部 CAD 装入检查均通过，六个原厂接地面共面。名义地面投影总面积 4,096 mm²；受力、止退实物公差、侧面驱动和整机均未验收。清单给出相应基准文件及偏移；此处不分发该基准的嵌入网格。

## 单臂＋转台：独立底架的侧装电机座

[双路原厂固定架模型](turntable-independent-motor-seat16-hold.mpd)、[装入顺序及逐件清单](turntable-independent-motor-seat16-hold.json)与[侧装路径初始模型](turntable-independent-side-motor-envelope-hold.mpd)／[范围和参数](turntable-independent-side-motor-envelope-hold.json)。侧装初始模型含 3L 电机托梁；按固定架清单替换为 5L 后，两处连接能落到新独立底座。模型验证了装入、取出定位轴和反向退出，**没有验证定位轴本身的轴向防脱，也不含已安装的传动轴**。不作为装机运行、通电或实体解方依据。

## 单臂＋转台：24 件加高闭合框

[原厂件模型](turntable-taller-closed24-hold.mpd)和[型号、坐标及装入顺序](turntable-taller-closed24-hold.json)只包含 24 个新增原厂件。应用到独立底座时，以清单指定组合为基准，并移除清单列出的原前梁、两根销和前一版电机座；不是旧机架的直接替换。24 步 CAD 装入检查通过，外移 32 mm 的电机外壳还可侧向装入，距新地面名义 3.6 mm。约 50 mm 的轴向空间不是联轴件装配许可；无已安装的电机、传动、强度测试或完整解方。

## 单臂＋转台：10 件无垫片齿圈支撑

[原厂件模型](turntable-shim-free-sill10-hold.mpd)和[放置顺序及更换清单](turntable-shim-free-sill10-hold.json)适用于未加高的独立 51＋16 底架，不与 24 件加高框混装。换下清单里的 10 件旧朝向支撑件后，10 件原厂支撑可依次装入；之后完成了预组装齿圈与杯托组件的垂直装入 CAD 检查。未装小齿轮时，改动件在 73 个转角样点无新增干涉。未验证固定齿圈防抬、径向止退、受力或完整解方。

## 单臂＋转台：24 件未加高版齿圈下方固定结构

[原厂件模型](turntable-original-height-stator-lock24-hold.mpd)和[逐件坐标及顺序](turntable-original-height-stator-lock24-hold.json)接在上面 10 件无垫片支撑之后，不是另一套加高底架。CAD 复核了 35 件预组装组件垂直装入、再插入最后四根销。未装小齿轮时，转盘与新增固定接头和销头在名义模型中**零间隙**（八个已核角度均有平面接触）；不作为可运行、防摩擦或带载装配许可。实物间隙、强度和整机解方未验。

## 单臂＋转台：21 件未加高版齿圈固定修正

[21 件原厂模型](turntable-original-height-stator-Zlock21-hold.mpd)及[逐件清单与装入顺序](turntable-original-height-stator-Zlock21-hold.json)是原高度无垫片支撑的另一种后续装法，不叠加到上述有零间隙的 24 件版，也不用于加高框。改变四个原厂接头的方向后，35 件预组装组件和最后两根销可在同一 CAD 场景中装入；纯偏航时，新增接头对转盘的名义连续分隔至少 1 LDU（0.4 mm）。另在相同基准上单独核对了未装轴的小齿轮：侧向可装，0–18° 的 46 个角度样点未见新干涉。无轴承、动力联接、实测公差或带载运行结论。

## 转台引用模型怎样组合

1. 这几组 MPD 只显示各自新增的原厂件。共同基准是固定版本 [carrier51-zero.mpd](https://github.com/gonewx/quadcuber/blob/5a8ff1d9105ad455d52b531b47dac928615194ac/mechanical/experiments/three-way/stock-technic/turntable/independent-dock/carrier51-zero.mpd)。源文件首个子模型名虽含 `bowl94-only`，本次取的是该根节点的 51 条顶层放置，不是 94 件组件。**只给这 51 条基准放置加一次 `[0,40,0]` LDU**；这个目录的新增件坐标已经在该坐标系内。1 LDU = 0.4 mm，原生 +Y 朝下。
2. 加入[独立底架 16 件](turntable-independent-floor16-hold.mpd)后，二选一：
   - **未加高（Y349）**：按[无垫片支撑清单](turntable-shim-free-sill10-hold.json)移除原始根节点内从零起算的 10 条指定记录，加入 [10 件支撑](turntable-shim-free-sill10-hold.mpd)，再按 [21 件修正版顺序](turntable-original-height-stator-Zlock21-hold.json)组装。不要另外叠加有零间隙的 24 件旧固定件。
   - **加高（Y389）**：不加无垫片支撑、21 件固定件或旧电机座。按[加高框清单](turntable-taller-closed24-hold.json)从 16 件底架去掉原前横梁和两根销，再加入 [24 件加高框](turntable-taller-closed24-hold.mpd)。
3. MPD 不含完整整机或动画装配；逐件顺序和各阶段省略项见各 JSON。无轴、带载、实体解方或通电许可。

## 单臂＋转台：Y349 原厂短轴候选（HOLD）

[小齿轮 69779＋3L 带挡头短轴 24316 的原厂坐标引用](turntable-Y349-short-24316-hold.mpd)仅为停车姿态两件增量。叠放到上面未加高的 Y349、10 件无垫片支撑和 21 件齿圈修正，不与 Y389 组合，也不重复放小齿轮。局部 CAD 中，短轴从 −Y 95 LDU 侧装并原路抽出，0.5 LDU 步距未见非预期相交；轴端比原 15462 短 16 mm。齿轮端 Y150 有约 65.20 LDU² 名义轴向接触面，只阻一向。没有固定在机架的反向止退、径向支承或带载验证，不可当作传动放行。

## 单臂＋转台：Y349 双外桥与上移止退片（HOLD）

[29 件原厂引用](turntable-Y349-short-24316-dual-root29-hold.mpd)和[真实放置顺序](turntable-Y349-short-24316-dual-root29-hold.json)以原高底架、10 件无垫片支撑、21 件齿圈修正与停位 69779／24316 为基准。29 件已含两侧 12 件外桥，只装新的 Y135 止退片，不再装旧 Y140 试片、Y125 上眼或加高架。29 步名义 CAD 装配通过；Y135 止退片与双侧固定支架形成反向轴向挡面，短轴向 −Y 约 3.2 mm 到挡面。止退片本身仍可横向抽出，未验证防脱锁；短轴径向支承、带载和耐久仍缺。**不作为装机或通电依据。**

## 真单手：腕架连接复核（HOLD）

参考固定历史树 [c5835d 的原厂网格检查入口](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/mechanical/experiments/three-way/in-hand/mesh-audit.cjs)。以下坐标为旧 CAD 中性姿态的世界坐标，单位 mm；不代表已装配版本。

- 后挡研究用 43857，名义中心 (−48,−96,−24)。原腕横梁 32278 的两个 Y 向孔在 (−56,−96,−48) 和 (−40,−96,−48)；两孔都在同一根梁，不能重复算作两条独立承力路径。24 mm 是 Z 向位置差，不是孔距；从任一根孔到后挡两孔轴的实际距离约 21.54 / 29.12 mm，24 mm 孔距不匹配。
- 第二根 32278 腕脚上的四个真 Z 向孔在 X=−40、Z=−48，Y=−104 / −96 / −88 / −80。它们是接近候选，不等于销可插拔或腕脚有独立承力根。
- 现有两枚 2780（中心 (−44,−48,−48)、(−44,−72,−48)）沿 X，和两梁已核实的 Z 孔正交；两枚销对两梁均检出真实网格相交，立柱侧见证均在 X=−44.4 壁面。只把销转 90° 仍不对孔：最近已核孔对 X 差 8、Y 差 4，轴距约 8.94 mm。

未验证新的固定路线、换抓期间悬空持方、反扭或完整 3×3 解方。不得把单向接触、包围盒接近或旧服务姿态算作整手通过。

## 真单手：第一步 R 的接管验收（HOLD）

1. **固定掌根。** 18939 底座与滑架到保留掌架尚无已证的实体固定和双向止退。随转盘移动的 64179、Zpod 内部套件和可撤服务件都不能当作掌架的固定止挡。
2. **同帧的双侧接触。** [冻结 .16 生成器](https://github.com/gonewx/quadcuber/blob/79cf8536817d3923b996a215502f8266359c2c12/mechanical/experiments/three-way/stock-technic/native-viewer/local-hold-candidates/palm-016-build.cjs) 中，`dockEmpty`／`dockBeforePortal` 有原位双杯但没有量规，`rejoinSeatedGauge` 有中心量规但 +Z 模组已平移 +120 mm。[原生模型](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/mechanical/experiments/three-way/in-hand/model.js) 的 56 mm 是计划几何参数，不是同场碰撞实体。不得拼帧证明双杯接触或持方。
3. **支撑交接。** 在同版完整姿态证实双侧有向接触、实体止退和独立持方以前，保留人工及中掌托持，不撤托、不翻整方。已复跑的 55.9、56.0、56.1 mm 量规在 Z=4.0 mm 均显示：内托单独承托止于 Z=3.6 mm，外轨单独承托始于 Z=4.4 mm；其中任一组单独工作都不覆盖魔方中心。名义共面不是实测共面、静态接触力或安全撤托依据。

现有源码的 `HANDOFF-ENDSTOP-DRIVE-MISSING` 仍在套爪接管阶段阻止第一步，完成数为 **0**。这些是离线验收条件，不是硬件操作步骤。

## 真单手：四柱必须先撤再翻（HOLD）

- [冻结原生模型](https://github.com/gonewx/quadcuber/blob/c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f/mechanical/experiments/three-way/in-hand/model.js#L135-L194) 的中央四个 `3713` 柱帽随 `center-palm` 沿世界 −Y 回撤，行程为 0 至 −24 mm。 `z-handoff` 的接近末帧仍由中掌承重；`z-empty` 从已回撤的空载姿态开始，不证明两者之间完成了交接。
- 居中、边长 56 mm 的理想方块在名义接触高度开始绕世界 Z 转时，底面下降的一侧会撞上未撤柱帽；反转则换边。按柱帽半径 3.6 mm 的外包络复算，±5°、±15°、±45° 单姿态回撤分别约为 0.772、3.024、11.198 mm，±90° 终态为 0 mm。等号允许相切；90° 终态为零不能用于中途净空。
- 对整个 0–90°，全方块最低角点给出柱帽单项的保守充分回撤 **大于 11.598 mm**（精确式 `28*(sqrt(2)-1)` mm）。只覆盖理想方块与四个柱帽，未计偏心、松旷、其余随动或固定零件，也没验证承载。只在同一模型中证实套爪独立承重和持方、回撤路径及全扫净空后，才算可以翻整方；现仍禁止把这项计算当作机械放行。

已查同一冻结模型的真零件网格包络：中掌回撤 24 mm 时，4 个柱帽、4 根 3708、4 个 32123a 和 1 个 64179（13 件同动零件），最高点为 Y=−52 mm；理想方块全扫最低 Y=−39.598 mm，故全中掌子组名义竖向分离至少 12.402 mm。另外 44 个直接固定在 `palm` 的原厂件，与该理想方块连续全扫的 X/Y±39.598、Z±28 mm 保守围护逐件严格分离：沿 X 排除 26 件、沿 Y 排除 12 件、沿 Z 排除 6 件。两个结果均未覆盖其他子组或移动套爪，也不证明 0→−24 mm 的回撤过程、套爪的独立接管、带负载翻方或真实公差。


### 改用原厂平面导向（仍 HOLD）

十字轴和圆孔的轴线对齐不代表可以滑动。冻结真网格中，裸 3706 对原 64179 与候选 32526 的两个孔沿轴转 0–45°、每 0.25° 取样，181 点两处均有严格网格相交。此结果不解释材料变形，但不能拿换钟向证明正间隙滑副。

- 改查原厂 32278 的侧平面。右轨置 X24、Z27.5 mm 时，对 64179 的真实侧面在整段 24 mm 回撤均有有限面积投影，横向保留 0.4 mm 名义间隔，不是接触传力证据。此时轨口到腕轴仍跨 16.5 mm，需跨接和防绕轴。
- 外加 7 孔 32524 沿 Z 会在 **回撤起点**和 64179 实体撞上；不能用回撤后的 20 mm 间隔验收。替换为原厂 3 孔 32523，保留真 Y 向圆孔 Z32／40／48，候选位置 X16、Y−112、Z40。其真实体 Zmin=28.4 mm，对同版 64179 Zmax=28 mm，全段平移仍有 0.4 mm 的名义 Z 向分离；这不包含公差、驱动和装拆。
- 43857 的两个真 Z 向圆孔可把 X16 的连接眼转接到 X24 的右轨轴，不移右轨。轨口到 43857 仍有 4.5 mm 断距。迁移后的 15100 在 32523 孔喉还有名义严格网格相交，未证配合弹性；两处独立固定、轴向硬止退、抗另一向侧偏和整手接管均未成立。

这不是悬空持方、翻方或真实解方通过，不建议装机试转。

## 用本地元件库重建

只在自己的可写输出目录生成带网格的文件。仓库里的脚本和几份 LDraw 是引用/源码，不分发原厂网格。

```sh
# 在本目录运行，LDraw 指向你已有的经授权的本地元件库
python3 rebuild-deck-view.py --mpd deck-r5-validation.mpd \
  --template deck18-r5-viewer.template.html --ldraw /path/to/LDRAW \
  --require-captured-geometry > /tmp/quadcuber-deck-hold.html

# 转台：输出单一相位的引用模型；角度 0–18，任选其中一个
node turntable-gear-pair.cjs 9 > /tmp/quadcuber-gear-pair-9.ldr
node turntable-gear-pair.cjs --manifest
node turntable-gear-pair.cjs --verify-assets /path/to/LDRAW /path/to/historical.mpd

# 单手：固定历史树 c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f
node --expose-gc palm-016-build.cjs --pins
node --expose-gc palm-016-build.cjs --inputs /path/to/pinned-tree \
  --rebuild-cache --gauge 56.0 --check
node --expose-gc palm-016-build.cjs --inputs /path/to/pinned-tree \
  --rebuild-cache --gauge 56.0 --out /tmp/quadcuber-palm-56.qcp
```

用本地浏览器打开单手阅读器并导入生成的数据；其它尺寸用 55.9 或 56.1。不要把生成的 HTML、网格缓存或数据包误当成可再分发的源码。输入校验和生成回放已用冻结输入运行，不能代替你本地库或真实浏览器的验收。

## 验证边界

- 四臂 MPD 仅含命名、注释及原厂件引用，未内嵌零件几何。实验导出根据本地可重放场景生成，已重新解析零件和姿态并与源几何比对。
- 单手预览数据、转台预览及四臂浏览器模板均未在真实 Chromium 启动或核验拖拽；源码级检查、几何比对、解析测试不能替代实际浏览器验收。
- 本次未发布站点、不修改原方案。完整可操作 3D 解方：未验证。实物：0/6。

## 第三方零件

MPD 使用零件编号引用，需单独提供的 LDraw 元件库；本目录不分发 LDraw 零件或其转换后的网格。若之后分发转换数据，应先对实际零件、子零件及基元逐项保留作者、来源、许可及修改说明。参见 [LDraw 法律与许可说明](https://library.ldraw.org/documentation/licenses-and-legal/legal-information)及 [CAreadme](https://library.ldraw.org/library/official/CAreadme.txt)。
