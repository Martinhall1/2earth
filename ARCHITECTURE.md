# 接口 v2｜实施规格

## A 环境与路径
Python 3 标准库计算，Blender 4.3 后台运行渲染脚本，FFmpeg 7 编码。所有命令在仓库根运行。默认 config/film.json 取 fps=24、preview=[960,540]、final=[1920,1080]、seed=42、shot_seconds=[6,6,12,24,14,14,14]。时长可调。所有阶段读取同一配置。默认帧数仅作回归夹具。源文件 UTF-8。将参数、代码版本或文件摘要、质量档和帧数据计入缓存键。build/ 下不同档位分目录。以下模块及命令均待对应卡实现。

## B 轨道与表面
tools/timeline.py 统一提供 R、M、MU、D0、elapsed(d)、speed(d)。SI 制，右手系，质心原点。sim.orbit.sample(elapsed_s) 返回 d_m、v_rel_m_s、两体 bodies。A/B 中心分别 −d/2、+d/2 在 X 轴上，均绕 +Z，初相 0、π/2，周期 86400 s。速度 v 为相对速率，单体各 v/2。保留连续弧度，忽略未知扭矩，不能声称发生锁定。

sim.shape.at(elapsed_s) 在轨道结果增加世界轴半径及非对称项。10R 外 q=0.608(R/d)³，内侧用 dq/dt=(0.608(R/d)³−q)/806 示意延迟。a=R(1+q)，b=c=R/√(1+q)。可复现的非对称示意用 u 为未拉伸单位球面朝向对方的方向余弦，先沿局部朝向将轴坐标变成 a[u+s(5u³−3u)/2]，横向沿用 b、c。s=q(R/d)×clamp((10R−d)/(5R),0,1)。因该三阶项使截面体积积分的一阶修正为零，仍须核验体积；此处仅作轮廓示意，严禁作为质心动力学输入。轴尖距离为 a(1+s) 与 a(1−s)。材质随自转，形变方向固定。sim.contact.solve() 返回首次近端间隙为零的 elapsed_s。绝不外推至 d<2R。

## C 时间与交换格式
edit.export 只调用 sim，不引用 bpy。python3 -m edit.export --stage A/B/C（选其一）生成 build/frames.jsonl 及 build/index.json。每行一个对象，字段见 [初始帧](docs/frame.json)。version=2，禁止 NaN。frame 从 0 开始，shot 为 S1–S7，phase 为 approach、impact、rebound、remnant，basis 为 analytic、approx、illustration（三者取最保守）。bodies 含一或两体，xyz_m 和 axes_m 为三元数组，skew 为上文 s。effects 的 glow、vapor、ejecta 均为 0–1 示意权重，不代表温度或质量。角度 spin_rad 连续。

帧数 Nᵢ=round(fps×shot_seconds[i])，每段帧数下限见 §F。首段取含首尾 N₁ 个样本，后段取 Nᵢ+1 个样本丢弃首个，边界归前段。t_s 为自示意岩石接触起的物理秒数。t_s≤0 存放轨道字段，remaining_ref_s=elapsed(2R)−elapsed_s。t_s>0 三个字段 d_m、v_rel_m_s、remaining_ref_s 均为 null。默认第 1151 帧唯一接触，第 1152 帧严格为正。后续阶段保留全部历史帧。改时长后重算索引。

## D 碰撞示意关键点
sim.impact.sample(t_s,contact_state) 自接触状态连续采样。下表为动画控制值，非论文测量。位置为每侧中心到原点的距离，a₀ 为接触时的近端距离。相邻节点对距离用单调三次插值，转折处导数置零，起始斜率 −v/2。其余量平滑插值。震荡幅度衰减。前两体保持镜像，避免相穿后交换身份。

|t_s|中心距原点|画面|glow / vapor / ejecta|
|---:|---|---|---|
|0|a₀|复用接触网格|0 / 0.15 / 0|
|60|a₀−300 km|局部热斑和侧向喷流|0.6 / 0.4 / 0.2|
|600|0.45R|压缩、横向膨胀|1 / 0.9 / 1|
|1200|0.20R|主轮廓连成一体|0.85 / 1 / 0.8|
|3600|0.35R|第一次回弹|0.75 / 0.8 / 0.6|
|14400|0|融合完成|0.65 / 0.5 / 0.35|
|172800|0|熔融主体与回落尾迹|0.40 / 0.25 / 0.08|

