# T11B 8K 地球地表复审

状态：待人工视觉审核。基线 `86add18`，帧数据及索引摘要与重制前相同。

![12 帧拼图](contact_sheet.jpg)

[新旧同机位对比](comparison.jpg) · [地表 47](surface.png) · [海洋 215](ocean.png) · [双球 767](pair.png) · [接触区 863](contact.png)

## 素材与署名

Earth textures by [Solar System Scope](https://www.solarsystemscope.com/textures/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). JPEG copies via [DrSeedon/space-sim](https://github.com/DrSeedon/space-sim/tree/7cc4519413d1fb7f5649b3f8ddd65f0a0117347c/assets/textures). Adapted for 2earth with material mapping and simulated deformation.

使用仓库准备的 `daymap.jpg`、`specular.jpg` 和 `normal.jpg`，未改动素材；许可信息依据镜像声明，未向原站核验原件。`clouds.jpg` 未加载。本片合成纹理不是实时卫星照片，法线不代表实际地形几何。

## 控制变量与材质

- Blender 4.3.2，Cycles CPU，8 次采样，关闭降噪，输出 960×540；输入日间、反射及法线图各为 8192×4096。未增加云、大气、光源或曝光调整。
- 使用原 Geography 面角 UV、旋转及形变网格，保留 T10B 的相机和展示倍率。昼图为 sRGB；反射和法线图为 Non-Color、线性插值。U 周期采样、V 在极区夹紧。
- 反射图 R 通道经 smoothstep(0.2, 0.8) 产生水面权重 w。粗糙度为 `0.75−0.41w`，金属度为 0，IOR 为 1.33；Specular IOR Level 为 `0.30−0.12w`。切线法线强度为 `0.20×(1−w)`，不连接位移。
- 对照了 47 帧喜马拉雅区域的基础材质与法线结果；两球该区域切线与预期东向点积为 0.999932 / 0.999996，副切线与北向点积为 0.999410 / 0.999663。未反转绿色通道；该数值验证 UV 手性，不证明素材提供的法线是实测地形。
- 对比图中全图两侧采用相同缩放，局部使用相同坐标的 480×270 原像素裁切，未单侧锐化或调整曝光。107 帧仅拼图标记示意放大，原图无字。

## 性能与抽查

47、215、863 一批与其余九帧一批分别启动 Blender；每批 `daymap`、`specular`、`normal` 各加载一次，两球及同批帧共享。操作系统 wait4 记录的进程峰值 RSS 分别为 719304 KiB 和 737832 KiB；不等同于仅纹理占用。

| 帧 | 相对接触时间（秒） | 耗时（秒） |
|---:|---:|---:|
| 47 | -3709652.453 | 4.019 |
| 107 | -604800.000 | 3.464 |
| 215 | -86400.000 | 4.598 |
| 322 | -21600.000 | 1.757 |
| 432 | -7270.163 | 2.043 |
| 503 | -3600.000 | 2.866 |
| 575 | -2199.594 | 2.837 |
| 767 | -60.000 | 3.390 |
| 862 | -10.521 | 6.681 |
| 863 | -10.000 | 10.017 |
| 1007 | -5.000 | 9.619 |
| 1151 | 0.000 | 9.391 |

## 观察与限制

- 47 帧的大陆与岸线细节相较 T11 明显改善，未见旧版明显竖条；215 帧仍有柔和海面高光，周围保留蓝色层次。767 帧两个半球可辨。
- 863 帧右侧可见岸线和陆地层次、间隙清楚；左侧暗面海洋仍很暗，点样存在非零蓝色，暗部细节需人工判断。8K 纹理有限，特写不是无限分辨率，也未添加虚构微地形。
- 862→863 沿用已知机位切换，屏幕间隙会因放大显得变宽；越肩景深、切镜和末段节奏留待 T12 后复评，本卡未修改。
- 静帧与低采样纹理不能证明动画没有闪烁，也不能代替人工对真实感、法线方向及暗部可读性的审查。未运行 T12 或正式视频渲染。

## 自动验证

- `python3 -B tools/check_earth.py`：4 张素材 SHA-256 通过；`blender -b --factory-startup --python-exit-code 1 -P tools/check_earth.py`：4 张 8192×4096 图片解码及地标检查通过。
- `python3 -B -m unittest discover -s tests -p 'test_t11*.py' -v`：5/5 通过，覆盖两球复用、色彩空间、海陆遮罩、法线接线、UV 手性、缺失/损坏/尺寸错误、素材摘要失效、接触投影及乱序复现。
- `python3 -B tools/check.py`：8 个距离检查通过；`python3 -B -m unittest discover -s tests -v`：41/41 通过。
- `python3 -B tools/audit_frames.py A`：1152 帧通过；`frames.jsonl` SHA-256 为 `fe63170ffebb5b4131ac86201b272a864eaba06577e25fd0e4710d16ccb063aa`，与重制前一致。
