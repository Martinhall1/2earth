# 双地球科普片｜任务索引 v2

目标是用代码生成写实远景纪录片。v2 替代原 12 张大卡，旧编号不再适用。当前已交付规划与轨道研究，视频任务仍待实现。按表顺序执行 A 接近、B 碰撞、C 重组与成片。N 为独立可选增强。

## 复制给执行模型

> 阅读 AGENTS.md，执行 v2 的 T01。只读当前卡指定的资料和必要依赖，先做范围快照，再按卡实现、验收、更新自己的进度行并复查范围。交付实测证据后停止。不要擅自进入下一卡。

替换编号即可复用。查看 [进度](PROGRESS.md)、[接口](ARCHITECTURE.md)、[画面规范](VISUAL.md)、[研究](docs/physics.md)。执行 python3 -B tools/guard.py check 核对索引与进度。T14、T21、T25 是阶段评审点。评审以实际查看、记录结论为准。默认 90 秒可调整，帧数验收随配置换算。

|阶段|任务|依赖|
|---|---|---|
|A|[T01 环境预检](tasks/T01.md)|无|
|A|[T02 可调配置](tasks/T02.md)|T01|
|A|[T03 双体轨道](tasks/T03.md)|T02|
|A|[T04 同向自转](tasks/T04.md)|T03|
|A|[T05 潮汐与非对称轮廓](tasks/T05.md)|T04|
|A|[T06 首次接触](tasks/T06.md)|T05|
|A|[T07 帧数据校验](tasks/T07.md)|T06|
|A|[T08 剪辑时钟](tasks/T08.md)|T07|
|A|[T09 导出接近段](tasks/T09.md)|T08|
|A|[T10 灰模与相机](tasks/T10.md)|T09|
|A|[T11 表面与大陆](tasks/T11.md)|T10|
|A|[T12 大气和光照](tasks/T12.md)|T11|
|A|[T13 接近短片](tasks/T13.md)|T12|
|A|[T14 接近样片评审](tasks/T14.md)|T13|
|B|[T15 碰撞关键状态](tasks/T15.md)|T14|
|B|[T16 碰撞时钟与交接](tasks/T16.md)|T15|
|B|[T17 融合网格](tasks/T17.md)|T16|
|B|[T18 冲击和熔融](tasks/T18.md)|T17|
|B|[T19 抛射轨迹](tasks/T19.md)|T18|
|B|[T20 粒子缓存与画面](tasks/T20.md)|T19|
|B|[T21 碰撞片段评审](tasks/T21.md)|T20|
|C|[T22 新天体状态](tasks/T22.md)|T21|
|C|[T23 余热与融合镜头](tasks/T23.md)|T22|
|C|[T24 解说稿和字幕](tasks/T24.md)|T23|
|C|[T25 全片低清评审](tasks/T25.md)|T24|
|C|[T26 高清编码器](tasks/T26.md)|T25|
|C|[T27 最终交付与复现](tasks/T27.md)|T26|
|N|[N01 可选动态岸线](tasks/N01.md)|T14|