两体轴长从接触值平滑过渡到末端均为 2^(1/3)R，skew 衰减至零。用隐式并集和逐步增强的平滑连接，按合并网格体积修正整体尺度至约两球体积，避免突然缩水。接触后淡出原地表，碰撞侧先露出熔融地幔。地壳只画可见表面，金属核作为内部质量，不直接发光。无逐层应力解。喷射为无质量示踪，保留总记账 2M。t_s=14400 仍为两个重合逻辑体，之后为 C，沿用 A 的相位；在 0–14400 s 内将角速度从 24 h 周期线性过渡至约 38 h 周期并积分。此为等密度合并分支，无冷却完成或卫星形成预言。

## E 渲染与交付
blender -b -t 4 --python-exit-code 1 -P render/main.py -- --frames 0,48 --profile preview。支持 --all 或 --frames 二选一。输出 build/{profile}/png/000000.png 等。render 只读取行数据及可选同帧粒子缓存，不推进轨道。sim.debris 输出 build/debris/{frame:06d}.json，元素含 id、xyz_m、velocity_m_s、bound。未启用时允许缺省，启用后缺帧报错。FFmpeg 输入帧率来自配置。图像、字幕、旁白稿独立，禁止假定已有录音。

## F 跨卡交接

- 配置从 [默认样例](docs/film.example.json) 复制。所有分段边界用累计帧数，区间左闭右开。S4 至少 13 帧，S5/S6 至少 3 帧，其余至少 2 帧。帧版本仍为 2。
- S1–S4 对应 approach，basis=approx。S5 对应 impact，S6 对应 rebound，S7 对应 remnant，后三段 basis=illustration。A/B 顺序保持到 S6 结束，S7 仅 C。零秒属于 S4。S5 起不显示球心距离。残体旋转参数属于示意。
- build/index.json 为对象，键 version=2、stage、fps、frames_sha256、shots、meta。shots 如 {"S1":[0,144]}，只列已导出段。meta 是按帧号排列的数组，每项如 {"frame":0,"rate":123.0,"blur":true}，此处数值仅举例。rate 为物理秒/视频秒。frames_sha256 对 frames.jsonl 原始字节计算。导出 JSONL 要求按键排序、无空行、每行含 LF，禁止时间戳。A→B→C 追加时，历史行逐字节不变。
- 每个 PNG 同目录写同名 .json。字段 frame、profile、width、height、row_sha256、png_sha256、recipe_sha256。行摘要包含 LF。recipe 对配置、实际渲染源文件与素材的相对路径和内容、后端、采样、粒子开关及当前帧粒子内容做 SHA256，按路径排序。编码时逐帧重算并验证。若源代码改变导致缓存失效，先用代表帧确认，再按需重渲；不能改写旧摘要冒充命中。
- T09、T16、T22 用下列命令验证。副本在导出下一阶段前保存。前缀检查适用于相同配置。改帧率时用 --config 指定新配置并重建全部阶段。

    python3 -B tools/audit_frames.py A
    cp build/frames.jsonl build/A.jsonl
    python3 -m edit.export --stage B
    python3 -B tools/audit_frames.py B --prefix build/A.jsonl
    cp build/frames.jsonl build/B.jsonl
    python3 -m edit.export --stage C
    python3 -B tools/audit_frames.py C --prefix build/B.jsonl

失败定位：帧数与边界回查 clock；字段错误回查 schema 与组装；历史变化先比较配置与序列化，再查物理采样；图像缺帧回查 Blender 日志。禁止在下游补假帧或移动接触点。脚本验证接口和关键不变量，不能证明画面或材料模型正确。

## G 章节提示与接触时钟

edit/shots.json 的 anchors 每项为镜头内采样间隔占比及相对接触的物理秒。首镜含释放帧。默认前四镜 6、6、12、24 秒。最后一分钟前按剩余时间对数插值，之后线性分配至 −10 和 0。缩短镜头时若节点挤到同帧，保留切镜边界，不伪造时间。默认第 767、863、1151 帧分别为 −60、−10、0 秒。18 秒气雾窗口独立于慢放。旧缓存需重新导出。

edit.cues.cues(rows,fps) 生成 index.meta[i].cue。null 表示无图注。chapter 含 text、source（章节起始帧），碰撞前附 km、km_s 快照。countdown 含 text、source、slow，用 ceil(−t_s) 生成分秒，接触帧隐藏。不得用 remaining_ref_s 或片长反推。慢放标识按实际 rate<1 判断，自定义时长下 slow 只表示末十秒强调区。T13 在编码阶段按原帧号合成，T25/T26 复用。变更配置后重新生成，禁止硬编码帧号。

T10B 起 PNG 旁车增加 scale_mode 和 display_scale，计入缓存摘要。仅示意镜头允许渲染层等比放大双球，物理层和倒计时保持原值。详见 VISUAL.md。
