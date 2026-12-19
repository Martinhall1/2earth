# T12 大气与固定侧光

状态：独立复审通过（gpt-6.3-astra high），准入 T13。变更基线 `b63db0b4ee7d6f70aea159e3a6b598253dbf4159`。

规划摘要：锁曝光和世界侧光；先 47/863 开关云，检查云隙与暗侧轮廓，再补九帧、两组对比及三张原图。保护地表接触和显示倍率，blur/vapor 仅消费既有数据；专项和公共回归通过后交独立 reviewer 核查。

接口决策：四参数 `scene.build(row,meta,cfg,profile)` 保留 T11B 无云基线；`scene.build` 以 `mode=None` 区分四参数 T11B 基线；显式第五参数机位启用 T12，主入口建场调用保持原样。未修改旧测试、机位、轨道、形变、时钟或素材。主入口缓存新增 look.py 和 clouds.jpg 摘要。另验证同一进程 T12→T11B→T12：基线恢复非节点 World 和 Daymap 直连，回到 T12 则重新绑定纹理平均，避免状态残留。

## 方法与证据

Blender 4.3.2，Cycles CPU，8 samples，关闭降噪，seed=42，960×540。AgX、曝光 0、gamma 1 跨镜头不变。太阳位置固定 (-4,-6,8)，能量 2.5；摄像机射线看到近黑背景，环境补光独立设置。T11B 的海陆遮罩、粗糙度、法线和太阳方向保留。

云采用既有 clouds.jpg Non-Color 红通道，覆盖阈值 0.27–0.85、最高不透明度 0.64（blur）/0.72。共享原 Geography UV 及形变网格副本；云壳只在 YZ 方向增加 0.08%，大气 0.15%，X 坐标不变，避免提前推进接触尖端。显示放大后复制已缩放网格，两层与地表共享 display_scale。地表不发光，薄大气用受光漫反射并限制边缘权重，没有全圈自发光。压缩气雾只增加世界 X=0 附近表皮的薄雾，由行数据 vapor 驱动，不在间隙创建体积。超速 blur 使地表纹理与固定色混合 12%，并降低云覆盖，不重算旋转或时钟。

素材署名沿用 [assets/earth/README.md](../../assets/earth/README.md)。实际打开过云素材缩图（build/T12/cloud-source.jpg）及 T11B 原图。

- [九帧拼图](contact_sheet.jpg)
- [T11B→T12 同帧对比](comparison.jpg)：逐行 47、503、863，左旧右新，同缩放，无单侧调色。
- [固定曝光关云→开云对比](cloud_toggle.jpg)：逐行 47、863，除云层外参数相同。
- [47 原图](surface.png)、[767 原图](pair.png)、[863 原图](contact.png)：无字、960×540。

基线原图与旁车：build/T12/baseline/，来自修改前现有 T11B 缓存，包含 503 原图，未从拼图放大。最终九帧及旁车保存 build/T12/final/，云关闭原图 build/T12/cloud_off/。首轮 trial.log/nine.log 用于诊断；局部气雾实现补强后重新渲染全部九帧，以 revision1/render.log 与当前源码配方为准。云关闭亦重渲，revision1/cloud-toggle.log 为最终日志。

## 命令与记录

快照：`/tmp/2earth-T12-audit/state.json`。最初尝试 build 内快照被 guard 拒绝，随后在任何源码改动前改用仓库外路径。build/T12/ 保留预检、导出、审计、专项、公共回归、渲染、缓存核对和范围检查日志。临时脚本亦在 build/T12/，不交付为源码。

```
python3 -B tools/guard.py check
python3 -B tools/guard.py begin T12 /tmp/2earth-T12-audit/state.json
python3 tools/preflight.py
python3 -m edit.export --stage A
python3 -B tools/audit_frames.py A
blender -b -t 4 --python-exit-code 1 -P render/main.py -- --frames 47,863 --profile preview
blender -b -t 4 --python-exit-code 1 -P render/main.py -- --frames 47,107,215,503,767,862,863,1007,1151 --profile preview
blender -b -t 4 --python-exit-code 1 -P build/T12/toggle.py
python3 -B -m unittest discover -s tests -p test_t12.py -v
python3 -B tools/check.py
python3 -B -m unittest discover -s tests -v
PYTHONPATH=. python3 build/T12/validate.py
```

预检通过，中文字体实际可加载 Noto Sans CJK SC（路径 build/T12/font.txt）；fontconfig 缓存不可写警告不阻止字体渲染。A 导出/审计 1152 帧通过，帧数据 SHA-256 `fe63170ffebb5b4131ac86201b272a864eaba06577e25fd0e4710d16ccb063aa` 未变。磁盘可用约 60 GiB。本卡只渲指定静帧及对照，不扩大到视频。

## 观察与机位复评

初拍 47：云隙保留非洲轮廓、红海和阿拉伯半岛；未遮满大陆。初拍 863：左暗海仍可辨识，与近黑背景有色差；两侧弧线和中间间隙清楚。CPU 8 样本下暗海与云存在噪点，手机缩图较不显著。所有观察属于静帧，不代表动态无闪烁。

