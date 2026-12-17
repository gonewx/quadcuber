# Signed 90° / 180°：给未来真实交互验收的失败优先断言

**当前三页仍只接受局部静态审阅；本包没有运行浏览器、没有修改页面、没有用 JSON 或 Node 替身充当真实通过。** 目标是补一个独立操作验收门，不让画面拖得动或按钮能点被解释为机械动作成立。

## 已确认遗漏（仓基点 66b5d4a）

- 现有 [`real-browser-smoke.py`](https://github.com/gonewx/quadcuber/blob/66b5d4aba5759d58ee0efc393e4ba0186073934f/mechanical/experiments/three-way/stock-technic/native-viewer/browser-ci/real-browser-smoke.py)：`move_camera()/changed()/same_pose()` 刻意要求拖缩时原始姿态键不变，`negative()` 核无对应动作与红态、可点的离散静态。没有 `select → commit real joint → signed verification` 的正动作。即使这份（仍未跑）真浏览器检查通过，给出的也只是静态页渲染/拖缩，其中 4 种输入没有证明任何一个层转或整方动作。不能把标签、相机动、整个模型换成别图、普通 DOM 活动当作机械动。
- [已跟踪精确覆盖数值](https://github.com/gonewx/quadcuber/blob/66b5d4aba5759d58ee0efc393e4ba0186073934f/mechanical/experiments/three-way/stock-technic/native-viewer/exact-motion-coverage/actual-coverage.json) SHA `e07e2251097f429dc723636fd6e11d7c8ae0f05f2bb6e72e236446bb57416247`；全部 32 条有符号要求（R8 8、单掌12、外置50 12）两个动作端点均未绑定。33空载 ±90、不完整R8、单掌35/39、四臂B两种静态或四臂数学A/B均不构成完整已装配动作源。新夹具图/2D亦不纳入。

## 下一门（源码位置与断言）

1. **放在 `real-browser-smoke.py: pin()/run_browser()` 之间的独立动作门，不改变原静态 smoke 的目标。** 每次请求有区别的「机构、同一冻结版本、整机 `scope`、完整的安装几何根+零件闭包、动作组、正/负角、整方还是层转、固定父节点、目标关节稳定ID及轴、动件ID、固定锚ID、全部前/中/后原生键和路径摘要」从审核过的**仓内固定清单**取预期、计算规范SHA，不由页面报的指纹来定真伪。由独立线验证当前文件字节SHA与加载实体的根/闭包SHA，一一相等。`require_group()` 对部分总成、错组、相同标签但不同根、±角取反或缺倚证即优先 `HOLD`。现有列表没有任何一个允许条目；禁止安全模式下默认生成假证。
2. **在对应 viewer 的真渲染回调暴露一个只读采样器，不新增控制、跟随相机的标记或动作按钮。** 例如在 `local-action-source/source/palm/viewer.js: paint()` 的未来同款正式页面，从 `renderer.render(scene,camera)` 之后收集本轮 pointer/action commit ID、当前已解析的稳定关节/父节点 `matrixWorld`、其 child/anchor 映射、原生key、真实 framebuffer、有机运动件的原厂可区分特征。测试由真实 Playwright 点击批准动作键，按同一事件序号取前、中、后；不读显示文案/按钮 value 当关节角，也不调用内部 pose setter。每种动作选择必须建立自己的轮次，不能从另一次终态截图拼接；缺路径、换根、取消、未确认夹持均停。整方 vs 层转至少按批准的固定/活动件范围独立比对；物理持方、54格变化和传感读回仍另行验收。
3. **真实轴断言。** 前后用 `parentWorld⁻¹ × jointWorld` 比同一父坐标中的完整 4×4 局部矩阵（平移和旋转），并用同源根的固定锚及活动零件 ID 证关节实际对应可见件。父动、单纯相机动或所有对象整体替换都不得变成层转。对轴的 proper 旋转子矩阵在有序真键按 +/−45° 有符号增量校验；这只是离散数字取证，不保证中间连续机械净空。90° 必需 0→±45→±90；180° 同签向到 ±180，且每个必要中间键独立签名、按顺序可采。相同半圈终态绝不可拿来证明反向半圈，也不得通过两张终态截图推断角度。若产品没有对应取证键，留 HOLD；不回填数学插值帧。
4. **同一操作在两个独立真实相机视角分别复跑。** 每个视角重新复位到同签名起点，合法手势改变观察角后，在该次动作期间锁住 cameraWorld、projection、viewport、DPR和灯光；两观测方向至少成30°而不反共线（只是一条测试独立性准入，不是机器角公差）。同一具名活动件在两个视角都必须实际可见，终点的同一关节4×4矩阵达到独立锁定值。采 Chromium 正常canvas像素，按独立的源原件特征/固定锚注册同视角前后 ROI；两个视角都要求真实活动件区域变化及锁定源几何的可见性，而稳定锚保持。相机在不同视角之间可以变，每次运动前后相同机位；整张图哈希变、DOM改变、贴纸动画、箭头/状态条闪、或网页自己声明 `visible` 都不足。对称端态/遮挡导致某一视角看不清，就该项未验，不能靠第二张图补第一视角，也不能临时添加假几何或数字读回。

`require_two_views()` 仅接受未来真实采样器**计算后**送来的必要约束，里面的ROI/固定锚布尔值一定要在 Playwright 真实像素和场景源矩阵上独立计算；不能靠自报布尔或 JSON 喂结果。当前 viewer 并未暴露上述真实绑定和取证，故最小补丁只冻结拒绝，不改现有启用项。正式运行还需要批准的浏览器与三套固定输入；此处没有发起任何UI操作、网络或CI。

## 用当前已跟踪清单仓内复核（未运行浏览器）

从同一已授权 Quadcuber 仓根运行：

```sh
sh mechanical/experiments/three-way/stock-technic/native-viewer/signed-action-gate/verify.sh .
```

这条命令先核本目录SHA、直接读取仓内相邻 `exact-motion-coverage/actual-coverage.json`，以及逐字对照本地拒绝数值。内层 `signed_action_contract.py --current-coverage <该文件>` 必须以 **退出3** 并打印 `HOLD_NO_APPROVED_SIGNED_ACTION_GROUP`，本目录外壳才算完成复核；退出0反而拒绝本门。没有默认通过模式。固定当前结果 `current-source-denial.json` SHA-256 `d20d54d76b2d3a71de630d937914e7e1a6d0df0d5fc5871bea1ddc09c245bc24`，按8/12/12总计32而不绑定任何姿态。

4个单元样本只让上述数学/绑定断言拒错来源、错误角、镜像半圈、相机单动、同角复制或遮蔽；它不是设备、动作或真实浏览器测试。不修改viewer生产路径或CI。**原三页只是局部静态。** 另行冻结的33空盘两签五点也是部分试件、不能通过完整装配门，不能以前后只读截面或同源数学路径代替真实采样。完整几何、浏览器实际像素与接管/真方分别记录，不能合称完成。
