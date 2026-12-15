# R8 原厂窄夹头与背部复位研究（未放行）

- [窄轮 B 的真实闭合位置](R8-stock-narrow-pad-B-s16-closed.mpd)只是供检查接触/硬碰的原厂部件快照，不是可用夹头。邻层硬件余量改善，但 32 组偏差仅 8 组双侧接触、4 组硬轮缘进入目标面；不能改写为“不会夹错层”。
- 双 6632 配合 6589 提供双向轴止几何；不是整个夹头或相对两侧的可靠持方。理想的两侧各自退让虽改善接触，真正连入原厂弹性锚件后撞现有轴承架。尺寸更短的四种固定布置也都撞原结构；保留负位置模型，不删支承件。
- 解压[冻结原生源、测试和快照](r8-stock-head-source-and-native-evidence.zip)与[原始输入包](r8-frozen-replay-prerequisites.zip)到同一独立目录。不要往正在搭建的分支覆盖。原机几何取 `dd9887f89cb694b91a218a5c93368be3f4a5aa34`，四臂原厂网格和共享脚本从 `cdd8e07bb484081a500c3e7e0cf0a2cf76a1c676` 中导出 `mechanical/experiments/three-way/stock-technic/four-arm`。
- 进入 `R8-publish-flat`：`QC_R8_PARENT="$(dirname "$PWD")" python -B run_r8.py test --reference /path/to/frozen/repo --stock-dir /path/to/exported/four-arm`。其余两目录的 SHA256SUMS 原样保留，脚本校验不提示真实夹力、拆装或任何上电放行。
