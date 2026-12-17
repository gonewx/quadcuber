# 原厂转台外置 50：局部净空、双开位与端帽拒证

**HOLD。** 本目录仅保留名义 CAD 记录、纯离线模拟和一条可独立重算的几何反例。外置方案是同版 **34 固定＋16 活动**，不是旧 42 件内轴或 50 件滚轮方案。没有实机承方／带载、硬件命令、实际转层或完整解方证据。不改变原机、固件或其他版本。

| 证据 | 可核的结论 | 不覆盖 |
|---|---|---|
| [外置 50 原记录](outboard-50/outboard-moving-native.json)和[独立几何复核](outboard-50/outboard-50-clearance.json) | 闭位的 50 件与名义 56 mm 方的 D 层竖向分离 5.333333 mm；已确认两个数字姿态都抬到 +34 mm 时，活动件高于理想方顶 2 mm，固定件保守径向界 1.083339 mm。独立故障注入在 ±15°：一侧留低即出现真实原件对理想方的 CAD 相交。 | 只证明相应名义姿态，不证明卸压接管、从闭到抬、轴防拔、A 实际驱动或上两层反力。保守连续界只属于所列同版刚体状态；双侧故障注入只查两个角，不给精确首碰。 |
| [双侧开位模拟回放](dual-open-interlock/replay.json) | 同一注入 A 读数下，双侧须各自有同模型、同采样、有效开位，且有承方观察；未知、过期、混帧、单侧等不准入。26 例中 20 例拒绝、4 例准入但无有效完成，均不改模拟状态；两个有效完成仅更新模拟整方方位。 | A、延时和回读均为假设输入。不是装有开关、相机或控制器的证据；没有物理层提交。 |
| [32523 固定下端帽独立反例](32523-endcap-rejection/standalone-d-rejection.json) | 即使假设同一拓扑的下端帽已固定，在正、负 25°，它的原厂网格表面都严格进入名义 D 层内部，故拒绝该端帽。 | 两个姿态已足以否证该设计，不能定首次接触、实际穿入深度、可装性或其他端帽。未锚住的帽也不能叫正向止退。 |

## 复查

在此目录运行。默认读取所属仓库根；若只拿到 staging 目录，`QC_REPO_ROOT` 指向一个含该原仓文件的 checkout。使用 Bash 和 Python 3.10+；本目录不需网络、额外网格、设备或固件：

```sh
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -B outboard-50/check_outboard_moving.py
(
  cd dual-open-interlock
  python3 -B -m unittest -v test_guard
  python3 -B guard.py | cmp - replay.json
)
repo=${QC_REPO_ROOT:-$(git rev-parse --show-toplevel)}
mpd="$repo/mechanical/experiments/three-way/stock-technic/turntable/correction/turntable-stock-integrated-study.mpd"
python3 -B 32523-endcap-rejection/verify_32523_d_rejection.py "$mpd" | cmp - 32523-endcap-rejection/standalone-d-rejection.json
```

[原仓 MPD 的固定来源](../turntable/correction/turntable-stock-integrated-study.mpd)在提交 `c5835d58116af13cf6fd6a9c3fecdbaa28d14f1f` 和本轮发布基线 `710bce14918f8915158ac82ed2eab5b1a27c229f` 的 Git blob 相同；脚本校验文件 SHA-256 `1664a50d7c2fcc087fef35ca7e1b8ab701066da1fd55c682afbb9cf020b371b6`。此输入仅用于解出 **32523 零件网格**，不是把 MPD 整机当外置 50。外置 50 留有[固定组源 JSON](outboard-50/fixed-outboard-native.json)及输出；上面的 Python 命令只对冻结数字做断言，不重跑整套 50 件网格或单侧故障几何。其完整几何计算曾在原工作区复跑，但依赖未纳入本目录的加载链，不能从这个目录独立重建。
