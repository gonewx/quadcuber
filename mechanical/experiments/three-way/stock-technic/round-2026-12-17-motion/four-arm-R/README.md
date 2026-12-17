# 四臂：原装 R 两个不同失效，不代实机

起始根固定为 [dd9887f 的四臂生成器](https://github.com/gonewx/quadcuber/blob/dd9887f89cb694b91a218a5c93368be3f4a5aa34/mechanical/experiments/three-way/four-arm/build.py)，按原四臂模型提取 167 件 R 原装真实实体，工程坐标 U=+X（R向外）、V=+Y（下）、W=+Z。轨迹判定在 R 保持时 W±邻层扫过与 R 自身活动转层两个互不替代的工况进行；不是把两者叠成一次真实转动。两胎同样起点、相同邻层距离的 A/B 中，B 在自身转层有 0.195729 mm 名义分离；D 中反过来，驻停硬叉跨邻层，但**另外试的**自身转动保留名义胎面点。都不是实际持力、止退或工作概率。

[7工况报告](stock-original-R-offset-vs-contact-regression.json) 冻结源脚本 `stock_original_R_offset_vs_contact_regression.py` SHA-256 `2620859cb6b282158c17eaa44cae53fc14131726615b96bcd11cfbaf32db21c5`，其复算需隔离的上述完整根、原装R网格加载链（`stock_original_R_layer_motion_gate`、`stock_near_hard_twin_stop_r` 及递归依赖）、冷冻驻停报告和加载环境，并按JSON三条来源指纹校验（原始EV3空载归档仅作背景）。这里没有那些实验和原件网格，`verify_records.py` 只核冻结报告身份与关键主张。实物缺同版同帧真正层缝、机械与方独立角、轮胎真实间隙和保持矩，留空不触机。
