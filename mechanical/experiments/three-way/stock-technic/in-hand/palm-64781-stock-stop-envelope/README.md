# 真单手：原厂 32316 可作轴套端挡，但还没接到机架（HOLD）

针对两个 3705 穿轴与四个 32123a 半轴套，使用两根原厂 32316 五孔厚梁作为端挡。梁必须贴住半轴套的外侧，且两根穿轴的外伸段正好对准厚梁自带的孔；这样轴有位置可伸入，半轴套不能随轴穿过端挡。无定制件，不改原机架。

在两个齿轮轴高共试 48 个位置，12 个通过名义安装外廓筛选。优先留 **Z104 下侧挡梁**：与齿条扫掠外廓分隔 8.4 mm，与最近原件分隔 4.0 mm；同样作用的 Z96 下挡只剩 0.4 mm，不作为优先样件。上侧挡梁与邻近原侧杯的最小名义分隔约 0.65–0.70 mm。

暂不能宣称防脱完成：下梁中心 Y−60，上梁中心 Y−26 或 −25.9，分别离现有整 8 mm Y 坐标基准 4.0、2.0 或 1.9 mm。需要另找真实可安装的原厂连接与受力路径，把两根挡梁固定到机架；还没验证装配路径、轴孔配合或变形。0.65 mm 不是实物公差。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-64781-stock-stop-envelope/stops.py" . "$d/palm-64781-slide-sweep/extract.cjs" \
  "$d/palm-64781-stock-bearing-pair/bearings.py" | cmp - "$d/palm-64781-stock-stop-envelope/report.json"
```