机位建议仅记录：503 越肩前景仍偏窄；862→863 已有镜头放大令屏幕间隙扩大，是否像突然分离需在 T13/T14 动态复评；最后 12 秒的节奏需看连续片段。本卡不改相机或剪辑时钟。

公共回归 43/43 通过（304.865 秒，regression.log），日志尾部的模拟编码器 FAIL 属于 test_encoder_unavailable 预期失败边界，实际工具链预检通过。专项最终复跑结果、画面观察与逐帧成本在下方收尾记录。基线恢复修复前缓存因源码变更被 validate.py 正确拒绝（stale-recipe-diagnostic.log），已重新渲染，不能复用这些旧摘要。独立 reviewer 结论另补。当前不声称人工批准，未开始 T13。

## 自测收尾

已实际打开最终九帧拼图、T11B/T12 对比、47/863 开关云对比以及三张交付原图，并额外查看 1151 原图和 384×216 的 863 缩图（build/T12/phone-863.png）。47 非洲、红海、阿拉伯半岛仍能从云隙识别；107 远景两球的云和大气随展示倍率保持贴合；215 海面柔反光保留，未出现白色过曝热斑；503 越肩前景沿用原构图；767 两球固定左上侧光一致。862、863、1007 间隙未被云壳或气雾桥接；863 手机缩图中两侧弧线及黑色间隙仍可辨。1151 地表几何按原数据接触，接缝受暗侧阴影影响仍偏黑，没有增加爆闪或热斑。

未看到明显贴图漂移、反转、厚蓝自发光圈或云层掩满 47 大陆。低采样在 863/1007/1151 暗部和云层有可见噪点，已保留原图供独立判断；本卡只做静帧，动态闪烁、旋向连续性及切镜节奏留待 T13/T14。

最终专项 2/2 通过（22.802 秒，special-final.log），增加的状态切换边界已通过。公共回归 43/43、数值 8 距离、A 数据审计 1152 帧通过。revision1/cache.log 对最终九帧逐项核实 PNG 摘要、行摘要、当前配方与 display_scale，9/9 通过。以下成本包含建场与渲染；并发测试期间测量，不能直接视为全片吞吐。

|帧|耗时（秒）|
|---:|---:|
|47|8.008|
|107|3.227|
|215|11.846|
|503|6.586|
|767|10.101|
|862|20.039|
|863|26.935|
|1007|31.995|
|1151|29.149|

九帧总成本 147.886 秒，平均 16.432 秒；九张 PNG 合计 7.12 MiB。最终渲染日志 revision1/render.log、关云日志 revision1/cloud-toggle.log。源码在基线恢复修复后冻结，最终全部重渲。

未提交、未推送、未更新为通过，等待独立 reviewer 复核。

## 独立验收第一轮返修

独立验收退回 main.py 建场调用的额外修改：任务卡只允许新增 look.py/clouds.jpg 缓存摘要。已恢复原建场调用，T12 由 scene.build 的显式 mode 路径启用，省略 mode 保留 T11B。专项覆盖两条入口及同进程往返；源码冻结后重新执行公共回归、专项、审计、九帧及云开关对照。下列第一轮返修日志与产物为准。

返修自测完成：专项 2/2（11.180 秒），公共回归 43/43（228.618 秒），8 距离检查与 A 审计 1152 帧全部通过；日志见 build/T12/revision1/{special,regression,check,audit}.log。完整九帧和两张关云原图按当前源码重渲，最终源帧仍为 build/T12/final/，关云帧 build/T12/cloud_off/。revision1/cache.log 对 PNG、行、当前配方和倍率核验 9/9 通过。与 revision1/prior/ 保存的返修前原图逐像素比较：九帧 RGBA 完全相同、原始行摘要不变、九帧配方均已刷新；两张关云原图亦逐像素相同（revision1/pixel-compare.log）。early-compare.log 是合成复制结束前提前比较，因当时仍为旧配方而触发断言；待后台结束后完整重跑通过，未修改摘要规避核验。

返修后的九帧拼图、两组对比和三张原图已再次实际打开，观察结论不变。仅修复入口范围与基线兼容路径，没有改变画面。进度仍为进行中，等待独立 reviewer 复核；未提交或推送。原快照继续沿用 /tmp/2earth-T12-audit/state.json。

## 独立复审结论

独立 reviewer：gpt-6.3-astra high。首轮退回 main.py 超出“只补缓存摘要”的修改已修复；复审通过，无剩余阻塞。原构图问题和动态验证仍按批次留待 T13/T14。early-compare.log 的提前比较已在后台结束后通过最终重验修复，未改写旧摘要。

revision1 九帧最新成本为 **147.886 秒，平均 16.432 秒**，逐帧表见上方已更新表格。旧日志 final-render.log 及前轮 117.632 秒测量仅为历史诊断；本次验收以 revision1/render.log、revision1/cache.log、revision1/pixel-compare.log 为准。三图原件及九帧像素与返修前一致。
