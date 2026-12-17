# 三案实机验收共用乱方输入（未上机）

四臂、单臂＋转台和真单掌共用已入仓、独立构造的两组合法状态；只增加从六面已复原方摆出它们的固定布置序列，不新增或复制面片文件。序列由现有 `core/cube3.js` 对固定 54 格计算后取逆并冻结；验收器不调用求解、不生成机构动作。JS 核与现有独立 Python oracle 分别用正向序列重建固定状态，并逆回逐格全复原。两组不是同一状态，也不是彼此的逆序样本。

| 输入 | 已冻结的原始54格（每面9格，`URFDLB`） | 54 个 ASCII 字节的 SHA-256（无换行） |
|---|---|---|
| A | [legal-a.facelets](../turntable/offline-trace/evidence/legal-a.facelets) | `d437beb6d344370f1bb5a4ec84f8c239f50483db7c3cd7c9b63a7437fbad533b` |
| B | [legal-b.facelets](../turntable/offline-trace/evidence/legal-b.facelets) | `4afc221add18778b8cfb968332f537f0070cdae321742f1a79526633f7ab1a9a` |

固定原样字节（含 LF）的校验值和可抄录布置序列在测试里；下面的命令会输出两组各自的序列和六个可直接逐面比较的 9 格。已有单棱翻转负例也会检查。使用 Node.js 与 Python 3；无需联网或安装包。

~~~sh
node --test mechanical/experiments/three-way/stock-technic/acceptance-inputs/physical-scrambles.test.cjs
~~~

**同一面色约定。** 用同一颗标准 56 mm 3×3，先登记实际中心色到 `U/R/F/D/L/B` 的对应关系及整方朝向；不假定白色一定是 U。选相邻的 U（朝上）、F（朝前），右侧就是 R，其余由对面确定。每面从外看，朝向按所登记的同一方体坐标，逐行从左上到右下；不能将 B 或 D 用相机画面简单镜像。无后缀是直视动作面时顺时针 90°，`'` 是逆时针，`2` 是半圈。整方换向只改变外部朝向，不改变实体面标或这串面片。具体朝向可参阅 [独立 oracle 的 VIEW 定义](../../qa/facelets_oracle.py)。

**未来实机验收边界。** 两例各从同一个已复原方独立摆出，不连续叠加；开始前必须独立识别实际六面和中心映射，再与对应固定 54 格逐格比对。只把独立读到的当前 54 格交给求解算法，不传固定布置序列、逆序、案例标签或预期状态来代替识别。完成后重新独立观察实际六面并保留日志；人工碰方、替转、重试另记，不计正常自动通过。这里只证输入、合法性和逆回，不代表任何一案已经真实解方或获得操作许可。参见 [实机验收矩阵](../PHYSICAL_ACCEPTANCE_MATRIX.md)。
