# 三案补证：运行中失证与真实夹持各自核验

**HOLD。** 这是原厂 Technic 研究增量，不是装配、执行、购物或上电许可。基线为 `feat/stock-technic-mechanics` 的 `85ef96870a07db62fdd5d61fc775526a8c3d9e03`；[此前外置50与端帽的原基线](../round-2026-12-17/README.md)不改。本增量只添加报告、自己编写的纯软件核查和注入数据，不含第三方网格、硬件控制或站点文件。

| 栏 | 已证局部 | 未闭门 |
|---|---|---|
| [原R七工况](four-arm-R/README.md) | 同起点并不能掩盖自己的胎面失接；原邻层硬干涉另算。 | 真同版持方、夹力和转矩；不能拿旧编码器证成已通过。 |
| [外置50单侧低位](model-records/single-side-geometry.json)及[两侧必要条件](model-records/two-side-necessary.json) | 两个签向、任一侧留低，名义56方在0.950°格点已有真件入方；只固定纯Y停泊及名义居中时，完整 B 偏航要求两侧各自 >32 mm 才有正竖距。 | 不是安全停机角、速度、安装允差或真实运动连锁；小格点不是精确首碰。 |
| [运行中审计](inflight/report.json)及[失证后恢复](inflight/recovery/results.json) | 起止包相同的20个中途失证拒绝模拟提交；两个正常对照仅更新模拟整方方位。中断后18回放中16保持故障；2仅可接受独立新计划复核。 | 软件不提交不等于设备停住；没有自动续跑、归零、硬件命令、实体传感器或虚构物理状态。 |
| [后置同步刚梁](model-records/rear-crossbeam-native.json) | 12件原厂候选，真孔与0→34连续名义分离可查；一侧卡死时理想共梁不能把另一侧单独带到正常上位。同期断能无保持反例：两侧同步降至31.75mm、方B为±15°，真件进方。 | 不是装好、抗拔或失电可靠。不以同步替实测两端，也没有B扭矩硬闭锁。 |

统一验收仍分别要求真同版装配与保持、正反读回、真实停止和两套合法实际方态复原；本包没有给真单手或3D增添任何放行。只有注入记录和已保存几何见证，非连续浏览器机械演示。

## 从此目录复查

Shell 用 Bash，Python仅标准库，Node 22。纯软件回放要用冻结仓库 `core/cube3.js` 和 `turntable/mechanism.js` （文件 SHA 锁在 `repo-root.cjs`，与 `dd9887f`、`85ef968` 版本一致）；暂存检验可用 `QC_REPO_ROOT` 指向可读 checkout。命令为：

```sh
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -B verify_records.py
node --test inflight/audit.test.cjs inflight/recovery/recovery.test.cjs
node inflight/audit.test.cjs --report | cmp - inflight/report.json
node inflight/recovery/recovery.test.cjs --report | cmp - inflight/recovery/results.json
```

`verify_records.py` 核冻结数字源与状态关系，不重建几何、未经证实的侧向承载或连续实体扫掠。外置50的完整原生扫描和 R 的实验加载链需要额外已获批准的本地依赖；本包刻意不附，克隆后可复跑的是数字回放和冻结结果校验。保持状态 **HOLD**。
