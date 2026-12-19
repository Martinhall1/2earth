# 交付记录 v2

|编号|状态|产物|命令和结果|风险或评审|
|---|---|---|---|---|
|T01|通过|tools/preflight.py；build/t01_test.png|专项 5/5；公共回归通过；后台渲染成功|Cycles 禁用降噪；Eevee 后台卡住|
|T02|通过|config/film.json；config/load.py|专项 3/3；公共回归 8/8；数值检查通过|—|
|T03|通过|sim/orbit.py；tests/test_t03.py|专项 4/4；公共回归 12/12；数值检查通过|—|
|T04|通过|sim/orbit.py；tests/test_t04.py|专项 2/2；公共回归 14/14；数值检查通过|—|
|T05|通过|sim/shape.py；config/shape.json；tests/test_t05.py|专项 3/3；公共回归 17/17；数值检查通过|10R 边界舍入已处理|
|T06|通过|sim/contact.py；tests/test_t06.py|专项 2/2；公共回归 19/19；数值检查通过|τ=403/806/1612 s 均已验证|
|T07|通过|edit/schema.py；tests/test_t07.py|专项 2/2；公共回归 21/21；数值检查通过|—|
|T08|通过|edit/clock.py；edit/shots.json；tests/test_t08.py|专项 2/2；公共回归 23/23；数值检查通过|仅实现 A 阶段|
|T09|通过|edit/export.py；build/frames.jsonl；build/index.json|专项 2/2；公共回归 25/25；帧审计 1152 帧通过|—|
|T10|通过|render/main.py；render/scene.py；build/preview/contact_sheet.jpg|专项 3/3；公共回归 30/30；14 帧已查看|基础投影通过。原构图仅作对照，用户选 B，动态构图另审|
|T10B|通过|render/camera.py；render/geometry.py；reviews/T10B/|专项 9/9；公共回归 36/36；1152 帧审计通过；17 秒小样已解码|已审灰模，准入 T11。越肩构图、862→863 跳切和末段节奏待 T12 后复评，未验收 24 fps|
|T11|通过|render/surface.py；assets/continents.json；reviews/T11/|专项 2/2；公共回归 38/38；12 帧已查看；1152 帧审计通过|仅技术基线通过；美术退回 T11B，862→863 切镜待复评|
|T11B|通过|render/surface.py；reviews/T11B/|素材 4/4；专项 5/5；公共回归 41/41；12 帧及对比已查看|无云地表视觉复审通过，47 海岸清楚、215 高光收敛。T12 检查近黑背景下 863 左球边缘与间隙，切镜待复评|
|T12|通过|render/look.py；reviews/T12/；build/T12/|专项2/2；公共43/43；A1152；缓存9/9、像素11/11；147.886s/9帧|独立验收 gpt-6.3-astra high 复审通过；main调用越界已修复；证据 build/T12/revision1/；动态与机位复评留T13/T14|
|T13|通过|delivery/preview.py；render/overlay.py；reviews/T13/；build/T13/decoded/|专项4/4；公共47/47；A1152；96/96解码与24fps/4s验真；缓存104|独立 gpt-6.3-astra high 正式通过；原速浮点跳变修复复核通过；噪点/暗缝/旋向视觉限制留T14；证据 build/T13/|
|T14|待审|reviews/T14/approach.mp4；contact_sheet.jpg；README.md；build/T14/|专项4/4；公共51/51；A1152；1152帧24fps/48s全解码；缓存1152；尾96源图/文字一致|独立 gpt-6.3-astra high 正式通过（样片d94030c）；待用户方向审核；噪点/暗缝/旋向限制与越肩/分离感/末段节奏见README|
|T15|待办|—|—|—|
|T16|待办|—|—|—|
|T17|待办|—|—|—|
|T18|待办|—|—|—|
|T19|待办|—|—|—|
|T20|待办|—|—|—|
|T21|待办|—|—|—|
|T22|待办|—|—|—|
|T23|待办|—|—|—|
|T24|待办|—|—|—|
|T25|待办|—|—|—|
|T26|待办|—|—|—|
|T27|待办|—|—|—|
|N01|待办|—|—|—|
