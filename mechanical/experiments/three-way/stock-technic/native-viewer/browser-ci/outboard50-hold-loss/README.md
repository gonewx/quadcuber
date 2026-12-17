**原外置50 viewer 可重建，+31.75 mm 红根可按 c741 真源逐字重导；仓内没有全量原生审计 proof，故官方 opt-in 尚未开启，普通 viewer 完全不改。**

## 离线仓内检查

在已有授权完整历史的 gonewx/quadcuber 克隆上，Python 3、NumPy、Node.js 已就绪时运行；不会下载、改 Git、应用网页或保留生成品：

    sha256sum -c SHA256SUMS
    python -B repo-replay.py --repo /path/to/quadcuber

默认只接受固定 c741b8e8625186a91c50bd043119a9c4a0ce0702 Git 树 de09761e5d64b8a393abfce9527c170d86bed9d2，逐一核验22个同仓源码与数值 blob；原厂资源只用 dd9887f89cb694b91a218a5c93368be3f4a5aa34 的4个原仓库 blob。它仅重建转台入口，不需要单掌、R8几何输入，也不从其他方案取素材。仓库已有更晚提交不是切换入口的理由。

已实际用22个和 GitHub 锁定 blob 逐字匹配的显式 c741 源副本、加本地 dd9887 真 Git 对象复跑。本机不具 c741 本地 Git 对象，默认读该对象的路径未在本机跑通；完整历史中的默认入口不应被描述成已验。若确有已授权的原 c741 完整所需路径副本且没有本地 c741 对象，可显式传入下方选项，不能把随手拷贝或同名文件当相同版本：

    python -B repo-replay.py --repo /path/to/quadcuber --c741-source-copy /path/to/authorized-exact-c741-tree

## 三件不同的事

1. **旧 viewer 正证。** c741 原正常四姿、独立 +40.25 撞销、无肩轴五红图保持原SHA 542eccf0a845157cf4456935dbb09e9e576dc80b59a1b613360e639a62e0bc6c。Node 实跑已有内联 JS、Three CPU 和 DOM/WebGL边界桩，不是实际浏览器。补丁不开开关时逐字复制此旧产物。
2. **仓源能重导红参考，但不能把它当作运行。** 用锁定的 outboard50 固定34／活动16、原四姿编译器，以及仓中 85a9bbe6… 的原±15°失保持数值，从原 +34 只改16个活动件同向 Y，精确重导 refs-only 红根 SHA 733461db8ece9c192944a24709df455e6a1f658a0ace66f07fc42dac5b0cbd00；脚本不附、不复制任何资源或几何定义。此步是同版定位重导，不是重新跑原几何严格相交或证明真实下落。+31.75是0.25 mm格点首采样，+32接触不具余量。
3. **仓源不能启用候选。** c741 真树递归4180项完整；未发现该精确红MPD、全量数字审计JSON或其旧全网格复算脚本的确切 Git blob（见源锁）。只读仓源会实际触发“缺全量审计，拒绝构建且无输出”的测试；不能以已跟踪的横梁报告、数值摘录或另一个90°台架冒充这份原生审计。

## 仅额外获得完整原生 proof 后的本地 opt-in 测试

    python -B repo-replay.py --repo /path/to/quadcuber --verify-local-opt-in --native-proof /authorized/location/external50-hold-loss-proof.json

如采用已验证源副本再加前述 --c741-source-copy。仅接受已授权、实际的原 full proof，SHA 4af456dde1741ac4604dedeecda50b5c57cc131a90834023db4df345c803ec71；不会从仓记录合成或补齐。这一额外测试仍使用**同一次 c741 原源重建的旧页面和真红参考**，而非某台机器上预先生成的网页。完成后自动清理两个临时候选。默认仍无红页。仅使用本地正常浏览器安全设置，不发布生成页或未经确认许可的旧原厂闭包。

显式 opt-in 的 UI 补丁只加独立红查验：实际显示准确+34且根、部件闭包、索引都核过 SHA 才开，普通 Next 不进入；没有接线或实体保持。Node 的错误根、资源、MPD、索引和摘要拒绝不能当成真实 Chromium、WebGL、触控或实机已验。
