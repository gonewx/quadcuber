# 三案路线首断点：可复跑的离线对照（HOLD）

[当前三页与验收入口](../THREE-WAY-CHECKPOINT.md)的机械对象没有全机动作编译器。这个报告不是新动作播放器，只回答两套已有乱方各要做什么，以及在哪一项**不能接到**当前3D/验收。所有实机结果恒为 HOLD、0 指令、0 实物面片提交；没有接入实方、浏览器、Pico、串口、设备或 v0/v1 审阅器。见[冻结生成报告](REPLAY.md)。

| 独立证据层 | 本脚本如何取证 | 不代表 |
|---|---|---|
| 数学 | 固定 A/B 原文件各 54 格 + LF；只把格串传给仓内求解器，不输入打乱序列、预定解、角度或案例 ID。用原 Python 逐面坐标 oracle 独立重演每个解，另拒单翻棱。 | 解序是待验收的数学需求，不等于设备配对到该物理方态。 |
| 旧名义路线 | 四臂只编第一步，读真实命令的 F/B 先于托盘下降、整翻轴及物理臂号；转台从完整600数字轨迹读第一段、首个D角与姿态并比整条数学解；单掌只编第一步，取原挡住事件和目标U。本层绝不调用状态推进或把名义保持改为实测。 | 旧四臂与当前11478/固定B不是一台；600不是239；旧掌名义动作与新齿条试片也不是一台。四臂 RH_Y_UP 下物理 B 臂是世界 F，不要由字母重贴或假定固定B会转。 |
| 现在的3D安装/验收缺口 | 读取三个最新独立 CPU 位姿审计：11478 五个局部状态、239 的73站、单掌16/16+24的193站；描述性断点绑定同版仓内出处，供检查和升级时更新。三案数学索引0尚未放行。 | 原CPU证明不变成新浏览器/GPU实测，机械布局/交接假设不补齐实机首扫或故障保持。 |

第一步前的最小实物证据仍见[首件见证清单](../acceptance-mechanical-review-v1/FIRST-PIECE-WITNESS-HOLD.md)。比如：四臂先查实际驱动能否闭合及 F/B 降托前同时承重；转台先闭合239两侧独立开位和A联动，不由旧600的D预演代签；单掌先闭合输入防拔和静架，再查同掌双杯对中央柱实际接管。晚到证据不回填；本资料不是上机指令。

## 复跑

Node 24 / Python 3，无需装包、联网或运行 CAD。由包含固定仓文件的 checkout 执行：

~~~sh
p=mechanical/experiments/three-way/stock-technic/acceptance-route-debug
node "$p/route-debug.cjs"                   # JSON
node "$p/route-debug.cjs" --format md      # 同仓 REPLAY.md
node "$p/route-debug.cjs" --format md | cmp "$p/REPLAY.md" -
node --test "$p/route-debug.test.cjs"
~~~

从任意目录可显式传 `--repo /path/to/approved/quadcuber`；测试同义环境变量为 `QC_ROUTE_REPO`。22 个依赖的路径、Git blob 和 SHA-256 都由 `baseline.json` 固定到 [6f6b52b](https://github.com/gonewx/quadcuber/commit/6f6b52b1a4d39ecb976be3fc8dc1c243a546bb85)，包括现有的两个 gzip 数字轨迹，不复制它们或几何。没有 Git 运行时依赖。缺项、内容改变、越根、数学/原始模型模式异常即诊断 HOLD，退出2，不自动找同名旧文件。更新引用要复核源年龄、数据和实际能做哪一步，不能只放宽校验。
