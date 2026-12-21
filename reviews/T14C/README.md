# T14C｜六张静帧试拍

状态：真实 Blender 静帧与执行者读图完成；独立 Astra 审图待开展，等待用户选择。T14 保持待审，未修改主线、PROGRESS、T14/T14B，未启动 T15。

[按编号排列的拼图](contact_sheet.jpg) · [形变 ×1/×3/×5 对照](shape.jpg) · [同机位接缝三联图](seam.jpg)

原图：[01 潮汐](01_tide.png) · [02 仰视](02_sky.png) · [03 海岸](03_coast.png) · [04 气雾](04_air.png) · [05 全景](05_wide.png) · [06 接触](06_touch.png)

实现：Sol；独立审图：Astra（待审）。开工基线 090d25a，工作树干净；实际打开 d20e7a9 的 T14B 拼图作视觉对照。仅新增两份实现、专项测试与本目录规定交付物。中间图、原生 Cycles 日志和 JSON 均在 build/story/T14C/。

六张原图均为 Blender 4.3.2 / Cycles CPU / 24 samples / 4 线程 / 不降噪 / 960×540 新渲染无字 PNG。shape 与 seam 为同管线 480×270 / 16 samples 新渲染，再用 FFmpeg 排列与标注；无动画渲染、旧图替代、二维球体拉伸或接触爆闪。先完成 02/06 的 480×270 草图并实看，再检查其余草图，最后高清逐张实看。

## 源状态、机位与证据

所有输入来自 compile_story 的实际状态副本；仅展示自转使用现有 display_spin_a_rad，B 保持 +π/2 相位。状态摘要、机位坐标、旋转、真实视场、倍率、图像和日志 SHA-256 完整保存在文末机器可读记录。太空长度以 R 计，地表长度以 km 计。

|原图|源帧 / 模拟秒|机位与取景|倍率|耗时秒|
|---|---|---|---:|---:|
|01_tide|592 / -158.333333333|正交 W=5.25R；相机 (0.0, -12.0, 0.0)|1|11.724|
|02_sky|816 / -30.000000000|透视水平视场 74.0°；相机 (0.65, -0.8, 0.105) km|1|26.482|
|03_coast|1015 / -7.994791667|透视水平视场 86.0°；相机 (0.65, -0.8, 0.032) km|1|26.194|
|04_air|1152 / -3.000000000|正交 W=0.80R；相机 (0.0, -12.0, 0.0)|1|22.513|
|05_wide|1296 / -1.000000000|正交 W=5.05R；相机 (0.0, -12.0, 0.9)|1|12.426|
|06_touch|1439 / 0.000000000|正交 W=1.25R；相机 (0.0, -12.0, 0.0)|1|12.944|

02 保留旧观测点的当地法线 (0.69396055, -0.72001302, 0)，先调整焦距与光轴。球心方向给出仰角 17.357169°；球形参考视直径 76.866222°。实际畸变网格的水平视直径 80.594583°、垂直仰角范围 -22.278353° 到 55.248434°；实际水平视场 74°。B 的网格、距离与方向均按模拟放置，未缩小贴在地平线上。03 使用同一海岸，视高由 105m 降至 32m，水平视场 86°。

01 从 tides 倒序选择 ×5 仍有可分辨正间隙的最后状态，三版同时间、机位与球心。每个顶点为“未形变球面顶点 + 倍率 × (物理顶点 − 球面顶点)”，不是整体放大。主图采用 ×1；×3/×5 仅供形变强度选型。

|示意倍率|物理几何间隙 R|480px 网格投影间隙 px|
|---:|---:|---:|
|×1|0.285524071841|26.105058|
|×3|0.165901654773|15.168151|
|×5|0.046279237705|4.231245|

05 两个完整轮廓保持真实球心距；960px 下网格投影间隙仅 0.359480px，低于一像素，因此原图视觉上接近相贴。没有拉远球心伪造黑缝。

