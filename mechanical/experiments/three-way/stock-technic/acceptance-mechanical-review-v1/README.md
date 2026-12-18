# v1 原厂机械见证审阅（全程 HOLD）

只读补充审阅，不替换冻结 v0，也不连接设备、网页动作或固件。先用原 v0 验两组独立 54 格及动作顺序，再对每步读取明确的双侧与实体限位见证。即使签包的结构、授权键、时钟和绑定均通过，仍不能从纸面证明具备真实机械防掉或实物解方。所有出口恒为 HOLD、physicalAccept=false、0 指令、0 实物贴纸提交。

## 隔离、仓内依赖和诊断

[实验分支原字节基线 9ac0a781a7f34b0bd9fe046e15f68468430b1df0](https://github.com/gonewx/quadcuber/commit/9ac0a781a7f34b0bd9fe046e15f68468430b1df0) 的 12 个可追溯文件见 baseline.json。清单保存仓相对路径、Git blob、SHA-256 和用途，加载器锁清单本身；审阅期校验 6 文件（v0/core/两套初态），完整验收另校验 6 个原测试、独立 oracle 及只读对照。无需复制或更改 v0、vendor、模型、CAD，亦不包含实际设备证据或活动私钥。只要这些字节未变，较新分支可使用同一检查；不用 Git 运行时，也不自动下载或降级。源码默认从本文件的仓布局找根，和启动目录无关。可显式指定批准的只读 repoRoot；历史 scratch 路径不受支持且不再是依赖。

缺仓根、缺文件、字节变化、清单改变及穿出仓根的路径分别 fail closed。返回 BASELINE_ROOT_UNAVAILABLE、BASELINE_FILE_MISSING、BASELINE_DIGEST_MISMATCH、BASELINE_DECLARATION_MISMATCH、BASELINE_FILE_OUTSIDE_REPO 等，以及可定位的 baselinePath（仓相对路径）；不容用“不带输入也通过”的默认。哈希按真实 checkout 字节核；若工具改变行尾或上游重写输入，需要改用已批准、哈希相符的基线。不要通过修改清单消除 HOLD。

## 验语义，而不是认定实机

- API：reviewV1(record, {repoRoot, policy, expectedPolicySha256})。record 含 schema=quadcuber-mechanical-review/v1、base=原 v0 bench_evidence 数据、mechanical.runs 两案。跟原事件一致的每步必含 contactBySide.left/right 和 hardLimits。
- 可信 policy 和预锁摘要由记录作者之外的审阅者独立提供。policy 固定完整会话、各 left/right/limit 的具体来源身份、互不相同的 Ed25519 公钥、各自非负时钟误差上界，及 layer/rigid 各自真正必需的硬限位 ID。不得从被审记录读取公钥或限位默认。若无法独立认证配置和采集源，继续 HOLD。
- 每包 body 的确切字段及规范签名见 reviewer.test.cjs：UTF-8 JSON，键排序、数组保序、无空白；签名为规范 Base64 的 64 字节 Ed25519。上下文摘要取完整 v0 context；事件摘要取 {runId,epoch,caseId,step}（包含动作、独立运动窗及事后扫描）。角色、真实限位 ID、原包 ID 与 SHA 不可跨案/侧复用，证据时间缩去误差后必须覆盖同一个完整事件窗，且不超出原 independent motion span。
- 唯一的正结果只是 SIGNED_EVIDENCE_CHAIN_ONLY_AWAITS_INDEPENDENT_PHYSICAL_REVIEW（mechanicalRecordStructurallyComplete=true）。即便由测试钥正常签，也没有验证传感器存在、现场输入不可代写、实体限位承载、双侧真接手、不掉方、真实 54 格或可运行。不要用这些字段替代实物或跨案拼装。

## 仓内复跑

从仓根，离线 Node 24.24 / Python 3.12（原独立 oracle）：

    d=mechanical/experiments/three-way/stock-technic/acceptance-mechanical-review-v1
    bash "$d/verify.sh"

也可以从任意目录用绝对路径调用该 verify.sh，或向其传入批准的 checkout 根。不需要 npm install、Git、浏览器或硬件；用仅含 12 份哈希声明依赖及本目录新源码、不含 .git 的独立裁剪树实测。全套覆盖 v1 22 + 可移植性 7、冻结原测试 23、移植的 17+30 原拒例语义。后者只合成记录，删除旧本地机械报告的身份依赖；其结果与原 scratch 版只比较行为，不宣称原 JSON 跨构型逐字相同。两组各解决22个数学层，仅作独立数字核对。旧 v0/原 17+30 文件未改。
