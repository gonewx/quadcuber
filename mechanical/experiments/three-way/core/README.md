# 三案共用的三阶求解与执行核心

## 浏览器和 Node 入口

三个脚本按 `vendor/cube.js`、`vendor/solve.js`、`cube3.js` 顺序以经典脚本加载；离线打包器可直接内联。无需网络、ES module、npm 安装或后端。Node 测试用 `require('./cube3.js')`。

`QuadCube3` 接收固定中心的 54 个贴纸字母，顺序 **U、R、F、D、L、B**，每面从外侧观察，逐行从左到右、从上到下。中心用各面字母代表同色，支持原始颜色经六个中心自定义映射后传入。核心会规范大小写和空白，拒绝颜色数量、固定中心、镜像/重复块、单棱翻转、单角扭转和排列奇偶不符。

- `validateState(state) → {valid, state?, cp?, co?, ep?, eo?, reason?}`
- `fromMoves(string | string[]) → state`、`applyMove(state, move) → state`、`applyMoves(state, moves) → state`
- `randomState(rng=Math.random) → state` 从允许的排列、棱翻及角扭分布直接采样，不依赖打乱历史；`randomScramble(n=25,rng) → string[]` 供需要显示打乱步骤的入口使用。
- `solve(state) → Promise<string[]>` 只接受合法的 54 格状态，不接受打乱历史。以 Kociemba 两阶段求解，并用独立面片引擎回放解法核验。第一次计算离线查表数据会短暂占用浏览器主线程；同页后续求解重用该表。
- `orientationFromQuaternion([x,y,z,w])`、`orientationToQuaternion(orientation)`；`logicalToWorld(face,orientation)`、`worldToLogical(face,orientation)`。

## 机构动作与状态提交

`createRun({state,solution,compileMove,orientation?})` 返回 `{step,snapshot}`。机构编译器接收 `{seq,actionId,move,state,orientation}`，返回 `{events:[...]}`；`seq` 从 0 开始。动作事件必须携带原 `seq,actionId`。浏览器只逐个调用 `step()`，从返回的 `{event,snapshot}` 取动画帧与状态；没有从 UI 直接提交“已完成”的入口。

- `approach`：接近、预备等不改变方状态的动画。
- `support_confirmed`：`gripOk:true`，承托或夹持须已经达到该机构的校核条件；`release` 失去该条件，下一次转层必须重新建立。
- `pose_confirmed`：`orientation` 与 `clearanceOk:true`。姿态是 local→world 的六面有向排列，如初始 `{U:'U',R:'R',F:'F',D:'D',L:'L',B:'B'}`，轴向 +X=R、+Y=U、+Z=F。若有 `frames.at(-1).cube.quaternion`，核心核对它与映射一致。此事件只改变姿态，贴纸状态不变。
- `layer_turn_complete`：达到整格后，按机构实际世界面和运动方向填写 `worldFace`、`signedQuarterTurns`、`gripOk:true`、`clearanceOk:true`。从该世界面外看顺时针为 +1，逆时针 −1，±2 都是半圈。核心结合姿态独立反查逻辑面，核对顺序、夹持、方向、整格及碰撞结果后才提交贴纸。该事件不需要也不读取预期 `move`。
- `home`、`release` 等收尾动画不改变贴纸。`blocked` 可带安全前缀的 `frames`、`reason` 与 `evidence`，失败保留最后真实提交的贴纸。
- 转台的 `reorient_y`、`turn_whole_x` 在正交末姿更新整方朝向，分别要求侧夹释放或确认夹持；`lift_for_reindex`、`empty_cup_home`、`reseat` 期间需保持夹持，`recover_rocker` 前需释放。它们不改贴纸。若转层和提交分为 `turn_layer` 与 `layer_turn_complete` 两个事件，核心保留同一步的转层末帧，并用 `cube.turn.axis/side/degrees` 独立检验实际轴、方向、整格及固定整方姿态。
- 有真实关节姿态的转层还须报告 `driveJoint:{id,worldFace,degreesPerQuarter}`。固定从动关节正方向由机构给出，不可从本次命令反算以凑数；核心读取同一动作帧的 `pose[id]`，核对时序、起止角差和整条方向单调。四臂取实际工作的 `<臂>_roll`，转台取 `table`。缺校准、错关节、短转、反转或倒序均不提交。无机械姿态的纯面片测试不需此字段。
- 所有事件可原样携带 `frames` 和 `evidence`。成功态用 `snapshot.done && !snapshot.failed && snapshot.solved`。最后一个转层已使贴纸复原时，若仍有退夹或回位事件，`done` 不会提前为真。

机构的 `gripOk`、`clearanceOk` 来自各方案的数字模型校核。核心还原的是贴纸及机械事件顺序，不能据此声明实物装配、转拨扭矩、接触力或实体安全已验收。

## 复现与第三方来源

在仓库根执行：

```bash
node --test mechanical/experiments/three-way/core/cube3.test.cjs
```

用例包含预定义独立贴纸条、18 种基本转层交叉对照、合法自定义与随机输入、非法贴纸、错世界面/反方向/跨动作/漏夹/碰撞、24 种正交姿态和无网络的 classic 脚本环境。另以真实四臂、转台适配器跑完整求解及转台干涉、短转、丢夹的负例。

离线求解算法为 [ldez/cubejs v1.3.2](https://github.com/ldez/cubejs/tree/678bde034370bb14d095877bc0aaabe9dc52330f)，MIT 许可见 [vendor/LICENSE](vendor/LICENSE)。对应上游 `lib/cube.js` 与 `lib/solve.js` 原样保留，不使用上游异步封装或其他包。要复验来源，可在上游固定提交比对文件的 Git blob 或下列 SHA-256：

| 文件 | Git blob | SHA-256 |
|---|---|---|
| `vendor/cube.js` | `01d706be7d7a91313d3490f21636e958d0098652` | `450a53a9acf5033fde7ca23be8fd08ac37d30f04c58aac63f053a1c05a7f5802` |
| `vendor/solve.js` | `d263e3aa2989b6798ac5b208351e3263b9c8527c` | `faa0ccffca78f80a5fe7a197a9676af02d79d8ddece9cf3506154fea616fc445` |
| `vendor/LICENSE` | `ef4695438e3cb6f885dd9b329d9e81e7c7580d2e` | `c067e8c9a595d13f5644f94388f2ad32c725bcb4a5b1851fe769b9bccd46a1fd` |