06 与 seam 始终固定正侧方相机 (0,−12R,0)、W=1.25R，以两侧曲率、海陆纹理和接触点建立空间。三联图选最接近 −0.11、−0.10、0 秒的真实源帧，不插造新状态。

|目标秒|源帧|实际模拟秒|480px 网格投影间隙 px|
|---:|---:|---:|---:|
|-0.11|1391|-0.109375000|0.079453315050|
|-0.10|1392|-0.100000000|0.072643183406|
|0.00|1439|0.000000000|0.000000003238|

投影间隙严格不增大；0 秒物理模型接触残差 0.000053723m，低于 1mm 验证界。三个时刻的几何缝宽均低于低清像素，三联图不能肉眼证明最后 0.1 秒的变化，更不能证明动态流畅。旧版 119→120 的 8→37px 换画宽跳缝没有在此固定机位重现；未来仍须连续短镜头验证运镜与切点。

## 实际读图与示意项

执行者逐张打开六张 960×540 原图，并查看 shape、seam、contact_sheet；未以文件存在或亮度检测代替视觉判断。

|图|实际观察|保留限制|
|---|---|---|
|01|双球完整，海陆与云纹可辨，中央正间隙清楚；真实形变较轻。|放大倍率留给用户选择。|
|02|巨大的另一颗地球弧面越出画面，保留云带、左侧岸崖、礁石与海平线。|地表比例与海岸细节为概念场景。|
|03|降低视点后近处波面与白沫更突出，岸线从左下退向远处，海平线有薄雾。|波形与泡沫带仍偏规则；不宣称真实浪高。|
|04|太空侧面的两道弧面有大陆纹理与暗部层次，中央间隙保留。|表面附着示意气雾很薄，未作气体动力学验证。|
|05|双球完整入画，明暗分界、云纹和轮廓可辨。|间隙小于一像素。|
|06|两侧曲率及地标可辨，中央首次相接，上下仍有负空间。|不能从静帧推断接触运动连续性。|

全部示意项：现有上限 24°/展示秒的自转；shape 的 ×3/×5 顶点偏差；三维岸崖、礁石、波面、泡沫、云海扰动、海面远雾；04 的表面附着薄气雾；04/06 为暗部辨识添加的材质补光。海岸、云海与气雾不是实测地貌、浪高或流体模型。物理状态、球心、接触轮廓均未修改。

初诊修复：02 用 74° 视场替代旧版 140°；06 从极近蓝色平面改为 W=1.25R 的曲率中近景。海岸草图中的弱白沫与方块状白沫已用加密三维浪面、连续着色修复；04 气雾限制在表面且不跨越空隙。原始诊断与返修日志保留 build/story/T14C/。

建议主线先保留 ×1 科学轮廓；若要强化潮汐可选 ×3 并单独标注。地表以 02 的天空压迫感和 03 的低机位岸线为构图候选；接触以 06 的 W=1.25R 为候选。以上为执行者建议，用户只需决定形变倍率、地表构图和接触景别。

## 复现与验证

```sh
blender -b -t 4 --python render/story_stills.py -- --draft --render 02_sky,06_touch
# 实际查看草图后，再检查其余四张
blender -b -t 4 --python render/story_stills.py -- --draft --render 01_tide,03_coast,04_air,05_wide
blender -b -t 4 --python render/story_stills.py -- --render 01_tide,02_sky,03_coast,04_air,05_wide,06_touch --comparisons
python3 -B -m render.story_stills --artifacts
python3 -B -m unittest discover -s tests -p test_t14c.py -v
python3 -B -m unittest discover -s tests -v
python3 -B tools/check.py
python3 -B tools/guard.py check
```

