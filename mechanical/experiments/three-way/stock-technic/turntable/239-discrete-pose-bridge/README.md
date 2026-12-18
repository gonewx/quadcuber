# 单臂＋转台：239 件同版离散位姿桥接（未交付查看器）

从已经发布的 [239 件名义几何证据](../193-Z-following-double-stop/README.md) 重建 239 件／240 个绘制根；一个真实马达拆成定子与转子绘制，两者均不运动。保留四枚闭位销、八根实际带肩轴和原厂端罩。X 退让时新增 Z 轴端罩随 X 中间台走，不能把它固定在地基，也不能带着最上方 Z 滑件一起做 Z 平移。

仅输出 33 个名义提销位置（旧阶段仅查了对新增罩的碰撞）和 41 个实际 CAD 等距 X/Z 退让位置。没有连续插值、可跳发的指令、开位销保持、A 强制同步、真实魔方或载荷。脚本尚未接入渲染器，不等于可拖动 3D。位姿数据只用于下一步接入并验证浏览器。

    d=mechanical/experiments/three-way/stock-technic/turntable
    python -B "$d/239-discrete-pose-bridge/build.py" "$d/193-Z-following-double-stop" > /tmp/quad-239-discrete.json
    sha256sum /tmp/quad-239-discrete.json

期望 SHA-256：`b5cf453c20cf729498657ed8f330890df645c8097047bf103c6a2b3a14962a22`。只存脚本和说明，不上传 MPD、网格或生成数据。
