# 四臂原厂 OUT8：裸支承可继续验证，整机未放行

- [详细结论与复算步骤](S1-G24-RK-P2-AND-OUT8-HOLD.md)。
- [LDraw 3D 四个实际快照](s1-g24-rk-out8-mounted-trials.mpd) 与 [对应 BOM](s1-g24-rk-out8-bom.csv)。快照包含已拒绝的夹口位置，用于看干涉，不是搭建或运行说明。
- [源文件与原始验证数据](out8-source-and-raw-evidence.zip) 同在仓库。为复算，将此包内容解压到此提交的 `four-arm/recovery` 的独立副本，与现有 R2/RK 基础数据同级，不写改原设计。按包里的固定提交独立准备原始机械模型，再运行文档命令；`sha256sum -c OUT8-SHA256SUMS.txt` 验证35项冻结输入。
- 仅用原厂 Technic；所有动作仍为几何证据。没有把小于0.003 mm的首个正值或空载快照写成实机通过。

本次 OUT8 的 9 项门槛独立可跑。若还要一起运行旧 R2/RK 回归，请同级解压[旧 R2 六个回归输入](r2-regression-prerequisites.zip)并核对 `R2-REGRESSION-SHA256SUMS.txt`。共24项：`python -m unittest -q test_s1_g24_r2 test_s1_g24_rk test_s1_g24_r2_port_and_rk test_s1_g24_rk_out8`。