测试结果：专项 7/7（7.369 秒）、全量 74/74（104.702 秒）通过；无跳过。全量日志末尾 mock 编码器的 FAIL 是既有预期失败分支，测试进程 exit=0。check.py 的 8 距离验证、guard.py check 的 30 卡检查通过。T14C 不在主线 guard 编号中，未伪用 begin T14C；另以开工完整快照与明确白名单比较所有本次变化，并用 git status -su 和 git diff --cached --name-only 复核。

专项覆盖状态副本与输入不变、×1/3/5 顶点偏差及正间隙、地表法线/方向/视直径、固定机位网格投影不增大与物理接触残差、缺图拒绝、纯色图拒绝、六张原图尺寸/摘要/真实渲染设置，以及真实 Blender 子进程。日志位于 build/story/T14C/。

最终六张原图渲染合计 112.283 秒；含 shape/seam 最终 12 张合计 137.101 秒。诊断、返修与测试渲染另计。

独立验收须区分技术合格与用户审美选择；本次只交静帧，不启动 T14D/T14E/T15。连续运镜、慢放节奏、切点和接触流畅性留后续动态验证。

<!-- T14C_METADATA
{
  "01_tide": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second"
    ],
    "mesh_projected_gap_px": 52.21011599372397,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 5.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "667e6a4e30fa492f43fcf10fba2330f8e90391acba316e2ed5d6a7789313db90",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7138590768245,
      1456.2846554036194
    ],
    "physical_gap_R": 0.28552407184067796,
    "source_frame": 592,
    "t_s": -158.33333333333348,
    "source_shot": "tides",
    "local": 280,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 11.723949471008382,
    "raw_png_sha256": "0a25a1d1bac256fbb12964b71e289cc6bf4946e801e80b4ff72827599d05cf33",
    "render_log_sha256": "946f2590980f2a58907eed1fba3b2f89f0c2ccc947000be1765a6e6855d3c0d6"
  },
  "02_sky": {
    "ground": {
      "position": [
        0.65,
        -0.8,
        0.105
      ],
      "target": [
        0,
        9782.628820685635,
        3057.6607255780045
      ],
      "companion": [
        0,
        9782.628820685635,
        3057.6607255780045
      ],
      "normal": [
        0.6939605524642656,
        -0.720013021843002,
        0
      ],
      "angular_radius_rad": 0.6707843298568633,
      "coast_demo": true,
      "elevation_deg": 15,
      "heading_deg": -5,
      "fov_deg": 74,
      "companion_elevation_deg": 17.357168546089063,
      "spherical_diameter_deg": 76.86622212861904,
      "mesh_elevation_range_deg": [
        -22.278353041027987,
        55.24843439204147
      ],
      "mesh_horizontal_diameter_deg": 80.59458347588664
    },
    "illustrative": [
      "coast geometry",
      "cloud sea",
      "waves and foam",
      "sea mist"
    ],
    "camera": {
      "position": [
        0.6499999761581421,
        -0.800000011920929,
        0.10499999672174454
      ],
      "rotation_rad": [
        1.832595705986023,
        -6.90716817075554e-10,
        0.08726644515991211
      ],
      "projection": "PERSP",
      "horizontal_width_R": null,
      "horizontal_fov_deg": 73.99999750577815
    },
    "state_sha256": "23ca00e7d0933f7736e56577ca22f235001de672597a56bdf0bf34800a0c0cef",
    "shape_multiplier": 1,
    "display_spins": [
      1454.723191740186,
      1456.2939880669808
    ],
    "physical_gap_R": 0.05618859693451128,
    "source_frame": 816,
    "t_s": -30.0,
    "source_shot": "sky",
    "local": 216,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 26.4819862919976,
    "raw_png_sha256": "f092ca3e799ec0ea9fe001721e69baece645364560e1d923077c664c1a069d06",
    "render_log_sha256": "988a1e130c249921f1b0bf7d1123338d0a80cb8617776ec5b39e9412b6a95949"
  },
  "03_coast": {
    "ground": {
      "position": [
        0.65,
        -0.8,
        0.032
      ],
      "target": [
        0,
        9595.57964291674,
        2907.045190528652
      ],
      "companion": [
        0,
        9595.57964291674,
        2907.045190528652
      ],
      "normal": [
        0.6951118742623644,
        -0.7189015803706812,
        0
      ],
      "angular_radius_rad": 0.6885663315150661,
      "coast_demo": true,
      "elevation_deg": 8,
      "heading_deg": -5,
      "fov_deg": 86,
      "companion_elevation_deg": 16.854536484474743,
      "spherical_diameter_deg": 78.90388942123835,
      "mesh_elevation_range_deg": [
        -23.98339668679151,
        55.72250094634563
      ],
      "mesh_horizontal_diameter_deg": 82.4795972742422
    },
    "illustrative": [
      "coast geometry",
      "cloud sea",
      "waves and foam",
      "sea mist"
    ],
    "camera": {
      "position": [
        0.6499999761581421,
        -0.800000011920929,
        0.03200000151991844
      ],
      "rotation_rad": [
        1.7104227542877197,
        -1.6661175550325424e-08,
        0.0872664526104927
      ],
      "projection": "PERSP",
      "horizontal_width_R": null,
      "horizontal_fov_deg": 85.99999783970858
    },
    "state_sha256": "a67711f5ed83163f3f10fbb2d042a7ded1465b62a9dc86f1726e9b400a6747fe",
    "shape_multiplier": 1,
    "display_spins": [
      1454.724792004094,
      1456.295588330889
    ],
    "physical_gap_R": 0.015082703938350761,
    "source_frame": 1015,
    "t_s": -7.994791666666667,
    "source_shot": "coast",
    "local": 55,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 26.19449605900445,
    "raw_png_sha256": "c33f56ec3690212d0bc2c676a82ccae7b620a57bff955eb0724ef2cba4ef90b8",
    "render_log_sha256": "bd8d00069acea92bc0345ff28572149af5e0bf909527057e1ccd07dcd3001835"
  },
  "04_air": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second",
      "surface fill light",
      "surface attached thin mist"
    ],
    "mesh_projected_gap_px": 6.803053441081544,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 0.800000011920929,
      "horizontal_fov_deg": null
    },
    "state_sha256": "695f41d7600214995e0d574b96ee9cae86101845e85a778ab7e834eb8ec453f0",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7251552355942,
      1456.295951562389
    ],
    "physical_gap_R": 0.0056692112853791166,
    "source_frame": 1152,
    "t_s": -3.0,
    "source_shot": "clouds",
    "local": 0,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 22.512640776010812,
    "raw_png_sha256": "aa4a84a4ff4e65f7b611140a5feec95bff23d6a853b67930485bf24629bce879",
    "render_log_sha256": "3f9e3585f042e62747a53b7c5ec5b0026e6ea8edbae2d4eca81de804f1a91f4d"
  },
  "05_wide": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second"
    ],
    "mesh_projected_gap_px": 0.3594801454884134,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.8999999761581421
      ],
      "rotation_rad": [
        1.4959365129470825,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 5.050000190734863,
      "horizontal_fov_deg": null
    },
    "state_sha256": "1f0bb5f390063d6e30905c0d8230cd4cef758019a667467c635ac2e165d3b3d2",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7253006796986,
      1456.2960970064935
    ],
    "physical_gap_R": 0.0018910154200852958,
    "source_frame": 1296,
    "t_s": -1.0,
    "source_shot": "gap",
    "local": 0,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 12.42617072199937,
    "raw_png_sha256": "f34ee2910183fdd1d9ecacab7aedc73a8fc3a08c4eb1e19392badab8b9defaef",
    "render_log_sha256": "7e3cbca030b3d5dad602a7a3988fe5b07e3706b3192852715606b4eb1b356b30"
  },
  "06_touch": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second",
      "surface fill light"
    ],
    "mesh_projected_gap_px": 6.4760570239741355e-09,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 1.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "927331ac8ee595ff8eb98d52b8000952075e846f3c93ddb6c0bcaaf1cbe1a350",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7253734017509,
      1456.2961697285457
    ],
    "physical_gap_R": 8.432365916632989e-12,
    "source_frame": 1439,
    "t_s": 0.0,
    "source_shot": "touch",
    "local": 47,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 24,
    "size": [
      960,
      540
    ],
    "blender": "4.3.2",
    "render_seconds": 12.944170210001175,
    "raw_png_sha256": "739670d0e9d51ffa72d86b52927f98ba5ecca215c8f785e9add194de9f1874a9",
    "render_log_sha256": "0113edfb6391df1171962a78b91071e270bb71e31955ac71bbeee2ca1a633c3f"
  },
  "shape-1": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second"
    ],
    "mesh_projected_gap_px": 26.105057996861984,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 5.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "667e6a4e30fa492f43fcf10fba2330f8e90391acba316e2ed5d6a7789313db90",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7138590768245,
      1456.2846554036194
    ],
    "physical_gap_R": 0.28552407184067796,
    "source_frame": 592,
    "t_s": -158.33333333333348,
    "source_shot": "tides",
    "local": 280,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 4.511410097999033,
    "raw_png_sha256": "0d077f20771f39ff155246800b137c77279e2d363f525815ea539df64a334808",
    "render_log_sha256": "6cc2b6a6f9734e08e56e0b608cf584f7b1fa4ad45d50bc94400c1d1430372237"
  },
  "shape-3": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second"
    ],
    "mesh_projected_gap_px": 15.16815129350716,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 5.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "667e6a4e30fa492f43fcf10fba2330f8e90391acba316e2ed5d6a7789313db90",
    "shape_multiplier": 3,
    "display_spins": [
      1454.7138590768245,
      1456.2846554036194
    ],
    "physical_gap_R": 0.16590165477273455,
    "source_frame": 592,
    "t_s": -158.33333333333348,
    "source_shot": "tides",
    "local": 280,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 4.848641132004559,
    "raw_png_sha256": "fe97f910f4eedae333a881eb20c04ea1b7b4591fb7bc8eab39ed12db6aa010e5",
    "render_log_sha256": "65908478c3775a940ce0a33c6fec4879234b02c61d322c3d73a06810eb5ef8e7"
  },
  "shape-5": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second"
    ],
    "mesh_projected_gap_px": 4.2312445901523335,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 5.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "667e6a4e30fa492f43fcf10fba2330f8e90391acba316e2ed5d6a7789313db90",
    "shape_multiplier": 5,
    "display_spins": [
      1454.7138590768245,
      1456.2846554036194
    ],
    "physical_gap_R": 0.04627923770479114,
    "source_frame": 592,
    "t_s": -158.33333333333348,
    "source_shot": "tides",
    "local": 280,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 5.4951016640115995,
    "raw_png_sha256": "318dbeea4e0b29e04bbe682748f37b861ee6015831190cd8547a3699de74e7c4",
    "render_log_sha256": "df2060b1adae926197e21681611f48d8ca2c19fb90a54b0b7c0ef115cc56b1f3"
  },
  "seam-0": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second",
      "surface fill light"
    ],
    "mesh_projected_gap_px": 0.07945331504998876,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 1.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "ea6a9a8f582504f86f4a5decd359acd07af4eefc98e95eb16decfcabea98d073",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7253654477765,
      1456.2961617745714
    ],
    "physical_gap_R": 0.00020690967460934573,
    "source_frame": 1391,
    "t_s": -0.109375,
    "source_shot": "gap",
    "local": 95,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 3.406262695993064,
    "raw_png_sha256": "87decec6694fe70ee33391e148c99be8c7584486666770fd07cb46f3db743236",
    "render_log_sha256": "9a592c21e1bd96111d1508a7b71288c6109640e8980516fec240e1b5f9a7f732"
  },
  "seam-1": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second",
      "surface fill light"
    ],
    "mesh_projected_gap_px": 0.07264318340622822,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 1.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "2235cf105a62f93bfc27ae9ff8fdaf22f27137ec8d3a4f0a09981216fcade801",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7253661295454,
      1456.2961624563402
    ],
    "physical_gap_R": 0.00018917495678705265,
    "source_frame": 1392,
    "t_s": -0.1,
    "source_shot": "touch",
    "local": 0,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 3.306412107995129,
    "raw_png_sha256": "736edf89c10a5412fb5e232e85e6053f1367ae2970a1e2fca0c16dafd788d034",
    "render_log_sha256": "067de04446fb423aef444a3897fc038c6884b9c2c5c594bb0db9e81b5326658f"
  },
  "seam-2": {
    "illustrative": [
      "display rotation capped at 24 degrees per screen second",
      "surface fill light"
    ],
    "mesh_projected_gap_px": 3.2380285119870678e-09,
    "camera": {
      "position": [
        0.0,
        -12.0,
        0.0
      ],
      "rotation_rad": [
        1.5707964897155762,
        -0.0,
        0.0
      ],
      "projection": "ORTHO",
      "horizontal_width_R": 1.25,
      "horizontal_fov_deg": null
    },
    "state_sha256": "927331ac8ee595ff8eb98d52b8000952075e846f3c93ddb6c0bcaaf1cbe1a350",
    "shape_multiplier": 1,
    "display_spins": [
      1454.7253734017509,
      1456.2961697285457
    ],
    "physical_gap_R": 8.432365916632989e-12,
    "source_frame": 1439,
    "t_s": 0.0,
    "source_shot": "touch",
    "local": 47,
    "engine": "CYCLES",
    "device": "CPU",
    "denoising": false,
    "samples": 16,
    "size": [
      480,
      270
    ],
    "blender": "4.3.2",
    "render_seconds": 3.249374274004367,
    "raw_png_sha256": "09e11ea304ca5966e2ec6301112ddb520dd90e2c10ebbc65279420be44f15d4c",
    "render_log_sha256": "398edb4df2f427e1206d4c940f9f9b5cb90b40515d59a5f091b30c28ad1ad8d8"
  }
}
-->

