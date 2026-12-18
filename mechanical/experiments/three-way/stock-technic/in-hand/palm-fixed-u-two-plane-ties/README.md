# 真单手固定 U：两层直梁跨接仍碰原下套（HOLD）

只算固定工位下套到原掌的反扭矩回路，不引入48 mm换握齿条，不改四根中心柱。上一轮原厂孔心对照发现固定掌的最近一对 Y 孔横向错 16 mm、沿 Y 差 24 mm。这里在实际最近的每角两根 32523 原厂三孔梁中尝试桥接；上梁 Y−32、下梁 Y−40，覆盖该16 mm错位。两个原部件仍完整在原位，不改孔，不将候选用来移开其他件。

四角在侧杯处于原位时均找到真实原厂三角交线；侧杯全沿原直线撤到 48 mm 后，四角的上梁仍各自穿原下套的 32123a 半轴套。例如正 X 正 Z，[34.0667,−28.8,33.1440]。这不是简单的套轴分面争议：候选梁在原下套的既有止挡件位置。不能为了装新梁直接删原半轴套，否则原下套保持条件也被改掉。

只排除这一个最近孔位的双层直梁堆；没有声明所有错层连接不可行。没有验证原厂销的相位、力路或更远的静架。下一选择应避开原下套带轴套的角孔，另外找中间孔及两级不同平面；仍完全不做真上电／卸柱。

```sh
d=mechanical/experiments/three-way/stock-technic/in-hand
python -B "$d/palm-fixed-u-two-plane-ties/ties.py" /path/to/frozen-c5835d \
  "$d/palm-64781-slide-sweep/extract.cjs" "$d/palm-64781-stock-bearing-pair/bearings.py" \
  | cmp - "$d/palm-fixed-u-two-plane-ties/report.json"
```