## 独立验收结论（最终）

最终状态更新：gpt-6.3-astra high（Astra）完成一次集中只读审图并通过 T14C 静帧独立验收；本节更新前文“审图待开展”的占位状态。技术合格与用户审美选择分开，T14 仍待用户方向审核，未启动后续任务。

Astra 实际逐张查看六张 960×540 原图、shape.jpg、seam.jpg、contact_sheet.jpg、README 以及 d20e7a9 视觉参照，并核对 12 张原始渲染摘要、原生 Cycles 日志和源状态。确认 ×5 尚有约 4px 正间隙；02 弧面越出上、右画缘，天空压迫感成立；03 岸线、礁石、远雾与白沫有纵深；04 暗部和地表间隙仍可辨；06 曲率、地标、中央相接及上下留缝清楚。

独立重算 seam 的低清网格投影间隙为 0.079453→0.072643→约 0px，首次接触残差约 0.05372mm；固定画宽未重现旧版换画宽跳缝。三格肉眼均没有整像素黑缝，因此这组静帧不能证明最后 0.1 秒的运动连续性。

审美建议：保留 ×1 主图；×3 可用于明确标注的形变示意；02 仰视、03 岸线以及 06 的 W=1.25R 作为后续构图候选。具体倍率、地表构图和接触景别由用户选择。

保留风险：03 右下白沫仍有几何折角，浪带与崖壁横纹偏规则；04 气雾较弱；05 的 0.35948px 间隙容易被看成已经接触。上述限制已明确，不扩大为流体、动态连续性或主线 T14 的验收结论。
